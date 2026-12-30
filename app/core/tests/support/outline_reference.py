"""Summarize the Python pen and metrics for every glyph of the requested pinned faces."""
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scribe"))
from scribe import outline

outline.set_receiver_profile("full")


def summarize(fid):
    face = outline.resolve(fid)
    glyphs = []
    for cp, name in sorted(face.cmap.items()):
        digest = hashlib.sha256()
        for op, *points in face.glyph_path(name, 0, 0, 1):
            digest.update(op.encode("ascii"))
            for x, y in points:
                digest.update(struct.pack("<dd", x + 0., y + 0.))
        glyphs.append((cp, face._gid(name), face.advances[name], digest.hexdigest()))
    return (fid, glyphs, [(a, b, k) for (a, b), k in face.kerning.items() if k])


json.dump([summarize(int(fid)) for fid in sys.argv[1:]], sys.stdout)
