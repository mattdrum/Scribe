"""Print the README starter-library table (markdown) with occasions and sizes."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import libfile, tune_ref as T

lib = libfile.parse(open(os.path.join(HERE, "..", "library", "tunes-starter-v1.stlb"), "rb").read())
cat = {e["id"]: e for e in json.load(open(os.path.join(HERE, "..", "library", "tunes-starter-catalog.json")))["entries"]}
print("| id | tune | category | occasions | TUNE bytes | as id | as notes |")
print("|---|---|---|---|---|---|---|")
tid = tas = 0
for i in sorted(lib["entries"]):
    e = lib["entries"][i]
    ref = T.encode_tune(i)
    occ = ", ".join(cat[i].get("occasions", []))
    tid += len(ref); tas += len(e["ops_bytes"])
    print(f"| {i} | {e['title']} | {e['group']} | {occ} | `{ref.hex()}` | {len(ref)} B | {len(e['ops_bytes'])} B |")
import sys as _s
print(f"totals: as id {tid} B, as notes {tas} B", file=_s.stderr)
