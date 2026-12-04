import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scribe"))
from scribe import format as f


def test_chart_template_and_future_field():
    w = f.W()
    f.encode_ops([("CHARTX", 16, {})], w)
    assert w.b == bytes.fromhex("6b 02 10 00")
    raw = bytes.fromhex("6b 05 10 80 80 04 ff 00")
    assert f.decode_ops(f.R(raw), len(raw), version=2)[0] == ("CHARTX", 16, {})


def test_header_versions():
    def version(ops):
        w = f.W()
        f.write_header(w, [f.Chunk("D", ops)])
        return w.b[0]
    assert version([("CHART", (0,0), 10, 10, 1, 1)]) == 1
    assert version([("REPEAT", 2, 1, 0, 0, [("CHARTX", 1, {})])]) == 2


def test_registered_geometries_render():
    from scribe.render import render_png
    for kind in range(17):
        doc=[f.Chunk("H",w=128,h=96),
             f.Chunk("r",[("DATASET",1,[],[("A",[2,5,4]),("B",[3,6,4]),("C",[1,2,1])])]),
             f.Chunk("D",[("CHARTX",0,{"kind":(kind,0)})])]
        assert render_png(doc).get_width()==128
