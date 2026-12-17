import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOGUE = ROOT / "spec/v02/linekinds.json"


def test_catalogue_matches_generator():
    subprocess.run([sys.executable, str(ROOT / "tools/gen_linekinds.py"), "--check"], check=True)


def test_catalogue_kinds_and_controls():
    kinds = json.loads(CATALOGUE.read_bytes())
    assert len(kinds) == 196
    assert Counter(kind["tier"] for kind in kinds) == {"builtin": 131, "recipe": 65}
    assert [kind["id"] for kind in kinds] == [*range(126), *range(128, 198)]
    by_id = {kind["id"]: kind for kind in kinds}

    ds_kinds = {77, 90, 92, 96, 98, 99}
    assert {kind["id"] for kind in kinds if kind["ds_marker"]} == ds_kinds
    assert {kind["id"] for kind in kinds if kind["controls"]["size"] == "DS"} == ds_kinds
    for kind_id in (*range(114, 126), 159):
        assert by_id[kind_id]["controls"]["size"] == "GAP"
    for kind_id in range(160, 168):
        assert by_id[kind_id]["controls"]["size"] == "PS"
