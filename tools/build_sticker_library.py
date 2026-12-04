"""Compile library 11's trusted packed paths for renderers using the core op engine."""
import json
from pathlib import Path
import sys
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scribe"))
from scribe.parametric.stickers import STICKERS, TONES, unpack, to_svg_shapes
from scribe.svgio import compile_svg

def main():
    symbols=[]
    for row in STICKERS:
        body=to_svg_shapes(unpack(row["packed"]))
        doc=compile_svg(f'<svg viewBox="0 0 128 128">{body}</svg>')
        symbols.append([op for chunk in doc for op in chunk.ops])
    data={"symbols":symbols,"tones":[s["id"] for s in TONES]}
    raw=json.dumps(data,separators=(",",":")).encode()
    (ROOT/"spec/parametric/sticker-ops-v1.zlib").write_bytes(zlib.compress(raw,9))

if __name__=="__main__":
    main()
