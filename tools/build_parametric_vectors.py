"""Write small complete streams used for cross-decoder ADR 0017 checks."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scribe"))
from scribe import format as f, lexicon
from scribe.parametric import graphkit, mathkit
from scribe.parametric.emoji import characters

def vectors():
    data=f.Chunk("r",[("DATASET",1,[],[("W1AW",[3,6,4,5]),("Riverbend",[4,3,5,4])])])
    def stream(ops,extra=(),header_ops=()):
        return f.encode([f.Chunk("H",list(header_ops),w=300,h=180,bg=16),*extra,f.Chunk("D",ops)])
    tree,_=mathkit.parse_latex(r"\frac{a+b}{c}")
    g=graphkit.Graph(1)
    g.nodes=[dict(shape=1,label="Riverbend"),dict(shape=2,label="W1AW")]
    g.edges=[dict(a=0,b=1,label="check in")]
    return {
        "chartx":stream([("CHARTX",7,{"box":((20,20),150,100),"data":1,"text":{"title":"W1AW"}})], [data]),
        "prim_tfx":stream([("PRIM",6,(10,10),{"size":80,"time":872}),
                           ("TFX",{"outline":(3,2),"slant":64}),("TEXT",(100,60),"W1AW"),("TFX",{})]),
        "texture":stream([("FILL",18),("RECT",(2,2),100,100)],header_ops=[("TEXTURE",17,1,{"seed":7,"angle":16})]),
        "chart_units":stream([("CHARTX",1,{"yaxis":{"unit":128+2}})],[data]),
        "emoji_sticker":stream([("USE",1024,(50,50),16),("USE",1281,(120,50),16)], [lexicon.chunk(lexicon.code_text("W1AW "+characters()[1],box=(5,90,150,40)))]),
        "math":stream([("MATH",(150,90),{"display":True,"size":24},mathkit.encode(tree))]),
        "diagram":stream([("DIAGRAM",(5,5),graphkit.encode(g))]),
        "alt":stream([("TEXT",(10,40),"W1AW"),("ALT",5,1,"W1AW bulletin"),("CIRCLE",(90,90),10),("ALT",4,None,"")])
    }


if __name__=="__main__":
    out=ROOT/"spec/parametric/streams"
    check="--check" in sys.argv[1:]
    if not check:
        out.mkdir(exist_ok=True)
    for name,raw in vectors().items():
        path=out/(name+".sbrd")
        if check:
            if path.read_bytes()!=raw:
                raise SystemExit(f"stale vector: {name}")
        else:
            path.write_bytes(raw)
