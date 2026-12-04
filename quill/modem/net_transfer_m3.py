"""Deterministic offline HF transfer across admitted grants, erasure and failover."""
from dataclasses import dataclass
from pathlib import Path
import random
import tempfile

from . import granted_m3 as bridge, hf_control_m3 as wire, net_m3 as hf
from .capture import WIDE_RATE
from .phy import RATE
from .radio import SimRadio
from .station import Receiver
from transport import Transfer, read_ack


@dataclass
class Sender:
    station: hf.Station
    transfer: Transfer
    seen_authority: tuple | None = None

    def feedback(self):
        beacon = self.station.direct
        if beacon is None:
            return
        authority = beacon.source, beacon.generation
        if authority != self.seen_authority:
            # A new controller's valid snapshot can be partial. Do not OR in
            # acknowledgements from a previous controller after takeover.
            self.seen_authority = authority
            self.transfer.bitmap = 0
        for packet in beacon.acknowledgements:
            key, _ = read_ack(packet)
            if key == self.transfer.key:
                self.transfer.apply_ack(packet)


def through_iq(packet, seed):
    if len(hf.render_hf_control(packet))+RATE>hf.CONTROL_END*RATE//1000:
        raise ValueError("ACK-bearing control frame exceeds 22 seconds")
    result = hf.decode_hf_control(hf.hf_channel_capture(packet,seed=seed),len(packet))
    if result is None:
        raise ValueError("reference HF control failed to decode")
    return result[0]


def replay(path, *, size=1000, erase_fragment=1, backup_misses=()):
    """Backups maintain state only from DATA they actually hear.

    Delivery occurs once from the active receiver. The example covers an
    outage before completion; persistence after an already-completed transfer
    is outside the fixture. CAP limits the finite replay even if every ACK
    or every later data opportunity is absent.
    """
    if not 225 <= size <= 1000:
        raise ValueError("fixture requires 3 to 9 DATA fragments")
    primary, backup, name, standby = "N0SIM", "N1SIM", "N2SIM", "N3SIM"
    stations = dict(enumerate((primary,backup,name,standby),start=1))
    roster = (backup,standby)
    local = hf.Station(name,primary,roster)
    backup_local = hf.Station(backup,primary,roster)
    key = (1,3,9)
    body = random.Random(8217).randbytes(size)
    sender = Sender(local,Transfer(body,key,4,compact=True))
    receivers = {c:Receiver(key[:2],c) for c in (primary,backup)}
    latest = {c:None for c in receivers}
    radio = SimRadio(keyup=WIDE_RATE//2,tail=WIDE_RATE//2)
    trace, deliveries = [], []
    for cycle in range(48):
        local.advance(cycle)
        backup_local.advance(cycle)
        row = dict(cycle=cycle,authority=None,fragment=None,acked=sender.transfer.bitmap)
        trace.append(row)
        if cycle in (3,4):
            if cycle==4:
                claim = backup_local.propose()
                if claim is None:
                    raise RuntimeError("backup was not eligible after two missed beacons")
                packet = through_iq(wire.encode_claim(claim,1),8220+cycle)
                claim = wire.decode_claim(packet,stations,expected_net=1,expected_cycle=cycle)
                if not local.hear_claim(claim):
                    raise RuntimeError("client rejected eligible backup claim")
            if local.grants():
                raise RuntimeError("stale DATA grant survived a missed beacon")
            continue
        active = primary if cycle<3 else backup
        row["authority"] = active
        hold = cycle==5
        start = 42_000 if cycle%3==0 else hf.CONTROL_END
        slot = hf.Slot(name,7,start,start+20_000)
        ack = latest[active]
        beacon = hf.Beacon(1,1 if active==primary else 2,cycle,active,0x82,
                           () if hold else (slot,), (name,) if cycle in (0,6) else (),
                           None, () if ack is None else (ack,))
        packet = through_iq(wire.encode_beacon(beacon,stations,roster,{name:1}),8220+cycle)
        decoded = wire.decode_beacon(packet,stations,expected_backups=roster,
                                     sessions={name:1},expected_net=1,expected_cycle=cycle)
        if not local.hear_beacon(decoded):
            raise RuntimeError("client rejected expected beacon")
        if cycle<3:
            backup_local.hear_beacon(decoded)
        sender.feedback()
        row["acked"] = sender.transfer.bitmap
        if sender.transfer.confirmed:
            break
        if hold:
            if local.grants():
                raise RuntimeError("controller holdoff carried DATA")
            continue
        index = sender.transfer.next_index()
        if index is None:
            break
        row["fragment"] = index
        sender.transfer.tries[index] += 1
        erased = index==erase_fragment and sender.transfer.tries[index]==1
        capture = path / f"cycle-{cycle:03}"
        bridge.send_data(local,slot,sender.transfer.frames[index],capture,radio,
                         seed=8230+cycle,erase=erased)
        for reception in bridge.scan_data(local,slot,capture):
            for peer in (active,backup) if active==primary else (backup,):
                if peer==backup and active==primary and index in backup_misses:
                    continue
                event = receivers[peer].accept(reception)
                if event["kind"]=="data":
                    latest[peer] = event["ack"]
                    if peer==active and event["body"] is not None:
                        deliveries.append(event["body"])
    return dict(body=body, deliveries=deliveries, confirmed=sender.transfer.confirmed,
                tries=sender.transfer.tries,trace=trace, simulated_ptt=sum(x[0]=="ptt_on" for x in radio.events))


def main():
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size",type=int,default=1000)
    parser.add_argument("--backup-misses-first",action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        result = replay(Path(tmp),size=args.size,backup_misses=(0,) if args.backup_misses_first else ())
    exact = result.pop("deliveries")==[result.pop("body")]
    print(json.dumps(result|dict(exact_single_delivery=exact),indent=2))
    if not exact or not result["confirmed"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
