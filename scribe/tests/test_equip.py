"""Equipment dictionary (SPEC section 29): data integrity, wire codec, mismatch policy, rendering, matching."""
import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import equip as E  # noqa: E402
from scribe import dims as DM  # noqa: E402
from scribe.format import decode, encode, compute_caps, Doc  # noqa: E402
from scribe.builder import Builder  # noqa: E402
from scribe.render import render_png  # noqa: E402

EQ = ROOT / "spec" / "equipment"
D = E.load()
VECTORS = json.loads((EQ / "vectors.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ data
def test_counts_and_categories():
    assert D.size("rig") >= 300                      # the brief asks for 300+ transceivers, receivers, SDRs, handhelds
    for cat in ("rig", "computer", "antenna", "tower", "rotator", "software", "amplifier", "tuner",
                "feedline", "power", "interface", "accessory", "mode"):
        assert D.size(cat) > 0, cat
    assert set(E.CAT) == {"rig", "computer", "antenna", "tower", "rotator", "software", "amplifier", "tuner",
                          "feedline", "power", "interface", "accessory", "mode"}


@pytest.mark.parametrize("file,cat", list(E.FILE_CAT.items()))
def test_csv_matches_json_and_ids_are_dense(file, cat):
    with open(EQ / f"{file}.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    ents = D.cats[E.CAT[cat]]
    assert len(rows) == len(ents)
    assert [int(r["id"]) for r in rows] == list(range(len(rows)))
    assert [e["id"] for e in ents] == list(range(len(ents)))


def test_names_are_unique_within_a_category():
    for c, ents in D.cats.items():
        names = [E._norm(E.entry_name(E.CAT_NAME[c], e)) for e in ents]
        assert len(names) == len(set(names)), E.CAT_NAME[c]


def test_every_rig_has_a_source_and_numbers_only_with_one():
    for e in D.cats[E.CAT["rig"]]:
        assert e.get("source_url", "").startswith("http"), e["model"]
        assert e.get("make") and e.get("model")
        if "max_power_w" in e:
            assert 0 < e["max_power_w"] <= 2000


def test_popular_rigs_have_one_byte_codes():
    for name in ("Icom IC-7300", "Yaesu FT-991A", "Yaesu FT-891", "Elecraft KX3", "Icom IC-705"):
        i = D.find("rig", name)
        assert i is not None and i < 128, name


def test_sample_specs_match_sources():
    lmr = D.entry("feedline", D.find("feedline", "LMR-400"))
    assert lmr["z_ohm"] == 50 and lmr["loss_150mhz"] > 0
    r25 = D.entry("tower", D.find("tower", "Rohn 25G"))
    assert "rohn" in json.dumps(r25).lower()
    for n in ("Hy-Gain HAM-IV", "Yaesu G-450A", "Yaesu G-800DXA", "Yaesu G-1000DXA", "Yaesu G-2800DXA"):
        assert D.find("rotator", n) is not None, n
    for n in ("WSJT-X", "JS8Call", "fldigi", "Winlink Express", "VARA HF/FM modem", "Pat (Winlink client)", "N1MM Logger+",
              "Log4OM", "SDR++", "GQRX", "CHIRP", "Direwolf"):
        assert D.find("software", n) is not None, n


def test_binary_form_matches_json():
    b = E.to_binary(D)
    assert b == (EQ / "equipment-dict-v1.sbeq").read_bytes()
    back = E.from_binary(b)
    assert back["version"] == D.version and back["id"] == D.dict_id
    assert sum(len(v) for v in back["categories"].values()) == D.size()
    i = D.find("rig", "Icom IC-7300")
    ent = back["categories"]["rig"][i]
    assert ent["name"] == "Icom IC-7300" and ent["max_power_w"] == D.entry("rig", i)["max_power_w"]


# ------------------------------------------------------------------ codec
def test_code_split_roundtrip():
    for cat in E.CAT:
        for idx in (0, 1, 127, 128, 5000):
            assert E.split_code(E.code(cat, idx)) == (E.CAT[cat], idx)


def test_one_byte_for_low_index_and_two_for_high():
    lo = E.encode(E.Equip([E.ref("rig", 5)]))
    hi = E.encode(E.Equip([E.ref("rig", 500)]))
    assert len(hi) == len(lo) + 1
    assert len(lo) == 5            # version, flags, count, item header, index


def test_roundtrip_all_forms():
    eq = E.Equip([E.ref("rig", 3, {"power_w": 100, "role": 2, "gain_dbi_x10": -35}),
                  E.text("antenna", "Random wire, 41 m", {"height_dm": 60, "custom": {"balun": "9:1", "k": "v"}}),
                  E.user_ref("computer", 0, {"os": "Linux", "ram_mb": 2048}),
                  E.Item(**{**E.ref("software", 2, {"modes": [0, 1, 2]}), "note": "n"})],
                 title="T", box=(1, 2, 300, 400),
                 user_table=[E.Item(cat=E.CAT["computer"], form=E.FORM_TEXT, text="My mini PC", attrs={"cpu": "N100"})])
    raw = E.encode(eq)
    back = E.decode(raw)
    assert E.encode(back) == raw
    assert back.title == "T" and back.box == (1, 2, 300, 400)
    assert back.items[1]["attrs"]["custom"] == {"balun": "9:1", "k": "v"}
    assert back.items[0]["attrs"]["gain_dbi_x10"] == -35
    assert back.user_table[0]["text"] == "My mini PC"


@pytest.mark.parametrize("v", VECTORS, ids=lambda v: v["name"])
def test_golden_vectors(v):
    raw = bytes.fromhex(v["payload_hex"])
    eq = E.decode(raw)
    assert len(raw) == v["bytes"]
    assert E.lines(eq, D) == v["lines"]
    assert eq.dict_version == v["dict_version"] and eq.dict_id == v["dict_id"]
    if v["name"] != "future_attributes":
        assert E.encode(eq) == raw


def test_future_attribute_is_skipped_by_class():
    v = next(v for v in VECTORS if v["name"] == "future_attributes")
    eq = E.decode(bytes.fromhex(v["payload_hex"]))
    assert eq.items[0]["attrs"] == {"power_w": 100}
    assert sorted(a for a, _ in eq.unknown_attrs) == [40, 41]


def test_reserved_bits_reject():
    with pytest.raises(ValueError):
        E.decode(bytes([1, 0x10, 0]))          # reserved flag
    with pytest.raises(ValueError):
        E.decode(bytes([1, 0, 1, 0xC1, 0]))    # reserved item form 3


def test_truncated_payload_is_not_a_crash():
    raw = E.encode(E.Equip([E.ref("rig", 3, {"power_w": 100})]))
    c = E.chunk(E.Equip([E.ref("rig", 3)]))
    c.data = raw[:-1]
    assert E.from_chunk(c) is None


# ------------------------------------------------------------------ mismatch policy
def test_unknown_model_and_upgrade_hint():
    eq = E.Equip([E.ref("rig", 60000)], dict_version=3)
    ln = E.lines(eq, D)[0]
    assert ln.startswith("unknown model #60000 (dict v3)") and "upgrade" in ln


def test_other_dictionary_id_shows_unknown_but_text_survives():
    eq = E.Equip([E.ref("rig", 0), E.text("rig", "Local note")], dict_id=9)
    a, b = E.lines(eq, D)
    assert "unknown model #0" in a and b == "Local note"


def _doc_with(eq):
    b = Builder(200, 100, bg="white")
    b.rect(1, 1, 5, 5, fill="black", stroke=None)
    doc = b.build()
    doc.append(E.chunk(eq))
    return doc


def test_render_warns_on_newer_dictionary_and_still_draws():
    doc = decode(encode(_doc_with(E.Equip([E.ref("rig", 60000)], dict_version=9, box=(10, 20, 150, 60))), file=True))
    info = {}
    render_png(doc, info=info)
    assert any("Upgrade recommended" in w for w in info["warnings"])


def test_render_warns_on_unknown_dictionary_id():
    doc = decode(encode(_doc_with(E.Equip([E.ref("rig", 0)], dict_id=3)), file=True))
    info = {}
    render_png(doc, info=info)
    assert any("not installed" in w for w in info["warnings"])


def test_damaged_chunk_is_ignorable():
    doc = _doc_with(E.Equip([E.ref("rig", 0)]))
    next(c for c in doc if c.type == "x").data = b"\xff\xff"
    info = {}
    render_png(decode(encode(doc, file=True)), info=info)
    assert any("damaged" in w for w in info["warnings"])


# ------------------------------------------------------------------ integration with the container
def test_chunk_is_ancillary_and_caps_are_advisory():
    doc = _doc_with(E.Equip([E.ref("rig", 0)]))
    raw = encode(doc, file=True)
    d2 = decode(raw)
    assert [c.type for c in d2] == [c.type for c in doc]
    assert E.find_equipment(d2)[0].items[0]["index"] == 0
    assert compute_caps(doc) & E.CAP_EQUIP == 0
    doc.advisory_caps = True
    assert compute_caps(doc) & E.CAP_EQUIP
    assert list(decode(encode(doc, file=True)).warnings) == []


def test_receiver_without_the_extension_draws_the_same_picture():
    plain = Builder(200, 100, bg="white")
    plain.rect(1, 1, 5, 5, fill="black", stroke=None)
    with_eq = _doc_with(E.Equip([E.ref("rig", 0)]))                     # no box: nothing drawn over the picture
    a = render_png(plain.build()).get_data()
    b = render_png(with_eq).get_data()
    assert bytes(a) == bytes(b)


def test_box_draws_the_list():
    doc = _doc_with(E.Equip([E.ref("rig", 0, {"power_w": 100})], box=(20, 20, 150, 50)))
    info = {}
    render_png(doc, info=info)
    plain = bytes(render_png(_doc_with(E.Equip([E.ref("rig", 0)]))).get_data())
    assert bytes(render_png(doc).get_data()) != plain


def test_dims_param_26_names_the_model():
    i = D.find("tower", "Rohn 25G")
    assert DM.param_text(26, E.code("tower", i)) == ("Model", "Rohn 25G")
    assert "unknown" in DM.param_text(26, E.code("rig", 60000))[1]


# ------------------------------------------------------------------ helpers
def test_search_variants():
    assert D.best("ic 7300")[2] == D.find("rig", "Icom IC-7300")
    assert D.best("IC7300")[2] == D.find("rig", "Icom IC-7300")
    assert D.best("ft-991a")[3] == "Yaesu FT-991A"
    assert D.best("Icom 7300")[3] == "Icom IC-7300"
    hits = D.search("hamiv", "rotator")
    assert hits and hits[0][3] == "Hy-Gain HAM-IV"
    assert D.search("qqqqzzzz") == []


def test_search_is_deterministic():
    assert D.search("ft-8", None, 20) == D.search("ft-8", None, 20)


def test_suggest_parses_attributes():
    it = E.suggest("IC-7300 100 W")
    assert it["form"] == E.FORM_DICT and it["attrs"]["power_w"] == 100
    assert E.lines(E.Equip([it]), D) == ["Icom IC-7300, 100 W"]
    y = E.suggest("3 el Yagi 12 m up")
    assert y["attrs"]["elements"] == 3 and y["attrs"]["height_dm"] == 120
    t = E.suggest("my grandfather's homebrew rig")
    assert t["form"] == E.FORM_TEXT and t["text"] == "my grandfather's homebrew rig"


def test_feedline_loss_interpolation_hits_datasheet_points():
    e = D.entry("feedline", D.find("feedline", "LMR-400"))
    per100ft = e["loss_150mhz"]
    assert E.feedline_loss_db(e, 150, 100 * 0.3048) == pytest.approx(per100ft, rel=1e-6)
    assert E.feedline_loss_db(e, 1296, 10) is None            # outside the datasheet range: no guess
    assert E.feedline_loss_db(e, 100, 30) > E.feedline_loss_db(e, 50, 30)


def test_bands_mask_roundtrip():
    m = E.bands_to_mask(["20 m", "40 m", "2 m"])
    assert sorted(E.mask_to_bands(m)) == sorted(["20 m", "40 m", "2 m"])


def test_custom_entry_path_needs_no_dictionary():
    eq = E.Equip([E.text("rig", "Homebrew DC receiver", {"bands": E.bands_to_mask(["40 m"]), "custom": {"IF": "none"}})])
    back = E.decode(E.encode(eq))
    assert E.lines(back, D) == ["Homebrew DC receiver, 40m, IF none"]


def test_advisory_bit_follows_spec_3_1_1():
    from scribe.format import ADVISORY_CAPS, set_caps
    assert E.CAP_EQUIP & ADVISORY_CAPS and E.CAP_EQUIP & (1 << 15)      # bit index 15: ignorable by position
    doc = _doc_with(E.Equip([E.ref("rig", 0)]))
    doc.advisory_caps = True
    raw = encode(doc, file=True)
    assert decode(raw, policy="reject").caps & E.CAP_EQUIP               # a receiver that knows the bit
    older = set_caps(raw)                                                # compat form: advisory bits removed
    assert decode(older).caps & E.CAP_EQUIP == 0
    assert [c.type for c in decode(older)] == [c.type for c in doc]


def test_committed_dictionary_files_are_current():
    """What CI would run as `tools/build_equipment.py --check`: JSON, .sbeq, SOURCES.md and vectors match the CSVs."""
    import subprocess
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "build_equipment.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
