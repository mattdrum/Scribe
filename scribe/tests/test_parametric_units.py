from fractions import Fraction
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe.parametric import units


def test_unit_reference_vectors():
    vectors = json.loads((ROOT / "spec/parametric/reference/vectors-units.json").read_text())["vectors"]
    for v in vectors:
        kind = v["name"]
        if kind == "conv_exact":
            assert units.convert(Fraction(v["value"]), v["from_unit"], v["to_unit"]) == Fraction(v["exact"])
        elif kind in ("render", "render_lock"):
            opts = v.get("flags", {"lock":v.get("lock",False)})
            actual = units.render(Fraction(v["wire_value"]), v["wire_unit"], v.get("role"), v["system"], v["locale"], **opts)
            assert actual == v["expect"]
        elif kind == "time_render":
            assert units.render_time(v["utc_minutes"],v["date_days_since_2020"],v["zone_tag"],v["viewer_offset_min"],v["h12"],v["locked"]) == (v["expect"],v["converted"])
        elif kind == "round_half_away":
            assert units.rha(Fraction(v["value"]),v["decimals"]) == v["scaled_integer"]
