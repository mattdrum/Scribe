"""Shared verify loop for blind test round 3 (guide section 5).

Usage: from common import verify; verify(build_doc, "r1", frames=[0.0, 6.0, 12.0])
- encode -> as_file -> decode round-trip
- render with info= at each requested t (default [0.0]); require incomplete == [] and no warnings
- run checks.py audit on the .sbrd bytes; print FAIL/WARN detail
- save PNGs at scale 3.0 into out/
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))   # /home/mdrummonds/Scribe
OUT = os.path.join(HERE, "out")


def verify(build_doc, rid, frames=(0.0,), scale=3.0):
    sys.path.insert(0, REPO)
    from scribe.format import encode, as_file, decode
    from scribe.render import render_png

    doc = build_doc()
    data = as_file(encode(doc))          # must not raise
    d2 = decode(data)                    # round-trip
    os.makedirs(OUT, exist_ok=True)
    sbrd = os.path.join(OUT, f"{rid}.sbrd")
    with open(sbrd, "wb") as f:
        f.write(data)

    ok = True
    for i, t in enumerate(frames):
        info = {}
        png = os.path.join(OUT, f"{rid}_t{t:g}.png" if len(frames) > 1 else f"{rid}.png")
        render_png(d2, path=png, scale=scale, t=t, info=info)
        inc, warn = info.get("incomplete", []), info.get("warnings", [])
        status = "OK " if not inc and not warn else "BAD"
        if inc or warn:
            ok = False
        print(f"[{rid}] render t={t:g} -> {os.path.basename(png)}  {status} "
              f"incomplete={inc} warnings={warn}")

    # machine audit (checks.py) on the file bytes
    sys.path.insert(0, os.path.join(REPO, "research", "card-gen", "gen"))
    import checks
    r = checks.audit_doc(data)
    for msg in r["failures"]:
        print(f"[{rid}] CHECK-FAIL: {msg}")
        ok = False
    for msg in r["warnings"]:
        print(f"[{rid}] check-warn: {msg}")
    if not r["failures"] and not r["warnings"]:
        print(f"[{rid}] checks.py: clean (0 failures, 0 warnings)")
    elif not r["failures"]:
        print(f"[{rid}] checks.py: no failures, {len(r['warnings'])} warning(s) above")

    print(f"[{rid}] bytes={len(data)} roundtrip=ok render+audit={'PASS' if ok else 'FAIL'}")
    return ok


if __name__ == "__main__":
    import importlib.util
    rid = sys.argv[1]
    spec = importlib.util.spec_from_file_location(f"blind_{rid}", os.path.join(HERE, f"blind_{rid}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    frames = getattr(mod, "FRAMES", (0.0,))
    verify(mod.build_doc, rid, frames=frames)
