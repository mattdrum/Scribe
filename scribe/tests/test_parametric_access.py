from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scribe"))
from scribe import format as f
from scribe.parametric.access import descriptions
from scribe.svgio import to_svg


def test_alt_bytes_target_order_and_svg_escaping():
    w=f.W()
    f.encode_ops([("ALT",4,None,"")],w)
    assert w.b==bytes.fromhex("6f 02 04 00")
    ops=[("ALT",1,None,"orphan"),("TEXT",(0,10),"one"),("ALT",0,None,"old"),
         ("ALT",0,None,"first & last"),("CIRCLE",(30,30),5),("ALT",4,None,""),
         ("RECT",(0,0),5,5),("ALT",1,1,"read first")]
    result=descriptions(ops,{},[])
    assert [r["text"] for r in result]==["read first","first & last"]
    svg=to_svg([f.Chunk("H",w=100,h=100),f.Chunk("D",ops)])
    assert "<desc>read first\nfirst &amp; last</desc>" in svg
