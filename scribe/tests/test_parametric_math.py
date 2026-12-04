import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scribe"))
from scribe.parametric import mathkit as m


def test_frozen_math_vectors():
    rows=json.loads((ROOT/"spec/parametric/reference/math-vectors.json").read_text())["vectors"]
    for row in rows:
        raw=bytes.fromhex(row["payload"])
        root=m.decode(raw)
        assert m.encode(root)==raw,row["name"]
        assert m.lin(root)==row["linear"]
        for display,key in ((True,"layout_display"),(False,"layout_inline")):
            if key in row:
                box,_=m.layout_math(root,display)
                assert m.box_hash(box)[:16]==row[key]["sha256_16"], row["name"]
