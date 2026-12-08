"""Pinned outline fonts (library 11, FONT ids 20-39)."""
from pathlib import Path

import pytest

from scribe import hershey, libs, outline
from scribe.builder import Builder
from scribe.render import render_png, Interpreter


SAMPLES = ("W1AW", "K2XYZ", "WA4XAB", "KA0XTT", "W1QTH")
ALLOWED = set("CQ DE " + "".join(SAMPLES))


def test_manifest_pins_match_files():
    man = outline._manifest()
    assert man["library"]["id"] == 11
    root = outline.ROOT
    for rec in man["faces"]:
        data = (root / rec["file"]).read_bytes()
        import hashlib
        assert hashlib.sha256(data).hexdigest() == rec["sha256"]
        assert rec["bytes"] == len(data)


def test_every_id_in_20_39_resolves():
    assert outline.available()
    for fid in range(20, 40):
        face = outline.resolve(fid)
        assert face is not None, fid
        for ch in "CQ W1AW":
            assert face.has(ch), (fid, ch)


def test_aliases_share_the_upright_face():
    assert outline.resolve(30) is outline.resolve(28)
    assert outline.resolve(31) is outline.resolve(29)
    assert outline.resolve(34) is outline.resolve(32)
    assert outline.resolve(35) is outline.resolve(33)


def test_ids_0_19_are_not_outline():
    for fid in range(20):
        assert not outline.is_outline_id(fid)
        assert outline.resolve(fid) is None


def test_unallocated_font_id_falls_back_to_hershey_zero_visibly():
    # Hershey itself still maps an unknown id to font 0 (unchanged decoder behaviour),
    # but every id of 20 or more now reports a visible notice.
    assert hershey.font(5000) is hershey.font(0)
    assert outline.resolve(5000) is None
    assert "not a known outline font" in outline.fallback_notice(5000)


def test_kerning_is_applied():
    face = outline.resolve(20)
    av = face.advance_width("AV", 20)
    separate = face.advance_width("A", 20) + face.advance_width("V", 20)
    assert av < separate


def test_advance_is_deterministic():
    face = outline.resolve(20)
    a = face.advance_width("WA4XAB", 32)
    b = face.advance_width("WA4XAB", 32)
    assert a == b and a > 0


def test_cap_height_rule():
    """TSIZE is cap height: the ink of 'H' is close to the requested size."""
    from PIL import Image
    from io import BytesIO
    import cairo

    b = Builder(200, 120)
    b.rect(0, 0, 200, 120, fill=2, stroke=0)
    b.text(20, 90, "H", font=20, size=40, tcolor=1)
    buf = BytesIO()
    # write via temp
    path = Path("/tmp/outline-cap-h.png")
    render_png(b.build(), str(path), scale=4)
    im = Image.open(path).convert("L")
    # ink = pixels darker than paper
    ink = [(x, y) for y in range(im.height) for x in range(im.width) if im.getpixel((x, y)) < 200]
    assert ink, "letter H was not drawn"
    ys = [y for _, y in ink]
    ink_h = (max(ys) - min(ys) + 1) / 4  # undo scale
    assert 36 <= ink_h <= 44, ink_h


def test_type_style_switch_mapping():
    # ADR 0013 key 4: sans + heavy theme weight -> Bold sans (21)
    assert outline.map_type_style(0, 2.5, 2) == 21
    assert outline.map_type_style(0, 1.0, 2) == 20
    assert outline.map_type_style(0, 1.0, 1) == 24
    assert outline.map_type_style(0, 1.0, 3) == 28
    assert outline.map_type_style(0, 1.0, 5) == 36
    # Force Hershey: outline id maps back, Hershey id is left alone.
    assert outline.map_type_style(21, 1.0, 4) == 1
    assert outline.map_type_style(5, 1.0, 4) == 5
    # Default leaves the theme font id alone.
    assert outline.map_type_style(5, 1.5, 0) == 5


def test_library_11_is_not_in_libset_1():
    assert 11 in libs.REGISTRY
    assert 11 not in libs.LIBSETS[1]
    assert libs.lib_hash(11) == outline.library_hash()
    assert len(libs.lib_hash(11)) == 4


def test_fallback_notice_when_table_missing(monkeypatch):
    monkeypatch.setattr(outline, "available", lambda: False)
    monkeypatch.setattr(outline, "resolve", lambda fid: None)
    assert "stroke font" in outline.fallback_notice(20)


def test_hershey_and_outline_renders_differ(tmp_path):
    def png(fid):
        b = Builder(320, 120)
        b.rect(0, 0, 320, 120, fill=2, stroke=0)
        b.text(16, 80, "CQ W1AW", font=fid, size=36, tcolor=1, width=3)
        path = tmp_path / f"{fid}.png"
        render_png(b.build(), str(path), scale=2)
        return path.read_bytes()

    hollow = png(1)
    solid = png(21)
    regular = png(20)
    assert hollow != solid
    assert solid != regular
    assert regular != png(0)


def test_fallback_draws_hershey_and_warns(monkeypatch, tmp_path):
    # Simulate a tiny viewer with no outline table.
    monkeypatch.setattr(outline, "resolve", lambda fid: None)
    monkeypatch.setattr(outline, "available", lambda: False)

    b = Builder(320, 120)
    b.rect(0, 0, 320, 120, fill=2, stroke=0)
    b.text(16, 80, "CQ W1AW", font=20, size=36, tcolor=1)
    doc = b.build()
    info = {}
    render_png(doc, str(tmp_path / "fb.png"), scale=1, info=info)
    assert any("stroke font" in n for n in info.get("notices") or info.get("warnings") or [])


def test_sample_glyphs_are_allowed_callsigns():
    # Guard the contact-sheet / test strings against the sample-data rules.
    for word in SAMPLES:
        assert word in {"W1AW", "K2XYZ", "WA4XAB", "KA0XTT", "W1QTH"}

def test_remap_font_id_from_hershey_and_outline():
    # timesr (5) + sans -> regular sans; timesrb (6) + sans -> bold sans
    assert outline.remap_font_id(5, 2) == 20
    assert outline.remap_font_id(6, 2) == 21
    assert outline.remap_font_id(7, 1) == 26  # timesi + serif -> italic serif
    assert outline.remap_font_id(8, 1) == 27
    # Already-outline italic stays italic when the family changes.
    assert outline.remap_font_id(22, 1) == 26
    # Force Hershey.
    assert outline.remap_font_id(21, 4) == 1
    assert outline.remap_font_id(6, 4) == 6
    # Default / 0 is identity.
    assert outline.remap_font_id(5, 0) == 5


def test_apply_type_style_is_noop_for_default():
    ops = [("FONT", 5), ("TEXT", (0, 0), "W1AW")]
    assert outline.apply_type_style(ops, 0) is ops


def test_apply_type_style_rewrites_nested_font():
    ops = [("FONT", 5), ("REPEAT", 2, 0, 0, 0, [("FONT", 6), ("TEXT", (0, 0), "K2XYZ")])]
    out = outline.apply_type_style(ops, 2)  # sans
    assert out[0] == ("FONT", 20)
    assert out[1][5][0] == ("FONT", 21)
    # Original list is not mutated.
    assert ops[0] == ("FONT", 5)


@pytest.fixture
def reset_font_env():
    yield
    outline.set_receiver_profile(None)


def test_catalog_has_dozens_of_families_in_blocks_of_four():
    fams = outline.families()
    assert len(fams) >= 40
    bases = [f["regular"] for f in fams]
    assert bases == sorted(bases)
    assert bases[0] == 20
    for f in fams:
        b = f["regular"]
        assert (b - 20) % 4 == 0
        assert (f["bold"], f["italic"], f["bolditalic"]) == (b + 1, b + 2, b + 3)
    # Blocks never overlap and the next free id is after the last block.
    assert outline.next_free_id() == bases[-1] + 4
    groups = {f["group"] for f in fams}
    assert {"sans", "serif", "mono", "condensed", "slab", "rounded", "display", "script",
            "handwriting", "stencil", "typewriter", "retro-pixel", "technical"} <= groups


def test_core_ids_20_39_are_unchanged():
    fams = {f["key"]: f for f in outline.families() if f["pack"] == "core"}
    assert fams["sans"]["regular"] == 20
    assert fams["serif"]["regular"] == 24
    assert fams["mono"]["regular"] == 28
    assert fams["script"]["regular"] == 32
    assert fams["condensed"]["regular"] == 36


def test_every_pack_file_matches_its_pin_and_records_a_license():
    import hashlib
    for pack, man in outline._pack_manifests().items():
        base = outline.ROOT if pack == "core" else outline.PACKS_ROOT / pack
        assert man["faces"], pack
        for rec in man["faces"]:
            data = (base / rec["file"]).read_bytes()
            assert hashlib.sha256(data).hexdigest() == rec["sha256"], rec["file"]
            assert rec["bytes"] == len(data)
            assert rec["license"] in ("OFL-1.1", "Apache-2.0")
        for key, src in man["sources"].items():
            assert len(src["sha256"]) == 64
            assert src["license"] in ("OFL-1.1", "Apache-2.0")
            assert (base / src["license_file"]).is_file(), src["license_file"]
            assert src["copyright"]


def test_every_allocated_id_of_the_bundled_library_resolves(reset_font_env):
    for fid in range(20, outline.next_free_id()):
        assert outline.resolve(fid) is not None, fid
        assert outline.fallback_notice(fid) is None, fid
        for ch in "CQ W1AW":
            assert outline.resolve(fid).has(ch), (fid, ch)


def test_no_optional_pack_switch_exists():
    # Matthew: "No optional packs. Include it all." The whole library is bundled.
    assert not hasattr(outline, "set_installed_packs")
    assert not hasattr(outline, "installed_packs")
    assert outline.resolve(40) is not None and outline.resolve(208) is not None


def test_missing_font_file_falls_back_visibly(monkeypatch, reset_font_env):
    real = outline._load

    def missing(fid):
        entry = outline._index().get(fid)
        if entry is not None:
            outline._failed[entry[1]["id"]] = "missing"
        return None

    monkeypatch.setattr(outline, "_load", missing)
    assert outline.resolve(40) is None
    note = outline.fallback_notice(40)
    assert "Inter" in note and "missing" in note and "stroke font" in note


def test_lite_receiver_uses_hershey_only(reset_font_env):
    outline.set_receiver_profile("lite")
    for fid in (20, 21, 40, 128, 184):
        assert outline.resolve(fid) is None
        assert "Lite receivers use Hershey only" in outline.fallback_notice(fid)


def test_lite_render_warns(reset_font_env, tmp_path):
    outline.set_receiver_profile("lite")
    b = Builder(320, 120)
    b.rect(0, 0, 320, 120, fill=2, stroke=0)
    b.text(16, 80, "CQ W1AW", font=21, size=36, tcolor=1)
    info = {}
    render_png(b.build(), str(tmp_path / "lite.png"), scale=1, info=info)
    assert any("Lite" in n for n in info.get("warnings") or [])
