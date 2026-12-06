"""The web landing catalog ships this generated QSL, not the legacy test card."""
import json
from pathlib import Path
import sys

from scribe.asm import disassemble

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from build_landing_qsl import OUTPUT, landing_qsl


def test_public_landing_qsl_matches_source_and_station_roles():
    entries = json.loads((ROOT / "web/samples.json").read_text())
    entry = next(item for item in entries if item["id"] == "qsl")
    assert entry["landing"] and ROOT / entry["path"] == OUTPUT
    raw = OUTPUT.read_bytes()
    assert raw == landing_qsl()
    decoded = disassemble(raw)
    assert decoded.count("'W1AW'") == 2  # call and shadow
    assert "'K2XYZ'" in decoded  # TO RADIO table
    assert "'Newington, CT FN31'" in decoded
