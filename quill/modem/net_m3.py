"""Offline M3 control-plane replay. No audio device, CAT, serial or RF access."""
from dataclasses import dataclass
import json
import struct
from zlib import crc32

PERIOD, CONTROL_END, ECHO_START, GUARD = 90_000, 22_000, 82_000, 89_000
BEACON_LANE = 1
JOIN = struct.Struct("!IBBB")
ECHO = struct.Struct("!HBHH")


def call_token(call):
    """Base-call routing hint, not identity."""
    return crc32(call.split("/")[0].upper().encode("ascii"))


def crc8(data):
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ (7 if crc & 128 else 0)) & 255
    return crc


def hand_raise(call, sequence, intent=0, units=0):
    if not 0 <= intent <= 3:
        raise ValueError("invalid join intent")
    fields = JOIN.pack(call_token(call), sequence, intent << 4, units)
    return fields + bytes([crc8(fields)])


def read_join(packet):
    if len(packet) != 8 or crc8(packet[:-1]) != packet[-1]:
        raise ValueError("bad hand raise length or CRC")
    token, sequence, flags, units = JOIN.unpack(packet[:-1])
    if flags & 0xcf:
        raise ValueError("unsupported join flags")
    return token, sequence, flags >> 4, units


def lanes(mask):
    if not 0 < mask < 512 or mask.bit_count() not in (2, 3) or not mask & 2:
        raise ValueError("invalid HF lane map")
    return tuple(i for i in range(9) if mask & (1 << i))


@dataclass(frozen=True)
class Slot:
    call: str
    lane: int
    start: int             # Relative to beacon, ms.
    end: int


@dataclass(frozen=True)
class IdentitySlot:
    token: int
    sequence: int
    lane: int
    start: int
    end: int


@dataclass(frozen=True)
class Beacon:
    """A validated control-plane event; see the isolated M3 wire experiment."""
    net: int
    generation: int
    cycle: int
    source: str
    mask: int
    slots: tuple = ()
    admissions: tuple = ()
    delegate: str | None = None
    acknowledgements: tuple = ()
    responses: tuple = ()

    def validate(self):
        allowed = lanes(self.mask)
        broad_end = 42_000 if self.cycle % 3 == 0 else CONTROL_END
        if not 0 <= self.net < 65536 or not 1 <= self.generation <= 255:
            raise ValueError("outside tested compact profile")
        if not 0 <= self.cycle < 65536:
            raise ValueError("cycle rollover is outside this replay profile")
        if (len(self.slots)+len(self.responses)>6 or len(self.admissions)+len(self.responses)>2
                or len(self.acknowledgements)>2):
            raise ValueError("oversize fixture schedule")
        records = self.slots+self.responses
        identities = ([(call_token(s.call),None) for s in self.slots]
                      +[(r.token,r.sequence) for r in self.responses])
        for i, a in enumerate(records):
            if a.lane not in allowed[1:] or not broad_end <= a.start < a.end <= ECHO_START:
                raise ValueError("grant outside data lane or window")
            if isinstance(a,IdentitySlot) and not (0<=a.token<2**32 and 0<=a.sequence<=255):
                raise ValueError("invalid pending join token")
            for j, b in enumerate(records[:i]):
                if identities[i]==identities[j] and isinstance(a,IdentitySlot):
                    raise ValueError("duplicate pending response")
                if (identities[i][0] == identities[j][0] or a.lane == b.lane) and max(a.start, b.start) < min(a.end, b.end):
                    raise ValueError("overlapping uplink grants")


@dataclass(frozen=True)
class Claim:
    source: str
    predecessor: str
    generation: int
    last_beacon: int
    cycle: int


class Station:
    """Local heard state; missing a beacon never renews a grant or lane lease."""
    def __init__(self, call, primary, backups, net=1, *, compact=True):
        self.call, self.net, self.backups = call, net, tuple(backups)
        self.source, self.generation = primary, 1
        self.compact = compact
        self.cycle = -1
        self.last = -1
        self.direct = None
        self.map_cycle, self.mask = -1, 0
        self.pending = None
        self.conflict_cycle = -1
        self.claim_cycle = -2
        self.sent_echo = set()
        self.bound = False

    def advance(self, cycle):
        if cycle < self.cycle:
            raise ValueError("nonmonotonic local virtual clock")
        if cycle > self.cycle:
            self.cycle, self.direct = cycle, None
            self.sent_echo.clear()

    def propose(self):
        if self.direct is not None or self.last < 0 or self.generation >= 255:
            return None
        eligible = tuple(c for c in self.backups if c != self.source)
        if self.call not in eligible:
            return None
        rank = eligible.index(self.call)
        if self.cycle - self.last < 2 + rank:
            return None
        return Claim(self.call, self.source, self.generation + 1, self.last, self.cycle)

    def hear_claim(self, claim):
        eligible = tuple(c for c in self.backups if c != self.source)
        if (claim.source not in eligible or claim.predecessor != self.source
                or claim.generation != self.generation + 1 or claim.generation > 255
                or claim.cycle != self.cycle or self.direct is not None
                or self.last < 0 or claim.last_beacon != self.last
                or claim.cycle - claim.last_beacon < 2 + eligible.index(claim.source)):
            return False
        if self.pending and self.pending.source != claim.source:
            self.conflict_cycle = claim.cycle
        # The first valid claim fixes the recovery timing. Repeated claims do not
        # move the holdoff. Later competing claims use the same tie-break rule.
        if self.pending is None or (
            (call_token(claim.source), claim.source) <
            (call_token(self.pending.source), self.pending.source)
        ):
            self.pending = claim
        return True

    def _remember_map(self, cycle, mask):
        if cycle > self.map_cycle:
            self.map_cycle, self.mask = cycle, mask

    def hear_beacon(self, beacon):
        beacon.validate()
        if beacon.net != self.net or beacon.cycle != self.cycle:
            return False
        if self.direct is not None:   # A duplicate cannot replace a schedule.
            return self.direct == beacon
        transition = beacon.source != self.source or beacon.generation != self.generation
        if transition:
            c = self.pending
            if (c is None or (beacon.source, beacon.generation) != (c.source, c.generation)
                    or beacon.cycle <= c.cycle
                    or (beacon.cycle <= c.cycle+1 and (beacon.slots or beacon.admissions or beacon.responses))):
                return False
            self.source, self.generation = c.source, c.generation
            self.claim_cycle = c.cycle
            self.bound = False
        if beacon.cycle <= self.claim_cycle+1 and (beacon.slots or beacon.admissions or beacon.responses):
            return False
        self.pending = None
        self.direct, self.last = beacon, beacon.cycle
        self.bound |= self.call in beacon.admissions
        self._remember_map(beacon.cycle, beacon.mask)
        return True

    def grants(self):
        if (not self.bound or self.direct is None or self.cycle <= self.claim_cycle+1
                or self.conflict_cycle == self.cycle):
            return ()
        return tuple(s for s in self.direct.slots if s.call == self.call)

    def identity_grant(self, sequence):
        if (self.bound or self.direct is None or self.conflict_cycle==self.cycle
                or self.cycle<=self.claim_cycle+1):
            return None
        return next((r for r in self.direct.responses
                     if (r.token,r.sequence)==(call_token(self.call),sequence)),None)

    def blocks(self, lane):
        return self.map_cycle >= 0 and self.cycle < self.map_cycle+3 and bool(self.mask & (1 << lane))

    def hear_echo(self, packet, lane, start, end):
        modulation = 5560 if self.compact else 5816
        length = 11 if self.compact else 12
        if (len(packet) != length or packet[-4:] != crc32(packet[:-4]).to_bytes(4, "big")
                or not ECHO_START <= start <= end <= GUARD or end-start < modulation
                or (not self.compact and packet[0] != 0x32)):
            return False
        raw = packet[:-4] if self.compact else packet[1:-4]
        net, generation, cycle, mask = ECHO.unpack(raw)
        try:
            mapped = lanes(mask)
        except ValueError:
            return False
        if ((net, generation, cycle) != (self.net, self.generation, self.cycle)
                or lane != mapped[-1] or cycle <= self.map_cycle):
            return False
        self._remember_map(cycle, mask)
        return True

    def dispatch_echo(self, radio, *, now_ms, transitions_ms, uncertainty_ms, valid_cycle):
        """Render actual HF burst and drive simulated PTT only after the guard check."""
        from .phy import RATE
        from .radio import Grant, SimRadio
        if type(radio) is not SimRadio:
            raise TypeError("only the offline radio is allowed")
        b = self.direct
        if (b is None or b.delegate != self.call or self.cycle in self.sent_echo
                or not self.bound or self.conflict_cycle == self.cycle
                or self.cycle <= self.claim_cycle+1 or valid_cycle != self.cycle):
            return None
        if any(type(x) is not int or x < 0 for x in (now_ms, transitions_ms, uncertainty_ms)):
            return None
        # An early invocation schedules at second 82; use actual radio tick when busy.
        cycle_tick = self.cycle * PERIOD * RATE // 1000
        scale = RATE // 1000
        open_tick = cycle_tick + max(ECHO_START, now_ms) * scale
        key = max(open_tick, radio.tick)
        clear = cycle_tick + (GUARD-uncertainty_ms) * scale
        modulation = 5560 if self.compact else 5816
        if (radio.keyup + radio.tail > transitions_ms * scale
                or key + (modulation + transitions_ms) * scale > clear):
            return None
        raw = ECHO.pack(b.net, b.generation, b.cycle, b.mask)
        if not self.compact:
            raw = b"\x32" + raw
        packet = raw + crc32(raw).to_bytes(4, "big")
        samples = render_hf_control(packet)
        if len(samples) != modulation * scale:
            raise RuntimeError("reservation echo PHY airtime no longer matches the schedule")
        start = radio.dispatch(samples, Grant(-(self.cycle+1), open_tick, clear))
        self.sent_echo.add(self.cycle)
        return packet, lanes(b.mask)[-1], (start-cycle_tick)//scale, (radio.tick-cycle_tick)//scale


def render_hf_control(packet):
    from .phy import encode, normal_burst
    return normal_burst(encode(packet, len(packet)), len(packet))


def decode_hf_control(samples, length):
    from .phy import decode_information
    packet, onset, _ = decode_information(samples, (length,))
    if packet is None or len(packet) != length or onset is None:
        return None
    return packet, onset


def hf_channel_capture(packet, *, seed=8201):
    import numpy as np
    from .phy import RATE
    burst = render_hf_control(packet)
    rng = np.random.default_rng(seed)
    iq = .025*(rng.standard_normal(len(burst)+2*RATE) + 1j*rng.standard_normal(len(burst)+2*RATE))
    iq[RATE:RATE+len(burst)] += burst
    return iq


class JoinQueue:
    """Bounded first-stage join queue. Hashes alone cannot grant DATA."""
    def __init__(self, capacity=32):
        self.capacity = capacity
        self.pending = {}
        self.confirmed = {}
        self.announced = set()

    def hear(self, packet, *, cycle, lane, start, end, mask=0x82):
        allowed = lanes(mask)
        broad = cycle % 3 == 0
        if (not CONTROL_END <= start < end <= ECHO_START
                or (lane != BEACON_LANE and not (broad and end <= 42_000 and lane in allowed))):
            return False
        try:
            token, seq, _, _ = read_join(packet)
        except ValueError:
            return False
        key = token, seq
        if key in self.pending or key in self.confirmed:
            return True
        if len(self.pending) >= self.capacity:
            return False
        self.pending[key] = None
        return True

    def bind(self, call, sequence, nonce):
        key = call_token(call), sequence
        if key not in self.pending or not 0 <= nonce < 2**32:
            return False
        old = self.pending[key]
        if old is not None and old != (call, nonce):
            self.pending[key] = False    # Conflicting identities are held, not granted.
            return False
        self.pending[key] = (call, nonce)
        return True

    def schedule(self, cycle, mask):
        radio_lanes = lanes(mask)[1:]
        queue = [(key, binding) for key, binding in self.pending.items() if binding]
        new = tuple(binding[0] for _, binding in queue[:2])
        for key, binding in queue[:2]:
            self.confirmed[key] = binding
            del self.pending[key]
        roster = list(dict.fromkeys(call for call, _ in self.confirmed.values()))
        start = 42_000 if cycle % 3 == 0 else CONTROL_END
        count = min(len(roster), min(6, (ECHO_START-start)//20_000 * len(radio_lanes)))
        selected = [roster[(cycle+i) % len(roster)] for i in range(count)]
        slots = []
        for i, call in enumerate(selected):
            row, index = divmod(i, len(radio_lanes))
            slots.append(Slot(call, radio_lanes[index], start+20_000*row, start+20_000*(row+1)))
        # Repeat full-ID admissions for up to two granted stations so an erased
        # admission cannot strand an otherwise confirmed caller indefinitely.
        admissions = tuple(dict.fromkeys((*new, *selected)))[:2]
        return tuple(slots), admissions


def hidden_replay():
    from . import hf_control_m3 as wire
    from .phy import RATE
    from .radio import SimRadio

    primary, backup, weak, delegate = "N0SIM", "N1SIM", "N2SIM", "N3SIM"
    roster = (backup, "N4SIM")
    stations = dict(enumerate((primary, backup, weak, delegate, roster[1]),start=1))
    clients = {c: Station(c, primary, roster) for c in (backup, weak, delegate)}
    queue = JoinQueue()

    def over_iq(packet, seed, window):
        if len(render_hf_control(packet)) + RATE > window * RATE // 1000:
            raise RuntimeError("control waveform exceeds its granted interval")
        decoded = decode_hf_control(hf_channel_capture(packet,seed=seed),len(packet))
        if decoded is None:
            raise RuntimeError("HF control waveform did not decode")
        return decoded[0]

    def broadcast(beacon, listeners):
        raw = wire.encode_beacon(beacon,stations,roster,{delegate:1})
        decoded = over_iq(raw,8210+beacon.cycle,CONTROL_END)
        event = wire.decode_beacon(decoded,stations,expected_backups=roster,
                                   sessions={delegate:1},expected_net=1,
                                   expected_cycle=beacon.cycle)
        for call in listeners:
            clients[call].hear_beacon(event)

    for st in clients.values():
        st.advance(0)
    broadcast(Beacon(1,1,0,primary,0x82),clients)
    request = over_iq(hand_raise(delegate,1),8201,7000)
    if not queue.hear(request,cycle=0,lane=1,start=24_000,end=31_000):
        raise RuntimeError("hand raise did not fit")
    # Preassigned membership-pending response window; it grants only the
    # full-ID exchange, never ordinary DATA before binding.
    ident = over_iq(wire.encode_identity(delegate,1,1,0,1,8201),8203,20_000)
    if not queue.bind(*wire.decode_identity(ident,net=1,generation=1,cycle=0)):
        raise RuntimeError("decoded full ID did not bind")
    for st in clients.values():
        st.advance(1)
    slots, admits = queue.schedule(1,0x82)
    new = Beacon(1,1,1,primary,0x82,slots,admits,delegate)
    broadcast(new,(backup,delegate))   # weak did not hear controller.
    radio = SimRadio(tail=940*RATE//1000)
    heard_echo = clients[delegate].dispatch_echo(radio,now_ms=82_000,transitions_ms=1440,
                                                uncertainty_ms=0,valid_cycle=1)
    if not heard_echo:
        raise RuntimeError("echo was not scheduled")
    packet,lane,wave_start,clear = heard_echo
    decoded = decode_hf_control(hf_channel_capture(packet,seed=8202),len(packet))
    if not decoded or not clients[weak].hear_echo(decoded[0],lane,wave_start,clear):
        raise RuntimeError("hidden-station echo did not validate")
    early_grants = len(clients[delegate].grants())
    view = []
    for c in (2,3,4,5):
        for st in clients.values():
            st.advance(c)
        if c == 3:
            claim = clients[backup].propose()
            if claim is None:
                raise RuntimeError("ranked backup did not propose")
            raw = over_iq(wire.encode_claim(claim,1),8213,CONTROL_END)
            decoded = wire.decode_claim(raw,stations,expected_net=1,expected_cycle=c)
            # The hidden client missed cycle 1 and cannot accept a claim whose
            # predecessor observation differs. It holds off instead of guessing.
            for st in clients.values():
                st.hear_claim(decoded)
        if c in (4,5):
            beacon = Beacon(1,2,c,backup,0x82,slots if c==5 else (), (delegate,) if c==5 else ())
            broadcast(beacon,clients)
        view.append(dict(cycle=c,delegate_grants=len(clients[delegate].grants()),
                         hidden_avoids_lane_7=clients[weak].blocks(7)))
    return dict(admitted_grants=early_grants,echoed_clear_by_ms=heard_echo[-1],replay=view)


def main():
    import argparse
    from .vhf_m3 import demo
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--vhf-wave", help="new path for the simulated mono PCM capture")
    args = p.parse_args()
    print(json.dumps({"hf": hidden_replay(), "vhf": demo(args.vhf_wave)}, indent=2))


if __name__ == "__main__":
    main()
