"""Explicit, experimental M3 HF choice for previously unsettled wire fields."""
import struct
from zlib import crc32

from .net_m3 import Beacon, Claim, IdentitySlot, Slot, call_token

PROFILE = 0xE1 # local experiment only; never treat it as a registered profile
PREFIX = struct.Struct("!BBBBHIHIHHHBIBBB")
TRAFFIC = struct.Struct("!BBH")
MAP = struct.Struct("!HH")   # lane bitmap + proposed 2-byte echo delegate short ID
CLAIM_FIELDS = struct.Struct("!IH")
FULL_ID = struct.Struct("!BHBHB12sI")
ACK = struct.Struct("!IBB")
GRANT = struct.Struct("!HBBHH")
MAX_CONTROL = 128
TRANSPORT_ACK_SIZE = 15


def protect(raw):
    return raw + crc32(raw).to_bytes(4,"big")


def checked(packet):
    if not 4 < len(packet) <= MAX_CONTROL or protect(packet[:-4]) != packet:
        raise ValueError("bad experimental HF control length or CRC")
    return packet[:-4]


def transport_ack(packet):
    # The M2 packet carries its own CRC as well as the beacon's outer CRC.
    raw = checked(packet)
    if len(packet)!=TRANSPORT_ACK_SIZE or raw[0]!=0x11:
        raise ValueError("invalid compact transport ACK")
    return packet


def directory(stations):
    by_token = {}
    for short, call in stations.items():
        if not 1 <= short <= 65535 or call_token(call) in by_token:
            raise ValueError("unresolvable HF wire identifiers")
        by_token[call_token(call)] = call
    by_call = {call:short for short,call in stations.items()}
    return by_call,by_token


def prefix(kind, net, generation, cycle, source, *, backups=0, admissions=0, grants=0, flags=0):
    wide = cycle % 3 == 0
    return PREFIX.pack(kind,PROFILE,flags,0,net,generation,cycle,90*cycle,900,
                       220 if wide else 0,200 if wide else 0,(-cycle)%3,
                       call_token(source),backups,admissions,grants)


def encode_beacon(b, stations, backups, sequences):
    b.validate()
    ids,_ = directory(stations)
    has_admissions = bool(b.admissions or b.slots or b.responses)
    flags = int(b.cycle%3==0) + 2*int(has_admissions)
    names = b.admissions
    if len(backups) != 2 or len(set(backups)) != 2:
        raise ValueError("experimental HF fixture requires two ranked backups")
    raw = prefix(0,b.net,b.generation,b.cycle,b.source,backups=len(backups),
                 admissions=len(names)+len(b.responses),grants=len(b.slots)+len(b.responses),flags=flags)
    raw += TRAFFIC.pack(len(b.acknowledgements),1,b.cycle) + MAP.pack(b.mask,ids[b.delegate] if b.delegate else 0)
    raw += b"".join(struct.pack("!I",call_token(call)) for call in backups)
    raw += b"".join(ACK.pack(call_token(call),sequences[call],1) for call in names)
    raw += b"".join(ACK.pack(r.token,r.sequence,0) for r in b.responses)
    for a in b.slots+b.responses:
        if a.lane>7 or a.start%100 or a.end%100:
            raise ValueError("grant cannot fit existing lane/tenth-second fields")
        if isinstance(a,IdentitySlot):
            short, index = 0, len(names)+b.responses.index(a)
        else:
            short, index = ids[a.call], names.index(a.call) if a.call in names else 255
        raw += GRANT.pack(short,index,a.lane,a.start//100,(a.end-a.start)//100)
    raw += b"".join(transport_ack(p) for p in b.acknowledgements)
    if len(raw)+4 > MAX_CONTROL:
        raise ValueError("HF control cap exceeded")
    return protect(raw)


def decode_beacon(packet, stations, *, expected_backups, sessions, expected_net, expected_cycle):
    raw = checked(packet)
    if len(raw) < PREFIX.size+TRAFFIC.size+MAP.size:
        raise ValueError("short HF beacon")
    _,by_token = directory(stations)
    kind, prof, flags, backlog, net, gen, cycle, utc, period, wide_at, wide_len, until, src, nb, na, ng = PREFIX.unpack_from(raw)
    base = raw[:PREFIX.size]
    if (kind,prof,backlog,net,cycle,nb) != (0,PROFILE,0,expected_net,expected_cycle,2):
        raise ValueError("unexpected HF beacon profile or context")
    expected_flags = int(cycle%3==0)+2*int(bool(na or ng))
    if (not 1 <= gen <= 255 or src not in by_token or na>2 or ng>6 or
            base != prefix(0,net,gen,cycle,by_token[src],backups=nb,admissions=na,
                           grants=ng,flags=expected_flags)):
        raise ValueError("invalid HF prefix")
    offset = PREFIX.size
    count,cohort,round_id = TRAFFIC.unpack_from(raw,offset)
    if count>2 or (cohort,round_id)!=(1,cycle):
        raise ValueError("invalid HF traffic extension")
    offset += TRAFFIC.size
    mask,delegate_id = MAP.unpack_from(raw,offset)
    offset += MAP.size
    if (len(raw)!=offset+4*nb+ACK.size*na+GRANT.size*ng+count*TRANSPORT_ACK_SIZE
            or (delegate_id and delegate_id not in stations)):
        raise ValueError("HF count or echo delegate mismatch")
    listed = tuple(struct.unpack_from("!I",raw,offset+4*i)[0] for i in range(nb))
    if listed!=tuple(call_token(c) for c in expected_backups):
        raise ValueError("HF backup roster mismatch")
    offset += 4*nb
    admitted = []
    ack_records = []
    for i in range(na):
        token,seq,status = ACK.unpack_from(raw,offset+i*ACK.size)
        if status not in (0,1) or (status==1 and token not in by_token):
            raise ValueError("unresolved HF admission")
        ack_records.append((token,seq,status))
        if status==1:
            call = by_token[token]
            if call in sessions and sessions[call]!=seq:
                raise ValueError("HF admission sequence does not match local request")
            if call in admitted:
                raise ValueError("duplicate HF admission")
            admitted.append(call)
    offset += ACK.size*na
    slots, responses, used = [], [], set()
    for i in range(ng):
        short,index,lane,start,duration = GRANT.unpack_from(raw,offset+i*GRANT.size)
        record = ack_records[index] if index<na else None
        interval=(lane,100*start,100*(start+duration))
        if lane>7:
            raise ValueError("invalid HF grant lane")
        if short==0:
            if record is None or record[2]!=0 or index in used:
                raise ValueError("unresolved HF full-ID response grant")
            used.add(index)
            responses.append(IdentitySlot(*record[:2],*interval))
        else:
            if (short not in stations or
                    (index!=255 and (record is None or record[2]!=1 or
                                     by_token[record[0]]!=stations[short]))):
                raise ValueError("unresolved HF data grant")
            slots.append(Slot(stations[short],*interval))
    if any(i not in used for i,(_,_,status) in enumerate(ack_records) if status==0):
        raise ValueError("pending acknowledgement has no matching response slot")
    offset += GRANT.size*ng
    acks = tuple(transport_ack(raw[offset+i*TRANSPORT_ACK_SIZE:offset+(i+1)*TRANSPORT_ACK_SIZE])
                 for i in range(count))
    b = Beacon(net,gen,cycle,by_token[src],mask,tuple(slots),tuple(admitted),
               stations.get(delegate_id),acks,tuple(responses))
    b.validate()
    return b


def encode_claim(claim, net):
    return protect(prefix(2,net,claim.generation,claim.cycle,claim.source)
                   + CLAIM_FIELDS.pack(call_token(claim.predecessor),claim.last_beacon))


def decode_claim(packet, stations, *, expected_net, expected_cycle):
    raw = checked(packet)
    _,by_token=directory(stations)
    if len(raw)!=PREFIX.size+CLAIM_FIELDS.size:
        raise ValueError("bad HF claim length")
    kind, prof, flags, backlog, net, gen, cycle, utc, period, at, length, until, source, nb, na, ng = PREFIX.unpack_from(raw)
    predecessor,last = CLAIM_FIELDS.unpack_from(raw,PREFIX.size)
    if (net,cycle)!=(expected_net,expected_cycle) or source not in by_token or predecessor not in by_token:
        raise ValueError("unresolved HF claim")
    if (not 1 <= gen <= 255 or last>=cycle or
            raw[:PREFIX.size]!=prefix(2,net,gen,cycle,by_token[source])):
        raise ValueError("bad HF claim")
    return Claim(by_token[source],by_token[predecessor],gen,last,cycle)


def encode_identity(call, net, generation, cycle, sequence, nonce):
    from no_net import call_bytes
    return protect(FULL_ID.pack(PROFILE,net,generation,cycle,sequence,call_bytes(call),nonce))


def decode_identity(packet, *, net, generation, cycle):
    from no_net import read_call
    raw = checked(packet)
    if len(raw)!=FULL_ID.size:
        raise ValueError("bad HF identity length")
    profile,net_id,epoch,when,seq,call,nonce = FULL_ID.unpack(raw)
    if (profile,net_id,epoch,when)!=(PROFILE,net,generation,cycle):
        raise ValueError("stale or wrong HF identity exchange")
    return read_call(call),seq,nonce
