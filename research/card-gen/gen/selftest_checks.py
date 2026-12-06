"""Self-test for gen/checks.py: proves every machine check fires on a deliberately broken doc.

Each probe builds a minimal card containing exactly one defect class, encodes it, and asserts the
audit reports it. Run: .venv-scribe/bin/python research/card-gen/gen/selftest_checks.py
Exit 0 = all checks verified working; exit 1 = a check failed to fire (checker regression).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scribe.builder import Builder
from scribe.format import encode, as_file
from checks import audit_doc


def build(fn):
    b = Builder(640, 520)
    fn(b)
    return as_file(encode(b.build()))


PROBES = []


def probe(name, expect_substr):
    def deco(fn):
        PROBES.append((name, fn, expect_substr))
        return fn
    return deco


@probe("state leak: thick line then caption without reset", "smear")
def _(b):
    b.style(width=12)
    b.line(50, 300, 590, 300)          # motif stroke, width stays 12 (stream 24)
    b.text(60, 340, "caption after thick line")


@probe("table overflow: cell wider than column", "overflows column")
def _(b):
    b.table(20, 20, [80], 24, [["Header"], ["a very long callsign string that must not fit"]], size=14)


@probe("edge margin: table 3px from bottom edge", "from the bottom edge")
def _(b):
    # 2 rows x 24 = 48 px tall; place so its bottom sits 3 px above the canvas edge
    b.table(20, 520 - 48 - 3, [80], 24, [["x"], ["y"]], size=9)


@probe("overlap: filled panel under table corner", "partially overlaps")
def _(b):
    b.rect(100, 100, 200, 150, fill="#2e7d4f")
    b.style(width=1)
    b.table(250, 150, [80, 90], 24, [["A", "B"], ["c", "d"]], size=9)


@probe("dims without M3_DRAW anchor (GAPS P2)", "no preceding M3_DRAW")
def _(b):
    import scribe.dims as D
    b.extrude(1, [(0, 0), (60, 0), (60, 40), (0, 40)], depth=20)
    # no camera/light/draw3d -> no M3_DRAW op; dims still appended
    b.dims(D.setup(), D.lin((0, 0, 0), (60, 0, 0), offset=("y", -15)))


@probe("dims with malformed 2-tuple offset (GAPS P1 desync)", "desyncs mid-stream")
def _(b):
    import scribe.dims as D
    b.extrude(1, [(0, 0), (60, 0), (60, 40), (0, 40)], depth=20)
    b.camera(yaw_deg=30, pitch_deg=20)
    b.light()
    b.draw3d(1, 320, 260, scale=2.0)
    # raw item with offset=(dx, dy): encoder accepts it, payload desyncs at decode (see repro_dims_desync.py)
    b.dims(D.setup(), ("LIN", (0, 0, 0), (60, 0, 0), (10, -20), None))


@probe("clean card: no failures expected", None)
def _(b):
    g = b.lingrad(0, 0, 0, 520, [(0.0, "#0b1026"), (1.0, "#3d5afe")])
    b.rect(0, 0, 640, 520, fill=g)
    b.style(width=1, tcolor="#ffffff")
    b.text(320, 60, "clean card", size=18, align="c")
    b.table(40, 120, [90, 110], 24, [["Call", "Time"], ["W1AW", "08:30"]], size=9)


def main():
    ok = True
    for name, fn, expect in PROBES:
        data = build(fn)
        r = audit_doc(data)
        if expect is None:
            good = not r["failures"]
            detail = "clean" if good else "; ".join(r["failures"])[:120]
        else:
            hits = [f for f in r["failures"] if expect in f]
            good = bool(hits)
            detail = hits[0][:120] if hits else "NO MATCH — got: " + "; ".join(r["failures"])[:120] or "(no failures)"
        print(f"{'PASS' if good else 'FAIL'}  {name}\n      -> {detail}")
        ok = ok and good
    print("\nselftest:", "ALL CHECKS VERIFIED" if ok else "CHECKER REGRESSION")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
