"""Proposed built-in ids, byte costs and deterministic artwork from the supplied prototype."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "spec/line-styles/line-index"
sys.path[:0] = [str(INDEX), str(ROOT / "scribe")]
from scribe.format import W
from lineproto import xorshift

V = json.loads((ROOT / "spec/vectors/lstyle/proposed.json").read_bytes())


def test_proposed_selector_costs_and_noise():
    kinds = json.loads((INDEX / "index.json").read_bytes())["kinds"]
    assert sorted(map(int, kinds)) == list(range(1, 59))
    for key, row in kinds.items():
        assert row["lstyle_id"] == 63 + int(key)
        assert row["bytes"] == 2
    for row in V["selectors"]:
        w = W()
        if row["id"]:
            w.u8(7)
            w.u(row["id"])
        assert w.b.hex() == row["ops_hex"]
        if "kind" in row:
            assert kinds[str(row["kind"])]["lstyle_id"] == row["id"]
    for row in V["noise"]:
        rng = xorshift(row["seed"])
        assert [int(next(rng) * 2**32) for _ in row["outputs"]] == row["outputs"]


def test_index_regenerates(tmp_path):
    for script in INDEX.glob("*.py"):
        shutil.copy(script, tmp_path)
    env = dict(os.environ, PYTHONPATH=str(ROOT / "scribe"))
    subprocess.run([sys.executable, str(tmp_path / "build_index.py")], env=env, check=True)
    paths = ["index.json", "line-index.svg", "line-index.png"]
    swatches = json.loads((INDEX / "index.json").read_bytes())["swatches"]
    assert len({row["file"] for row in swatches}) == 118
    for name in [*paths, *(row["file"] for row in swatches)]:
        assert (tmp_path / name).read_bytes() == (INDEX / name).read_bytes(), name
