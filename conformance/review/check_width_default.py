"""R64-02: validate the review oracle and optionally census tracked shipped SVG previews.

Run from the repository root with PYTHONPATH=scribe. Only the optional in-process
comparison substitutes the candidate Python receiver's initial D width; the writer,
decoded bytes, and installed receiver files are not modified.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

from scribe import format as F, render, svgio

FIXTURE = Path(__file__).with_name("width-default-r64-02.json")
ROOTS = ("scribe/samples", "samples/gallery", "app/web/examples")


def svg(doc, value):
    # Model only the reviewed D entry condition, not H/T, form, symbol,
    # annotation or locally synthesized paint state.
    d_bodies = {id(c.ops) for c in doc if c.type == "D"}

    class ReviewInterpreter(render.Interpreter):
        def exec_ops(self, ops, st, fields=None):
            if id(ops) in d_bodies:
                st["width"] = value
            return super().exec_ops(ops, st, fields=fields)

    backend = svgio.SvgBackend(hershey_paths=True)
    ReviewInterpreter(backend, None).run(doc)
    return backend.svg()


def check():
    row = json.loads(FIXTURE.read_text())
    wire = bytes.fromhex(row["stream_hex"])
    assert hashlib.sha256(wire).hexdigest() == row["sha256"]
    doc = F.decode(wire)
    assert F.encode(doc, file=False) == wire
    for value, expected_key in [(2, "baseline"), (1, "candidate")]:
        paths = [item for item in ET.fromstring(svg(doc, value)).iter()
                 if item.tag.rsplit("}", 1)[-1] == "line" and item.get("stroke")]
        got = [(float(item.get("y1")), float(item.get("stroke-width", "1"))) for item in paths]
        expected = [(r["y"], r[expected_key]) for r in row["strokes"]]
        assert got == expected, (value, got, expected)


def census():
    paths = subprocess.check_output(["git", "ls-files", "-z", "--", *ROOTS]).decode().split("\0")
    results = {"scope": list(ROOTS), "tested": 0, "unchanged": 0, "affected": [], "unassessed": []}
    for name in sorted(p for p in paths if p.endswith(".sbrd")):
        results["tested"] += 1
        before = Path(name).read_bytes()
        try:
            # Page 0, t=0 is the shipped preview view, not all pages/times.
            baseline = svg(F.decode(before), 2)
            candidate = svg(F.decode(before), 1)
        except (ValueError, OSError, RuntimeError) as error:
            results["unassessed"].append({"file": name, "exception": type(error).__name__})
            continue
        if baseline != candidate:
            results["affected"].append(name)
        else:
            results["unchanged"] += 1
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--census", action="store_true")
    args = parser.parse_args()
    check()
    if args.census:
        print(json.dumps(census(), indent=2))
    else:
        print("R64-02: exact stream and both Python presentation oracles passed.")
