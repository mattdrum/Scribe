"""Dynamic cold admission for the experimental offline HF control profile."""
from pathlib import Path
import tempfile

from . import granted_m3 as bridge, net_m3 as hf, hf_control_m3 as wire
from .capture import WIDE_RATE
from .net_transfer_m3 import through_iq
from .phy import RATE
from .radio import Grant, SimRadio
from .station import Receiver
from transport import fragments


class Admission:
    """Controller-side pending requests and leased, single-cycle identity turns."""
    def __init__(self, primary, *, net=1, generation=1, ttl=3):
        self.primary, self.net, self.generation, self.ttl = primary,net,generation,ttl
        self.queue = hf.JoinQueue()
        self.received = {}
        self.beacon = None

    def expire(self, cycle):
        for key, noticed in tuple(self.received.items()):
            if key not in self.queue.pending or cycle-noticed>=self.ttl:
                self.received.pop(key)
                if cycle-noticed>=self.ttl:
                    self.queue.pending.pop(key,None)

    def hear(self, packet, *, cycle, lane, start, end, mask=0x82):
        self.expire(cycle)
        if not self.queue.hear(packet,cycle=cycle,lane=lane,start=start,end=end,mask=mask):
            return False
        token, seq, _, _ = hf.read_join(packet)
        key = token,seq
        if key in self.queue.pending:
            self.received.setdefault(key,cycle)
        return True

    def schedule(self, cycle, mask=0x82):
        if self.beacon is not None and cycle<=self.beacon.cycle:
            raise ValueError("cannot replace a live or stale schedule")
        self.expire(cycle)
        slots, admitted = self.queue.schedule(cycle,mask)
        eligible = next((k for k in self.received
                         if self.queue.pending.get(k,False) is None and self.received[k]<cycle),None)
        responses = ()
        if eligible is not None:
            start = 42_000 if cycle%3==0 else hf.CONTROL_END
            possible = [(s,lane) for s in range(start,hf.ECHO_START,20_000)
                        for lane in hf.lanes(mask)[1:]]
            chosen = next(((s,lane) for s,lane in possible
                           if not any(k.lane==lane and k.start==s for k in slots)),None)
            if chosen is None and slots:
                victim = slots[-1]
                slots = slots[:-1]
                chosen = victim.start,victim.lane
            if chosen and len(slots)<6:
                # An established net must not consume both ACK positions
                # forever. Deferred admission confirmations are repeated.
                admitted = admitted[:1]
                s,lane=chosen
                responses = (hf.IdentitySlot(*eligible,lane,s,s+20_000),)
        self.beacon = hf.Beacon(self.net,self.generation,cycle,self.primary,mask,slots,admitted,
                                responses=responses)
        self.beacon.validate()
        return self.beacon

    def bind(self, packet, *, cycle, lane, start, end):
        b = self.beacon
        if b is None or b.cycle!=cycle:
            return False
        try:
            call,seq,nonce = wire.decode_identity(packet,net=self.net,generation=self.generation,cycle=cycle)
        except ValueError:
            return False
        if not any((r.token,r.sequence,r.lane)==(hf.call_token(call),seq,lane)
                   and r.start<=start<end<=r.end for r in b.responses):
            return False
        return self.queue.bind(call,seq,nonce)


def send_identity(station,sequence,nonce,radio):
    """Return the decoded full ID from one granted, recorded virtual burst."""
    if type(radio) is not SimRadio:
        raise TypeError("only the offline simulated radio is allowed")
    turn=station.identity_grant(sequence)
    if turn is None:
        raise ValueError("no current identity-only grant")
    abs_start=station.cycle*hf.PERIOD
    start=(abs_start+turn.start)*RATE//1000
    end=(abs_start+turn.end)*RATE//1000
    if radio.tick<start-RATE:
        radio.tick=start-RATE  # virtual idle time, not a synthetic key event
    raw=wire.encode_identity(station.call,station.net,station.generation,station.cycle,sequence,nonce)
    samples=hf.render_hf_control(raw)
    first,iq=radio.capture(samples,Grant(start*9+turn.lane,start,end),seed=8251)
    decoded=hf.decode_hf_control(iq,len(raw))
    if not decoded:
        raise ValueError("identity waveform failed to decode")
    pkt,onset=decoded
    origin=abs_start*RATE//1000
    return pkt,turn.lane,(first+onset-origin)*1000//RATE,(radio.tick-origin)*1000//RATE


def demo(path):
    controller,call,sequence="N0SIM","N3SIM",7
    backups=("N1SIM","N4SIM")
    roster=dict(enumerate((controller,*backups),start=1))
    admitting=Admission(controller)
    member=hf.Station(call,controller,backups)

    def beacon(cycle):
        # Only the source/backup directory is needed for an unknown pending
        # token. After full ID is heard, the fixture installs its short ID.
        event=admitting.schedule(cycle)
        records={call:sequence} if call in event.admissions else {}
        pkt=through_iq(wire.encode_beacon(event,roster,backups,records),8240+cycle)
        return wire.decode_beacon(pkt,roster,expected_backups=backups,sessions=records,
                                  expected_net=1,expected_cycle=cycle)

    member.advance(0)
    member.hear_beacon(beacon(0))
    if not admitting.hear(through_iq(hf.hand_raise(call,sequence),8240),cycle=0,
                          lane=1,start=24_000,end=31_000):
        raise RuntimeError("join request did not pass")
    member.advance(1)
    member.hear_beacon(beacon(1))
    if member.grants():
        raise RuntimeError("pending status must not authorize DATA")
    radio=SimRadio()
    pkt,lane,start,end=send_identity(member,sequence,0x7810,radio)
    if not admitting.bind(pkt,cycle=1,lane=lane,start=start,end=end):
        raise RuntimeError("scheduled full ID did not bind")
    roster[4]=call
    member.advance(2)
    member.hear_beacon(beacon(2))
    slot,=member.grants()
    key=(1,4,10)
    body=bytes(range(96))
    packet,=fragments(body,key,compact=True)
    tx=SimRadio(keyup=WIDE_RATE//2,tail=WIDE_RATE//2)
    bridge.send_data(member,slot,packet,Path(path)/"data",tx)
    received=list(bridge.receive_data(member,slot,Path(path)/"data",Receiver((1,4),controller)))
    if [e["body"] for e in received]!=[body]:
        raise RuntimeError("admitted DATA did not recover exact bytes")
    return dict(join_cycle=0,identity_cycle=1,data_cycle=2,raw_bytes=len(body),
                identity_ms=[start,end],lane=slot.lane)


def main():
    import json
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(demo(tmp),indent=2))


if __name__=="__main__":
    main()
