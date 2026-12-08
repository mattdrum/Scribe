"""Shared verify-loop harness for blindtest cards (guide section 5)."""
import json
import os
import sys

REPO = "/home/mdrummonds/Scribe"
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "research", "card-gen", "gen"))

from scribe.format import encode, as_file, decode  # noqa: E402
from scribe.render import render_png  # noqa: E402
from scribe import hershey  # noqa: E402
from checks import audit_doc  # same code path as the gen/checks.py CLI  # noqa: E402

OUT = os.path.join(REPO, "research", "card-gen", "gen", "blindtest", "out")


def text_w(s, size=12, font_id=0):
    """Measured text width in px at given tsize (same measurement checks.py uses)."""
    _, w = hershey.place(font_id, str(s), 0, 0, size, 0)
    return float(w)


def run_card(name, build_fn, scale=3.0):
    """encode -> decode round-trip -> render(info=) -> checks audit; writes .sbrd + .png."""
    doc = build_fn()
    data = as_file(encode(doc))          # must not raise
    d2 = decode(data)                    # round-trip
    info = {}
    render_png(d2, info=info)            # require incomplete == [] and no warnings
    sbrd_path = os.path.join(OUT, name + ".sbrd")
    png_path = os.path.join(OUT, name + ".png")
    with open(sbrd_path, "wb") as f:
        f.write(data)
    render_png(d2, path=png_path, scale=scale)
    r = audit_doc(data)
    return {
        "name": name,
        "bytes": len(data),
        "incomplete": info.get("incomplete"),
        "warnings": info.get("warnings"),
        "failures": r["failures"],
        "check_warnings": r["warnings"],
        "png": png_path,
    }


def report(results):
    out = []
    for res in results:
        status = "OK" if not (res["failures"] or res["incomplete"]) else "FAIL"
        line = f"[{status}] {res['name']}: {res['bytes']} B | incomplete={res['incomplete']} render_warn={res['warnings']} audit_fail={len(res['failures'])} audit_warn={len(res['check_warnings'])}"
        out.append(line)
        for f in res["failures"]:
            out.append("    FAIL: " + f)
        for w in res["check_warnings"]:
            out.append("    warn: " + w)
    print("\n".join(out))
    return out
