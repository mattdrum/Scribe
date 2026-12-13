#!/usr/bin/env python3
"""The no-growth ledger (ADR D16): exact byte sizes of every shipped sample card and of 12 frozen canaries.

    python tools/size_ledger.py --check     # CI: fail when a card got bigger without being named in SIZE-HISTORY.md
    python tools/size_ledger.py --write     # accept the current sizes (do this when a size drops or is attributed)

Shipped cards are measured as committed. The canaries are the 12 conformance cards, decoded and re-encoded by the
current encoder with robust compression, so an encoder change that makes the same message bigger shows up even when no
card file changed. Growth is allowed only when the path appears in history/SIZE-HISTORY.md (say why there).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scribe"))
LEDGER = ROOT / "history" / "size-ledger.json"
HISTORY = ROOT / "history" / "SIZE-HISTORY.md"
CANARIES = ["qsl", "diagram", "ics213", "map", "chart", "schematic", "tree3d_anim", "signed_qsl", "template",
            "fields_only", "multipage", "orbit"]


def shipped():
    names = subprocess.check_output(["git", "ls-files", "scribe/samples/*.sbrd", "samples/*.sbrd"], cwd=ROOT, text=True).split()
    return {n: (ROOT / n).stat().st_size for n in sorted(set(names)) if (ROOT / n).exists()}


def canaries():
    from scribe import format as F
    out = {}
    for name in CANARIES:
        path = f"conformance/valid/{name}.sbrd"
        doc = F.decode((ROOT / path).read_bytes(), policy="best-effort")
        out[path] = len(F.encode(doc, compress="robust", file=True))
    return out


def measure():
    return {"shipped": shipped(), "canaries": canaries()}


def main():
    now = measure()
    if "--write" in sys.argv:
        LEDGER.parent.mkdir(exist_ok=True)
        LEDGER.write_text(json.dumps(now, indent=1, sort_keys=True) + "\n")
        print(f"ledger written: {len(now['shipped'])} shipped cards, {len(now['canaries'])} canaries")
        return
    old = json.loads(LEDGER.read_text())
    attributed = HISTORY.read_text() if HISTORY.exists() else ""
    grew, new = [], []
    for kind in ("shipped", "canaries"):
        for path, size in now[kind].items():
            before = old[kind].get(path)
            if before is None:
                new.append(path)
            elif size > before and path not in attributed:
                grew.append(f"{path}: {before} -> {size} B")
    gone = [p for k in ("shipped", "canaries") for p in old[k] if p not in now[k]]
    for line in grew:
        print("GREW", line)
    if new or gone:
        print("ledger out of date (cards added or removed): run python tools/size_ledger.py --write")
    if grew or new or gone:
        sys.exit(1)
    total = sum(now["shipped"].values())
    print(f"no growth: {len(now['shipped'])} shipped cards ({total} B), {len(now['canaries'])} canaries")


if __name__ == "__main__":
    main()
