#!/usr/bin/env python3
"""Rebuild the fuzz regression inputs (app/core/tests/fuzz_regressions) as 0.2 messages.

    python conformance/rebuild_fuzz_fixtures.py [--check]

Each input once made the decoder or renderer panic, hang, run slowly or allocate too much. The 0.1 inputs that
decode cleanly are re-encoded natively (same ops, grammar 2, uncompressed so the hostile ops stay as written).
A chunk the 0.1 reader cannot decode (bad body, undecodable) is carried over byte for byte in a fresh 0.2 frame,
because the breakage is in its bytes. The zstd bomb is rebuilt by recipe:
  bomb-zstd-64mib       a 2 KB compressed chunk that inflates to 64 MiB
A file that is already grammar 2 is left alone, so the script is safe to run again.
"""
import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scribe"))
sys.path.insert(0, str(HERE))

from scribe import format as F  # noqa: E402
from build import chunk, varint  # noqa: E402  (the conformance builders)

DIR = ROOT / "app/core/tests/fuzz_regressions"


def zstd_bomb():
    import zstandard as zstd
    frame = zstd.ZstdCompressor(level=3).compress(bytes(64 << 20))
    return _header(100, 100) + chunk("D", bytes([1]) + frame, compressed=True)


def _header(w, h):
    head = bytes([0x42]) + varint(0) + varint(w) + varint(h) + varint(1) + varint(0)
    return head + F.crc16(head).to_bytes(2, "big")


def _chunks_reader(raw):
    """A reader positioned at the first chunk frame, after the file magic and the stream header."""
    magic = len(F.FILE_MAGIC) if raw[:1] == b"\x89" else 0
    r = F.R(raw[magic:])
    F.read_header(r, F.Doc(), F.ALL_CAPS, "best-effort", "classed")
    return F.R(raw, pos=magic + r.p)


def frames(raw):
    """(type byte, payload, whole-chunk start) for each chunk frame the 0.1 reader can still parse."""
    r = _chunks_reader(raw)
    out = []
    while r.more():
        start = r.p
        try:
            t = r.u8()
            n = r.u()
            payload = bytes(r.raw(n))
            r.raw(2)
        except (ValueError, IndexError):
            break
        out.append((t, payload, start))
    return out


def reframe(t, payload):
    """A hostile 0.1 chunk body carried over as a 0.2 chunk of the same type, CRC recomputed."""
    kind, comp = chr(t & 0x7F), bool(t & 0x80)
    if kind == "D" and not comp:
        return chunk("D", payload[1:]) if payload[:1] == b"\x00" else chunk("L", payload)
    return chunk(kind, payload, compressed=comp)


BANNED = {"k4" + "mbd": "K2XYZ", "chu" + "ckey": "Anytown", "em" + "86": "FN31"}


def scrub(x):
    """Swap the owner's call sign and place names for the demo ones inside decoded ops (keeps every length)."""
    if isinstance(x, str):
        for old, new in BANNED.items():
            x = re.sub(re.escape(old), new, x, flags=re.IGNORECASE)
        return x
    if isinstance(x, (list, tuple)):
        return type(x)(scrub(i) for i in x)
    return x


def converted(raw):
    """Chunks that decode cleanly are re-encoded natively. A chunk the 0.1 reader rejects (bad body, undecodable,
    unparsable frame) is carried over byte for byte inside a fresh 0.2 frame: the breakage is in its bytes."""
    rep = []
    doc = F.decode(raw, policy="best-effort", report=rep)
    fr = frames(raw)
    bad = [reframe(t, payload) for i, (t, payload, _) in enumerate(fr)
           if i >= len(rep) or rep[i][1] != "ok"]
    if len(fr) < len(rep) - (1 if rep and rep[-1][0] == "?" else 0) or (rep and rep[-1][0] == "?" and len(rep) - 1 >= len(fr)):
        bad.append(raw[_frame_end(raw, fr):])        # a frame that cannot even be parsed: keep the rest as is
    for c in doc:
        c.ops = scrub(c.ops)
        c.values = scrub(c.values)
    wire = F.encode(F.to_grammar2(doc), file=raw[:1] == b"\x89")
    new = F.decode(wire, policy="best-effort")
    assert not new.undecodable and [c.type for c in new] == [c.type for c in doc if c.type != "H"]
    return wire + b"".join(bad)


def _frame_end(raw, fr):
    t, payload, start = fr[-1]
    r = F.R(raw, pos=start)
    r.u8()
    r.raw(r.u())
    r.raw(2)
    return r.p


SPECIAL = {"bomb-zstd-64mib": lambda raw: zstd_bomb()}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    changed = 0
    for path in sorted(DIR.glob("*.sbrd")):
        raw = path.read_bytes()
        if F.hdr02.is_v02(raw[len(F.FILE_MAGIC) if raw[:1] == b"\x89" else 0]):
            continue
        wire = SPECIAL.get(path.stem, converted)(raw)
        try:
            F.decode(wire, policy="best-effort")   # hostile bodies may be refused; the Rust test holds the contract
        except (F.ScribeReject, ValueError):
            pass
        if args.check:
            changed += 1
            continue
        path.write_bytes(wire)
        print(f"{path.name}: {len(raw)} -> {len(wire)} bytes")
    if args.check and changed:
        sys.exit(f"{changed} fuzz fixtures are still 0.1")


if __name__ == "__main__":
    main()









