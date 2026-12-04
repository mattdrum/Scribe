"""Run from the repository root with python -m quill.modem."""
import argparse
import json
from pathlib import Path
import sys
import wave

from .capture import read_capture, write_capture
from .phy import CHUNK, RATE, decode_frame, render
from .radio import Grant, SimRadio


def main(argv=None):
    parser = argparse.ArgumentParser(description="QUILL HF file modem (simulated radio)")
    commands = parser.add_subparsers(dest="command", required=True)
    tx = commands.add_parser("tx", help="schedule one opaque DATA fragment into a new capture")
    tx.add_argument("payload", type=Path)
    tx.add_argument("capture", type=Path)
    tx.add_argument("--seed", type=int, default=8101)
    rx = commands.add_parser("rx", help="replay a capture and deliver CRC-checked bytes")
    rx.add_argument("capture", type=Path)
    rx.add_argument("payload", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "tx":
            with args.payload.open("rb") as stream:
                samples = render(stream.read(CHUNK + 1))
            radio = SimRadio()
            first, iq = radio.capture(samples, Grant(1, RATE, 22 * RATE), args.seed)
            write_capture(args.capture, first, iq)
            log = dict(status="captured", rate_hz=RATE, events=radio.events)
        else:
            first, iq = read_capture(args.capture)
            result = decode_frame(iq, first)
            log = dict(status=result.status, onset_tick=result.onset)
            if result.payload is None:
                print(json.dumps(log))
                return 1
            with args.payload.open("xb") as stream:
                stream.write(result.payload)
            log["bytes"] = len(result.payload)
        print(json.dumps(log))
        return 0
    except (ValueError, OSError, EOFError, wave.Error) as exc:
        print(json.dumps(dict(status="rejected", reason=str(exc))), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
