"""Parent-side run of blind_r6 (child wrote the generator but hit its iteration cap first)."""
import sys
sys.path.insert(0, "research/card-gen/gen/blindtest3")
from blind_r6 import build
from scribe.format import encode, as_file, decode
from scribe.render import render_png

data = as_file(encode(build()))
out = "research/card-gen/gen/blindtest3/out/r6.sbrd"
open(out, "wb").write(data)
print("r6 bytes:", len(data))
info = {}
render_png(decode(data), path=out.replace(".sbrd", ".png"), scale=3.0, info=info)
print("incomplete:", info.get("incomplete"))
print("warnings:", info.get("warnings"))
