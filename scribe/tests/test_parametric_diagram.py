import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scribe"))
from scribe.parametric import graphkit as gk


def test_layout_and_pav_vectors():
    data=json.loads((ROOT/"spec/parametric/reference/diagram-vectors.json").read_text())
    for row in data["pav"]:
        assert gk.pav(row["desired"],row["spacing"])==row["result"]
    for row in data["vectors"]:
        payload=bytes.fromhex(row["payload"])
        graph=gk.decode(payload)
        geom=gk.layout(graph)
        assert gk.encode(graph)==payload
        assert [geom["W"],geom["H"]]==row["geometry"]["size"],row["name"]
        expected = row["geometry"]
        assert [[n[k] for k in ("cx","cy","w","h")] for n in geom["nodes"]] == expected["nodes"]
        assert [[list(p) for p in route] for route in geom["routes"]] == expected["routes"]
        assert [list(p) for p in geom["labels"]] == expected["labels"]
        for key in ("crossings","layers","reversed"):
            assert geom[key] == expected[key]

