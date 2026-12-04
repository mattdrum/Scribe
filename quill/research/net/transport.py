"""Experimental QUILL transport. Lengths count opaque application bytes."""
import struct
from dataclasses import dataclass, field
from zlib import crc32

DATA = struct.Struct("!BBHHIBBHI")
COMPACT = struct.Struct("!BBBBI")
BINDING = struct.Struct("!HH")
ACK = struct.Struct("!BHHIH")
CRC = struct.Struct("!I")
CHUNK = 112
MAX_FRAGMENTS = 16


def protect(raw):
    return raw + CRC.pack(crc32(raw))


def checked(packet):
    if len(packet) < CRC.size or crc32(packet[:-4]) != CRC.unpack(packet[-4:])[0]:
        raise ValueError("frame checksum")
    return packet[:-4]


def fragments(body, key, hint=0, *, compact=False):
    count = max(1, (len(body) + CHUNK - 1) // CHUNK)
    if count > MAX_FRAGMENTS:
        raise ValueError("object too large for this profile")
    if compact:
        session, source, obj = key
        if not 0 <= obj <= 255:
            raise ValueError("compact object ID outside 0..255")
        context = BINDING.pack(session, source)
        last = len(body) - CHUNK*(count-1)
        frames = []
        for i in range(count):
            header = COMPACT.pack(hint, obj, (i<<4)|(count-1), last, crc32(body))
            chunk = body[i*CHUNK:(i+1)*CHUNK]
            frames.append(protect(context + header + chunk)[len(context):])
        return frames
    return [protect(DATA.pack(0x10, hint, *key, i, count, len(body), crc32(body))
                    + body[i*CHUNK:(i+1)*CHUNK]) for i in range(count)]


def read_ack(packet):
    raw = checked(packet)
    if len(raw) != ACK.size:
        raise ValueError("ACK length")
    tag, session, source, object_id, bitmap = ACK.unpack(raw)
    if tag != 0x11:
        raise ValueError("ACK version/type")
    return (session, source, object_id), bitmap


@dataclass
class Assembly:
    meta: tuple
    parts: dict = field(default_factory=dict)
    bitmap: int = 0
    complete: bool = False


class Inbox:
    def __init__(self):
        self.objects = {}

    def accept(self, packet, *, binding=None):
        if binding is None:
            raw = checked(packet)
            if len(raw) < DATA.size:
                raise ValueError("short DATA")
            tag, hint, session, source, obj, index, count, length, checksum = DATA.unpack_from(raw)
            chunk = raw[DATA.size:]
        else:
            session, source = binding
            context = BINDING.pack(session, source)
            raw = checked(context + packet)[len(context):]
            if len(raw) < COMPACT.size:
                raise ValueError("short compact DATA")
            hint, obj, seq, last, checksum = COMPACT.unpack_from(raw)
            tag, index, count = 0x10, seq >> 4, (seq & 15)+1
            length = (count-1)*CHUNK+last
            chunk = raw[COMPACT.size:]
        if (tag != 0x10 or count != max(1, (length+CHUNK-1)//CHUNK)
                or not 0 <= index < count <= MAX_FRAGMENTS
                or len(chunk) != min(CHUNK, length-index*CHUNK)):
            raise ValueError("invalid fragment")
        key = (session, source, obj)
        meta = (hint, length, checksum)
        state = self.objects.setdefault(key, Assembly(meta))
        if state.meta != meta or (index in state.parts and state.parts[index] != chunk):
            raise ValueError("conflicting fragment")
        state.parts[index] = chunk
        state.bitmap |= 1 << index
        delivery = None
        if not state.complete and state.bitmap == (1 << count)-1:
            body = b"".join(state.parts[i] for i in range(count))
            if crc32(body) != checksum:
                del self.objects[key]
                raise ValueError("object checksum")
            state.complete = True
            delivery = body
        return protect(ACK.pack(0x11, *key, state.bitmap)), delivery


class Transfer:
    def __init__(self, body, key, cap, *, compact=False):
        self.key = key
        self.frames = fragments(body, key, compact=compact)
        self.tries = [0] * len(self.frames)
        self.bitmap = 0
        self.cap = cap

    def next_index(self):
        eligible = [i for i, n in enumerate(self.tries) if n < self.cap and not self.bitmap & (1 << i)]
        return min(eligible, key=self.tries.__getitem__, default=None)

    def apply_ack(self, packet):
        key, bitmap = read_ack(packet)
        if key != self.key or bitmap >= 1 << len(self.frames):
            raise ValueError("ACK outside transfer")
        self.bitmap |= bitmap

    @property
    def confirmed(self):
        return self.bitmap == (1 << len(self.frames))-1
