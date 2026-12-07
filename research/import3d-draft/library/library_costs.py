"""Library-file size, reference cost and Lite subset for the 3D object library (draft numbers)."""
from __future__ import annotations
import sys, json
sys.path.insert(0, "/workspace/scribe-02/import3d")
sys.path.insert(0, "/workspace/scribe-02/import3d/library")
import libcost as LC, registry as RG
from scribe_ops import ops_bytes, zsize

LITE = ["lattice-tower", "yagi", "dipole", "radio", "tree-evergreen", "house", "car-sedan", "globe"]


def main():
    reg = RG.registry()
    rows, allb = [], b""
    for slug, f in reg.items():
        e = f()
        b = ops_bytes(LC.renumber(e.ops, {}))
        allb += b
        rows.append({"slug": slug, "category": e.category, "inline": len(b), "fallback": e.fallback,
                     "groups": e.groups, "lite": slug in LITE})
    lite_b = b""
    for slug in LITE:
        lite_b += ops_bytes(LC.renumber(reg[slug]().ops, {}))
    res = {"entries": len(rows), "sum_inline": sum(r["inline"] for r in rows), "library_zstd19": zsize(allb),
           "lite_entries": LITE, "lite_sum_inline": sum(r["inline"] for r in rows if r["lite"]),
           "lite_zstd19": zsize(lite_b), "rows": rows}
    json.dump(res, open("/workspace/scribe-02/import3d/out/library_summary.json", "w"), indent=1)
    print({k: v for k, v in res.items() if k != "rows"})


if __name__ == "__main__":
    main()
