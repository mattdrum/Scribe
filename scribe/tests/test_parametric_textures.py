import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scribe"))
from scribe.parametric.texture import registry
from scribe.parametric.texgen import render_texture


def test_all_core_texture_fields():
    vectors=json.loads((ROOT/"spec/parametric/core-texture-vectors.json").read_text())
    for v in vectors["presets"]:
        row,_=registry()[v["id"]]
        assert hashlib.sha256(render_texture(row,16,16,1).tobytes()).hexdigest()==v["sha256"]
