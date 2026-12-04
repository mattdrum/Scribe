"""Candidate VHF simplex audio/PCM loopback; not a radio or approved wire profile."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import struct
import wave
from zlib import crc32

import numpy as np

from .net_m3 import call_token, hand_raise, read_join

FS, BAUD = 12_000, 1200
SPS = FS // BAUD
MAX = 192
SYNC = bytes.fromhex("aaaaaaaad391d391")
EXPECT = np.unpackbits(np.frombuffer(SYNC, dtype=np.uint8))
SIGNED = EXPECT.astype(np.int32) * 2 - 1
N = np.arange(SPS)
MARK = 2*np.pi*1200*N/FS
SPACE = 2*np.pi*2400*N/FS
OSC = np.array([np.cos(MARK), np.sin(MARK), np.cos(SPACE), np.sin(SPACE)])
TONE = OSC[[1, 3]]


def encode(payload):
    if not 0 < len(payload) <= MAX:
        raise ValueError("VHF candidate frame exceeds 1..192 B")
    body = bytes((len(payload),)) + payload
    bits = np.unpackbits(np.frombuffer(SYNC+body+crc32(body).to_bytes(4,"big"), dtype=np.uint8))
    return (12_000 * TONE[bits].reshape(-1)).astype("<i2")


def decode(pcm):
    """Search all sample phases; use both quadratures and require frame CRC."""
    raw = np.asarray(pcm, dtype=np.float64)
    if raw.ndim != 1 or not np.isfinite(raw).all():
        raise ValueError("invalid VHF PCM input")
    for phase in range(SPS):
        count = (len(raw)-phase)//SPS
        if count < len(EXPECT)+48:
            continue
        bins = raw[phase:phase+count*SPS].reshape(count,SPS) @ OSC.T
        powers = np.square(bins[:,0:2]).sum(axis=1), np.square(bins[:,2:4]).sum(axis=1)
        bits = (powers[1] > powers[0]).astype(np.uint8)
        candidates = np.flatnonzero(np.correlate(bits.astype(np.int32)*2-1, SIGNED,"valid")
                                    == len(EXPECT))
        for s in candidates:
            start = s+len(EXPECT)
            length = int(np.packbits(bits[start:start+8])[0])
            end = start+8*(1+length+4)
            if not 0 < length <= MAX or end > len(bits):
                continue
            body = np.packbits(bits[start:end]).tobytes()
            if body[-4:] == crc32(body[:-4]).to_bytes(4,"big"):
                return body[1:-4]
    raise ValueError("VHF sync or CRC rejected")


@dataclass(frozen=True)
class Timing:
    cycle: int

    @property
    def broad(self):
        return self.cycle % 3 == 0

    @property
    def group(self):
        return self.cycle % 4

    @property
    def join_stop(self):
        return 9800 if self.broad else 5800

    def join(self, call):
        if call_token(call) % 4 != self.group:
            return None
        seed = struct.pack("!HI", self.cycle, call_token(call))
        slot = int.from_bytes(hashlib.blake2s(seed, digest_size=2).digest(),"big") % (2 if self.broad else 1)
        start = 1800 + 4000*slot
        return start, start+4000


@dataclass(frozen=True)
class Burst:
    name: str
    start: int
    end: int
    pcm: np.ndarray
    at: int


def dispatch(name, payload, start, window, *, lead=300, tail=300):
    """Keyed occupancy includes both transitions; append a full silent cycle guard."""
    if min(start, lead, tail, *window) < 0:
        raise ValueError("negative time")
    pcm = encode(payload)
    end = start + lead + (len(pcm)*1000+FS-1)//FS + tail
    if start < window[0] or end > window[1]:
        raise ValueError("VHF burst does not fit its window")
    return Burst(name,start,end,pcm,start+lead)


def collides(a,b):
    return max(a.start,b.start) < min(a.end,b.end)


def try_join(timing, call, sequence, *, heard_beacon, clock_ok, busy=False,
             lead=300, tail=300):
    interval = timing.join(call)
    if not heard_beacon or not clock_ok or busy or interval is None:
        return None
    try:
        return dispatch("join", hand_raise(call,sequence), interval[0], interval,
                        lead=lead, tail=tail)
    except ValueError:
        return None


def receive_joins(*attempts):
    """Receiver sees full keyed intervals; hidden overlapping bursts both fail."""
    accepted = []
    for i, a in enumerate(attempts):
        if any(collides(a,b) for j,b in enumerate(attempts) if i != j):
            continue
        try:
            accepted.append(read_join(loopback(a)))
        except ValueError:
            pass
    return tuple(accepted)


def loopback(burst, *, seed=8206, save=None):
    rng = np.random.default_rng(seed)
    pcm = np.concatenate((np.zeros(137,dtype="<i2"), burst.pcm, np.zeros(23,dtype="<i2")))
    pcm = (pcm.astype(np.int32)+rng.integers(-700,701,size=len(pcm))).astype("<i2")
    if save is not None:
        # Exclusive creation: do not overwrite existing audio files.
        with Path(save).open("xb") as handle:
            with wave.open(handle,"wb") as out:
                out.setparams((1,2,FS,0,"NONE","not compressed"))
                out.writeframes(pcm.tobytes())
        with wave.open(str(save),"rb") as incoming:
            if (incoming.getnchannels(),incoming.getsampwidth(),incoming.getframerate()) != (1,2,FS):
                raise ValueError("bad loopback WAV format")
            pcm = np.frombuffer(incoming.readframes(incoming.getnframes()),dtype="<i2")
    return decode(pcm)


# The VHF candidate changes the outer audio framing only. Beacon/schedule
# payloads below use the v0 prefix, 6-byte admission ACK and 8-byte grant.
CONTROL = struct.Struct("!BBBBHIHIHHHBIBBB")
ACK = struct.Struct("!IBB")
GRANT = struct.Struct("!HBBHH")


def control(timing, controller, *, admitted=None):
    ack = b"" if admitted is None else ACK.pack(admitted[0],admitted[1],1)
    slot = (timing.join_stop+2000,17500)
    grant = b"" if admitted is None else GRANT.pack(1,0,0,slot[0]//100,(slot[1]-slot[0])//100)
    data = CONTROL.pack(int(admitted is not None),3,int(timing.broad)+2*int(bool(ack)),0,
                        1,1,timing.cycle,18*timing.cycle,180,18,
                        (80 if timing.broad else 0),(-timing.cycle)%3,
                        call_token(controller),0,int(bool(ack)),int(bool(grant)))
    body = data+ack+grant
    return body+crc32(body).to_bytes(4,"big")


def read_control(packet, *, expected_call, expected_cycle, request=None):
    if len(packet)<CONTROL.size+4 or packet[-4:] != crc32(packet[:-4]).to_bytes(4,"big"):
        raise ValueError("invalid VHF control CRC or length")
    (kind,profile,flags,backlog,net,generation,cycle,epoch,period,broad_start,broad_len,
     until,controller,backups,acks,grants) = CONTROL.unpack_from(packet)
    timing = Timing(expected_cycle)
    schedule = request is not None
    if ((kind,profile,flags,backlog,net,generation,cycle,epoch,period,broad_start,
         broad_len,until,controller,backups,acks,grants)
            != (int(schedule),3,int(timing.broad)+2*int(schedule),0,1,1,expected_cycle,
                expected_cycle*18,180,18,80 if timing.broad else 0,(-expected_cycle)%3,
                call_token(expected_call),0,int(schedule),int(schedule))):
        raise ValueError("VHF controller, cycle, or schedule mismatch")
    expected_size = CONTROL.size+4+int(schedule)*(ACK.size+GRANT.size)
    if len(packet) != expected_size:
        raise ValueError("invalid VHF control record size")
    if not schedule:
        return timing
    token,seq,status = ACK.unpack_from(packet,CONTROL.size)
    short,ack_idx,lane,start,duration = GRANT.unpack_from(packet,CONTROL.size+ACK.size)
    start,end = 100*start,100*(start+duration)
    if ((token,seq) != tuple(request) or status != 1 or not short or ack_idx != 0 or lane != 0
            or not timing.join_stop+2000 <= start < end <= 17500):
        raise ValueError("VHF grant is not bound to this request or time slot")
    return start,end


def demo(save=None):
    # Only one RF channel. Search for a test call in the cycle's allowed group.
    timing = Timing(3)
    controller = "N0SIM"
    call = next(c for i in range(1,100) if timing.join(c := f"N{i}SIM") is not None)
    b = dispatch("beacon",control(timing,controller),0,(0,1800))
    heard = read_control(loopback(b),expected_call=controller,expected_cycle=timing.cycle)
    interval = heard.join(call)
    j = try_join(heard,call,0,heard_beacon=True,clock_ok=True)
    accepted, = receive_joins(j)
    s = dispatch("schedule",control(timing,controller,admitted=accepted),timing.join_stop,
                 (timing.join_stop,timing.join_stop+2000))
    slot = read_control(loopback(s),expected_call=controller,expected_cycle=heard.cycle,
                        request=(call_token(call),0))
    body = bytes(range(64))
    payload = b"\x01" + body
    d = dispatch("data",payload,slot[0],slot)
    result = loopback(d,save=save)
    bursts = (b,j,s,d)
    if result != payload or any(collides(a,k) for i,a in enumerate(bursts) for k in bursts[:i]):
        raise RuntimeError("VHF timing or payload mismatch")
    return dict(bytes=len(body),join_slot_ms=interval,bursts_keyed_ms={
        x.name:[x.start,x.end] for x in bursts},idle_guard_ms=500)
