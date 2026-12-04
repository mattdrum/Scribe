"""QUILL offline file modem."""
import argparse
import json
from pathlib import Path
import struct
import sys
import wave

from .capture import WIDE_RATE, read_capture, write_capture
from .phy import CHUNK, RATE, decode_frame, render
from .radio import Grant, SimRadio
from .session import exchange, heartbeat_session, replay
from .station import Receiver
from transport import MAX_FRAGMENTS


def binding_options(parser):
    parser.add_argument("--session", type=int, default=1)
    parser.add_argument("--source", type=int, default=1)


def main(argv=None):
    parser = argparse.ArgumentParser(description="QUILL HF file modem (simulated radio)")
    commands = parser.add_subparsers(dest="command", required=True)
    tx = commands.add_parser("tx", help="record an opaque transfer")
    tx.add_argument("payload", type=Path)
    tx.add_argument("capture", type=Path)
    tx.add_argument("--seed", type=int)
    tx.add_argument("--wide", action="store_true", help="use M2 also for short objects")
    tx.add_argument("--impaired", action="store_true", help="reverse order, erase one DATA, replay a duplicate")
    tx.add_argument("--object", type=int, default=1)
    tx.add_argument("--from-call")
    tx.add_argument("--to-call")
    binding_options(tx)
    rx = commands.add_parser("rx", help="replay a recording and deliver one verified object")
    rx.add_argument("capture", type=Path)
    rx.add_argument("payload", type=Path)
    rx.add_argument("--to-call", help="unwrap a directed message addressed to this station")
    binding_options(rx)
    listen = commands.add_parser("listen", help="decode all nine lanes and list receptions")
    listen.add_argument("capture", type=Path)
    binding_options(listen)
    hb = commands.add_parser("heartbeats", help="record randomized no-net listening stations")
    hb.add_argument("capture", type=Path)
    hb.add_argument("calls", nargs="+")
    hb.add_argument("--grid", default="FN31")
    hb.add_argument("--beats", type=int, default=3)
    hb.add_argument("--seed", type=int, default=8203)
    hb.add_argument("--minimum", type=int, choices=(120, 240), default=240)
    hb.add_argument("--wanted", action="store_true")
    bench = commands.add_parser("bench-sim", help="simulate a radio diagnostic without hardware")
    bench.add_argument("--ptt", choices=("cat","serial","vox"), default="cat")
    from .virtual_rig_m4 import SCENARIOS
    bench.add_argument("--scenario", choices=SCENARIOS, default="pass")
    bench.add_argument("--legacy-echo", action="store_true")
    bench.add_argument("--trace", type=Path, help="write a new offline JSON diagnostics file")
    audit = commands.add_parser("audit-sim", help="check a saved offline Bench diagnostics file")
    audit.add_argument("trace", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "tx":
            log = transmit_file(args)
        elif args.command == "rx":
            log = receive_file(args)
        elif args.command == "bench-sim":
            from .virtual_rig_m4 import run_bench
            log,record=run_bench(args.ptt,args.scenario,compact=not args.legacy_echo)
            if args.trace:
                with args.trace.open("x") as stream:
                    stream.write(record+"\n")
            print(json.dumps(log))
            return {"ready":0,"suppressed":1,"fault":2}[log["status"]]
        elif args.command == "audit-sim":
            from .virtual_rig_m4 import audit_export
            log=audit_export(args.trace.read_text())
        elif args.command == "listen":
            receiver = Receiver((args.session, args.source))
            for event in replay(args.capture, receiver):
                visible = {k: v for k, v in event.items() if k not in ("packet", "ack", "body")}
                if event["kind"] == "data":
                    visible["delivered_bytes"] = None if event["body"] is None else len(event["body"])
                print(json.dumps(visible))
            log = dict(heard=sorted(receiver.station.direct))
        else:
            log = heartbeat_session(args.capture, args.calls, args.grid, args.beats,
                                    args.seed, args.minimum, args.wanted)
        print(json.dumps(log))
        if args.command == "rx":
            return int(log["status"] != "delivered")
        return int(log.get("confirmed") is False)
    except (ValueError, OSError, EOFError, struct.error, wave.Error) as exc:
        print(json.dumps(dict(status="rejected", reason=str(exc))), file=sys.stderr)
        return 1


def transmit_file(args):
    with args.payload.open("rb") as stream:
        body = stream.read(CHUNK * MAX_FRAGMENTS + 1)
    key = args.session, args.source, args.object
    if (args.wide or args.impaired or len(body) > CHUNK or key != (1, 1, 1)
            or args.from_call or args.to_call):
        return exchange(body, args.capture, seed=8202 if args.seed is None else args.seed,
                        key=key, impaired=args.impaired, from_call=args.from_call, to_call=args.to_call)
    radio = SimRadio()
    first, iq = radio.capture(render(body), Grant(1, RATE, 22 * RATE),
                              8101 if args.seed is None else args.seed)
    write_capture(args.capture, first, iq)
    return dict(status="captured", rate_hz=RATE, events=radio.events)


def receive_file(args):
    index = args.capture / "index.json"
    meta = json.loads(index.read_text()) if index.is_file() else {}
    if not isinstance(meta, dict):
        raise ValueError("invalid capture metadata")
    if meta.get("rate_hz") == RATE:
        if args.to_call:
            raise ValueError("directed decoding requires a bound wideband transfer")
        first, iq = read_capture(args.capture)
        result = decode_frame(iq, first)
        log = dict(status=result.status, onset_tick=result.onset)
        body = result.payload
        if body is None:
            return log
    else:
        receiver = Receiver((args.session, args.source), args.to_call or "N0RX")
        objects = []
        for event in replay(args.capture, receiver):
            if event["kind"] != "data" or event["body"] is None:
                continue
            body = event["body"]
            if args.to_call:
                msg = receiver.station.receive(body, event["end_tick"] / WIDE_RATE)
                if msg is None:
                    continue
                body = msg.body
            objects.append(body)
        if len(objects) != 1:
            raise ValueError(f"expected one complete object, recovered {len(objects)}")
        body, = objects
        log = dict(status="delivered")
    with args.payload.open("xb") as stream:
        stream.write(body)
    return dict(log, bytes=len(body))


if __name__ == "__main__":
    raise SystemExit(main())
