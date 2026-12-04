"""Research framing and local state for no-net operation. No radio I/O."""
from dataclasses import dataclass
import re
import struct
from zlib import crc32

from transport import CHUNK, MAX_FRAGMENTS, checked, protect

HEART = struct.Struct("!BB12s4sHbBBB")
COMPACT_HEART_BYTES = 16
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ/"
ADDRESS = struct.Struct("!B12s12sIB")
BEACON = struct.Struct("!BBBBHIHIHHHBIBBB")
DIRECT, REPLY = 0x21, 0x22
STALE_S = 900


class UnknownCall(ValueError):
    """No unique recent full callsign for a compact reference."""


def call_bytes(call):
    if not re.fullmatch(r"[A-Z0-9]+(?:/[A-Z0-9]+)*", call) or len(call) > 12:
        raise ValueError("callsign must fit the 12-byte uppercase ASCII field")
    return call.encode().ljust(12, b"\0")


def read_call(field):
    call = field.rstrip(b"\0").decode("ascii")
    if call_bytes(call) != field:
        raise ValueError("noncanonical callsign")
    return call


def token(call):
    return crc32(call_bytes(call).rstrip(b"\0")) & 65535


@dataclass(frozen=True)
class Heartbeat:
    call: str
    grid: str
    seq: int
    wanted: bool = False
    capable: bool = True
    report: tuple | None = None  # (subject token, signed dB in 2500 Hz)
    interest: int = 0

    def pack(self):
        if not re.fullmatch(r"[A-R]{2}[0-9]{2}", self.grid):
            raise ValueError("expected four-character Maidenhead grid")
        if self.report and not self.capable:
            raise ValueError("report requires SNR capability")
        flags = int(self.wanted) | (int(self.capable)<<1) | (int(self.report is not None)<<2)
        subject, snr = self.report if self.report is not None else (0, 0)
        return protect(HEART.pack(0x20, flags, call_bytes(self.call), self.grid.encode(),
                                  subject, snr, self.seq, self.interest, 0))

    def pack_compact(self, full_every=4, *, identity_index=None):
        if full_every not in (1, 2, 4):
            raise ValueError("unsupported full-identity period")
        full = self.pack()  # validate using the same field ranges as the full identity record
        hashed = len(self.call) > 7
        cadence = self.seq if identity_index is None else identity_index
        if hashed and cadence % full_every == 0:
            return full
        ident = 0
        if hashed:
            ident = crc32(self.call.encode("ascii"))
        else:
            for ch in self.call:
                ident = ident*38 + ALPHABET.index(ch)+1
        grid = ((ord(self.grid[0])-65)*18 + ord(self.grid[1])-65)*100 + int(self.grid[2:])
        flags = int(self.wanted) | (int(self.capable)<<1) | (int(self.report is not None)<<2)
        subject, snr = self.report if self.report is not None else (0, 0)
        bits = int(hashed)
        for field, width in ((ident,37), (grid,15), (flags,3), (self.seq,8),
                             (subject,16), (snr & 255,8), (self.interest,8)):
            bits = (bits << width) | field
        return protect(bits.to_bytes(12, "big"))

    @classmethod
    def _unpack_compact(cls, raw, known_calls):
        bits = int.from_bytes(raw, "big")
        def take(width):
            nonlocal bits
            value = bits & ((1 << width)-1)
            bits >>= width
            return value
        interest, snr, subject, seq, flags, grid, ident = (take(w) for w in (8,8,16,8,3,15,37))
        if grid >= 32400 or (not flags & 4 and (snr or subject)) or (flags & 4 and not flags & 2):
            raise ValueError("invalid compact heartbeat fields")
        if bits:
            matches = [c for c in known_calls if len(c)>7 and crc32(c.encode("ascii")) == ident]
            if len(matches) != 1:
                raise UnknownCall("unknown or ambiguous callsign reference")
            call = matches[0]
        else:
            chars = []
            while ident:
                ident, digit = divmod(ident, 38)
                if not digit or len(chars) == 7:
                    raise ValueError("invalid packed callsign")
                chars.append(ALPHABET[digit-1])
            call = "".join(reversed(chars))
            call_bytes(call)
        loc = chr(65+grid//1800)+chr(65+grid//100%18)+f"{grid%100:02d}"
        report = (subject, snr-256 if snr>=128 else snr) if flags & 4 else None
        return cls(call, loc, seq, bool(flags&1), bool(flags&2), report, interest)

    @classmethod
    def unpack(cls, packet, known_calls=()):
        raw = checked(packet)
        if len(packet) == COMPACT_HEART_BYTES:
            return cls._unpack_compact(raw, known_calls)
        if len(raw) != HEART.size:
            raise ValueError("heartbeat length")
        tag, flags, call, grid, subject, snr, seq, interest, spare = HEART.unpack(raw)
        hb = cls(read_call(call), grid.decode("ascii"), seq, bool(flags&1), bool(flags&2),
                 (subject, snr) if flags&4 else None, interest)
        if tag != 0x20 or spare or flags & ~7 or hb.pack() != packet:
            raise ValueError("malformed heartbeat")
        return hb


@dataclass(frozen=True)
class Message:
    source: str
    destination: str
    number: int
    body: bytes
    kind: int = DIRECT
    hops: int = 0

    def pack(self):
        if self.kind not in (DIRECT, REPLY) or not 0 <= self.hops <= 2:
            raise ValueError("unknown kind or hop budget")
        if len(self.body) + ADDRESS.size + 4 > CHUNK * MAX_FRAGMENTS:
            raise ValueError("message exceeds fragment profile")
        return protect(ADDRESS.pack(self.kind, call_bytes(self.source), call_bytes(self.destination),
                                    self.number, self.hops) + self.body)

    @classmethod
    def unpack(cls, packet):
        raw = checked(packet)
        if len(raw) < ADDRESS.size:
            raise ValueError("short message")
        kind, src, dst, num, hops = ADDRESS.unpack_from(raw)
        msg = cls(read_call(src), read_call(dst), num, raw[ADDRESS.size:], kind, hops)
        msg.pack()
        return msg


class LocalStation:
    def __init__(self, call):
        call_bytes(call)
        self.call = call
        self.direct = {}
        self.indirect = {}
        self.contacts = set()
        self.seen = set()
        self.queue = {}
        self.controller = None

    def hear(self, packet, local_snr, now):
        known = (call for call, (seen, _, _) in self.direct.items() if 0 <= now-seen < STALE_S)
        hb = Heartbeat.unpack(packet, known)
        self.direct[hb.call] = (now, local_snr, hb)
        return hb

    def heard_list(self, now):
        recent = sorted(self.direct.items(), key=lambda item: -item[1][0])
        records = [struct.pack("!HbB", token(call), snr, int((now-when)//10))
                   for call, (when, snr, _) in recent if 0 <= now-when < STALE_S][:8]
        return protect(bytes([0x23, len(records)]) + b"".join(records))

    def receive_list(self, reporter, packet, now):
        raw = checked(packet)
        if len(raw) < 2 or raw[0] != 0x23 or raw[1] > 8 or len(raw) != 2 + 4*raw[1]:
            raise ValueError("invalid heard list")
        for tag, snr, age in struct.iter_unpack("!HbB", raw[2:]):
            if age*10 < STALE_S:
                self.indirect[reporter, tag] = (now-age*10, snr)

    def answer(self, destination, number, text, now):
        if destination not in self.direct or not 0 <= now-self.direct[destination][0] < STALE_S:
            raise ValueError("a current direct observation is required")
        self.contacts.add(destination)
        return Message(self.call, destination, number, text).pack()

    def receive(self, packet, now, relay=False):
        msg = Message.unpack(packet)
        key = (msg.source, msg.destination, msg.kind, msg.number)
        if key in self.seen:
            return None
        if msg.destination == self.call:
            self.seen.add(key)
            self.contacts.add(msg.source)
            return msg
        self.queue = {k: v for k, v in self.queue.items() if now < v[0]}
        if relay and msg.hops and len(self.queue) < 8:
            self.seen.add(key)
            self.queue[key] = (now+STALE_S, Message(msg.source, msg.destination, msg.number,
                                                    msg.body, msg.kind, msg.hops-1))
        return None

    def forward(self, key, now):
        expiry, msg = self.queue.pop(key)
        if now < expiry:
            return msg.pack()
        return None

    def close_qso(self, peer):
        self.contacts.discard(peer)

    def form_net(self, net_id, boundary, backups):
        hashes = [crc32(call_bytes(c).rstrip(b"\0")) for c in backups]
        own = crc32(self.call.encode())
        if len(hashes) not in (2, 3) or len(set([own, *hashes])) != 1+len(hashes):
            raise ValueError("ambiguous controller roster")
        # Existing v0 HF-4 beacon, new net, first cycle, no grants or ACKs.
        prefix = BEACON.pack(0, 1, 0, 0, net_id, 1, 0, boundary, 900, 0, 0, 255,
                             own, len(hashes), 0, 0)
        packet = protect(prefix + b"".join(struct.pack("!I", h) for h in hashes))
        self.controller = self.call
        return packet

    def follow_offer(self, packet, expected_call, now):
        raw = checked(packet)
        if len(raw) < BEACON.size:
            raise ValueError("short formation beacon")
        tag, profile, flags, backlog, net, gen, cycle, utc, period, start, span, until, own, n, a, g = BEACON.unpack_from(raw)
        if ((tag, profile, flags, backlog, gen, cycle, period, start, span, until, a, g)
                != (0, 1, 0, 0, 1, 0, 900, 0, 0, 255, 0, 0)
                or n not in (2, 3) or len(raw) != BEACON.size + 4*n
                or own != crc32(call_bytes(expected_call).rstrip(b"\0"))
                or not utc <= now < utc+period/10
                or self.controller not in (None, expected_call)):
            raise ValueError("unexpected formation beacon")
        roster = {h for h, in struct.iter_unpack("!I", raw[BEACON.size:])}
        if len(roster) != n or own in roster:
            raise ValueError("ambiguous roster")
        self.controller = expected_call
        return net, gen, utc+period/10

    def leave_net(self):
        self.controller = None

    @property
    def heartbeat_due_allowed(self):
        return self.controller is None and not self.contacts
