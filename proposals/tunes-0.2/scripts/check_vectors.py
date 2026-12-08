"""Re-derive every tune vector from its wire bytes and compare with the stored result."""
import json, os, sys, copy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tune_ref as T
from tune_resolve import load_library, resolve
from libenc import ops_bytes
from libupdate import check_update
import editor_hybrid as E

lib = load_library()
vec = json.load(open(os.path.join(HERE, "..", "vectors", "tune-vectors.json")))["vectors"]
bad = 0


def j(x):
    if isinstance(x, (list, tuple)):
        return [j(y) for y in x]
    if isinstance(x, bytes):
        return x.hex()
    return x


for v in vec:
    err = []
    k = v["kind"]
    if k == "play":
        l = copy.deepcopy(lib)
        if v.get("library_change"):
            l["entries"][16]["retired"] = True
        w = bytes.fromhex(v["wire_hex"])
        ref, nxt = T.decode_ref(w)
        ops, st = resolve(ref, l)
        if nxt != len(w): err.append("trailing bytes")
        if j(ops) != v["resolved_ops"]: err.append("ops differ")
        if (ops_bytes(ops) if ops else b"").hex() != v["resolved_ops_hex"]: err.append("ops bytes differ")
        if st["played"] != v["result"]: err.append("result differs")
    elif k == "parse":
        w = bytes.fromhex(v["wire_hex"]); p = 0; offs = []; dec = []
        while p < len(w):
            ref, p = T.decode_ref(w, p); offs.append(p); dec.append({kk: j(vv) for kk, vv in ref.items()})
        if offs != v["next_offsets"] or dec != v["decoded"]: err.append("parse differs")
    elif k == "reject":
        try:
            T.decode_ref(bytes.fromhex(v["wire_hex"])); err.append("not rejected")
        except ValueError:
            pass
    elif k == "library_update":
        bad_lib = copy.deepcopy(lib); bad_lib["entries"][9] = dict(bad_lib["entries"][10])
        good = copy.deepcopy(lib); nxt_id = max(lib["entries"]) + 1; good["entries"][nxt_id] = dict(lib["entries"][9]); good["entries"][nxt_id]["title"] = "CQ Fanfare (alt)"
        if check_update(lib, bad_lib)[0] or not check_update(lib, good)[0]: err.append("update rule")
    elif k == "editor":
        p = E.TunePlacement.from_library(4)
        if p.to_wire().hex() != v["stock_wire_hex"]: err.append("stock wire")
        p.change_pitch(0, p.resolved_events(lib)[-1][2][0][1] + 2, lib)
        if p.to_wire().hex() != v["edited_wire_hex"]: err.append("edited wire")
    bad += bool(err)
    print("ok " if not err else "BAD", v["name"], err)
print(len(vec), "vectors,", bad, "bad")
sys.exit(1 if bad else 0)
