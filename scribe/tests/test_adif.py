"""ADIF log -> QSO report card (scribe/adif.py). Synthetic data only."""
import subprocess
import sys
from pathlib import Path

import pytest

from scribe import adif, records as RC
from scribe.format import decode

DATA = Path(__file__).parent / "data" / "adif_synthetic_pota.adi"
ALLOWED = {"W1AW", "K2XYZ", "WA4XAB", "KA0XTT", "W1QTH"}


def _log():
    return adif.read_log(DATA.read_text())


def test_parse_header_and_records():
    h, r = adif.parse_adif("Synthetic\n<ADIF_VER:5>3.1.4 <EOH>\n<CALL:5>K2XYZ <GRIDSQUARE:6>FN31pr <EOR>\n")
    assert h == {"ADIF_VER": "3.1.4"}
    assert r == [{"CALL": "K2XYZ", "GRIDSQUARE": "FN31pr"}]
    # header starting with a tag, lower-case markers, repeated field keeps the first value
    h, r = adif.parse_adif("<ADIF_VER:5>3.1.4 <eoh><call:4>W1AW <GRIDSQUARE:4>FN42 <GRIDSQUARE:4>FN20 <eor>")
    assert h == {"ADIF_VER": "3.1.4"} and r == [{"CALL": "W1AW", "GRIDSQUARE": "FN42"}]


def test_end_markers_inside_fields_are_data():
    body = "<CALL:4>W1AW <COMMENT:5><EOH> <EOR><CALL:5>K2XYZ<NAME:6>Renée<COMMENT:5><EOR><EOR>"
    expected = [{"CALL": "W1AW", "COMMENT": "<EOH>"},
                {"CALL": "K2XYZ", "NAME": "Renée", "COMMENT": "<EOR>"}]
    assert adif.parse_adif(body) == ({}, expected)
    assert adif.parse_adif("<PROGRAMID:5><EOH><eoh>" + body) == ({"PROGRAMID": "<EOH>"}, expected)


def test_synthetic_log_rules():
    log = _log()
    assert len(log.contacts) >= 30
    assert len({c.band for c in log.contacts}) >= 3
    assert {c.call for c in log.contacts} | {log.station} <= ALLOWED
    for c in log.contacts:                       # no Tennessee grids (EM55-EM66 area)
        la, lo = adif.grid_centre(c.grid)
        assert not (34.9 <= la <= 36.7 and -90.3 <= lo <= -81.6), c.grid
    assert log.my_grid == "FN31PR" and log.refs == ["XX-0001"] and log.station == "W1AW"


def test_band_from_freq_and_bad_grid():
    log = adif.read_log("<CALL:5>K2XYZ <FREQ:5>7.030 <GRIDSQUARE:4>ZZ99 <MY_GRIDSQUARE:4>FN31 <EOR>")
    c = log.contacts[0]
    assert c.band == "40m" and c.grid is None and log.notes
    with pytest.raises(adif.AdifError):
        adif.read_log("<CALL:5>K2XYZ <EOR>", my_grid="nope")
    with pytest.raises(adif.AdifError):
        adif.read_log("no records here")


def test_qso_record_fields():
    log = adif.read_log("<CALL:5>W1QTH <QSO_DATE:8>20261205 <TIME_ON:4>1312 <FREQ:6>14.062 <MODE:2>CW "
                        "<RST_SENT:3>599 <GRIDSQUARE:6>FN31pr <TX_PWR:2>10 <MODE:3>SSB <EOR>")
    d = RC.unkv(RC.QSO, adif.qso_record(log.contacts[0])[1])
    assert d["CALL"] == "W1QTH" and d["MODE"] == RC.MODES.index("CW") and d["FREQ"] == 14062000
    assert d["TIME_ON"] == 13 * 60 + 12 and d["TX_PWR"] == 10 and d["RST_SENT"] == "599"
    assert RC.grid_unpack(d["GRIDSQUARE"] >> 3, d["GRIDSQUARE"] & 7 or 8) == "FN31pr"


@pytest.mark.parametrize("labels", ["plain", "box"])
def test_card_round_trip(labels):
    log = _log()
    raw = adif.card_bytes(log, labels=labels)
    doc = decode(raw)
    rec = [op for c in doc if c.type == "r" for op in c.ops]
    assert sum(op[0] == "QSO" for op in rec) == len(log.contacts)
    assert ("GRID", *RC.grid_pack("FN31PR")) in [tuple(op) for op in rec]
    draw = [op for c in doc if c.type == "D" for op in c.ops]
    assert any(op[0] == "MAPVIEW" for op in draw)
    # one line per (call, grid) endpoint per band worked there
    assert sum(op[0] == "MLINE" for op in draw) == len({(c.call, c.grid, c.band) for c in log.contacts})
    texts = [op[2] for op in draw if op[0] == "TEXT"]
    assert "W1AW at XX-0001" in texts and any(t.startswith("36 QSOs in ") for t in texts)
    assert raw == adif.card_bytes(log, labels=labels)      # deterministic
    assert len(raw) < (3500 if labels == "plain" else 4000)


def test_fit_bounds_contains_points():
    pts = [adif.grid_centre(g) for g in ("FN31pr", "CN87", "EL96")]
    la0, lo0, la1, lo1 = adif.fit_bounds(pts, 1.0, pad=0.08)
    for la, lo in pts:
        assert la1 < la < la0 and lo0 < lo < lo1


def test_cli(tmp_path):
    out = tmp_path / "card.sbrd"
    r = subprocess.run([sys.executable, str(Path(__file__).parents[1] / "scribe.py"), "adif2qso", str(DATA),
                        str(out), "--legend", "mode"], capture_output=True, text=True, check=True)
    assert out.stat().st_size == int(r.stdout.split()[0]) and "36 QSO records" in r.stdout
