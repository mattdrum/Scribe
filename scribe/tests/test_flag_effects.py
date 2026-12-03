"""Receiver-side flag references and gradients compose before transmission."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT / "scribe"))

from scribe import flags, libs
from scribe.builder import Builder
from scribe.render import render_png, surface_to_pil


def test_catalogue_pins_the_compiled_flags():
    catalog = json.loads((Path(__file__).resolve().parents[2] / "web/flags.json").read_text())
    assert len(catalog) == len({row["code"] for row in catalog}) == 263
    assert {str(row["id"]) for row in catalog} == flags.symbols().keys()
    for row in catalog:
        assert row["requires"] == [13,1,libs.lib_hash(13).hex()]
    assert libs.lib_hash(14) == hashlib.sha256((libs.ROOT/"lib/symbol-effects-v1.json").read_bytes()).digest()[:4]


def test_color_gradient_uses_the_composited_source_alpha():
    b = Builder(96,64,bg="white")
    b.reqlib(13,14)
    japan = 20000 + 9*26 + 15
    b.hdr_ops.extend([("COLORA",65,255,0,0,255),("COLORA",66,0,0,255,255),
                      ("LINGRAD",67,-24,0,24,0,[(0,66),(255,67)])])
    b.use(flags.EFFECT_BASE + (japan*2+1)*65536+67,48,32,1)
    image = surface_to_pil(render_png(b.build())).convert("RGB")
    assert image.getpixel((10,32)) == (255,255,255)
    assert image.getpixel((26,32))[0] > 225
    assert image.getpixel((69,32))[2] > 225
    r,g,blue = image.getpixel((48,32))
    assert 110 < r < 145 and g == 0 and 110 < blue < 145
