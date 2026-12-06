"""Starter pack: templates, blocks, themes, template-by-reference (SPEC section 31)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from PIL import ImageChops  # noqa: E402

from scribe import blocks as BL  # noqa: E402
from scribe import slots as SL  # noqa: E402
from scribe import templates as T  # noqa: E402
from scribe import themes as TH  # noqa: E402
from scribe import tplref as TR  # noqa: E402
from scribe.builder import Builder  # noqa: E402
from scribe.format import R, compute_caps, decode, encode  # noqa: E402
from scribe.render import render_png, surface_to_pil  # noqa: E402

SPEC = ROOT / "spec" / "starter"
OUT = ROOT / "samples" / "starter"


@pytest.fixture(scope="module")
def pack():
    yield TR.get_pack()
    TR.uninstall(1)


def pixels(doc, scale=1.0):
    raw = encode(doc, file=True)
    return surface_to_pil(render_png(decode(raw), scale=scale)).convert("RGB")


# ------------------------------------------------------------------ slots
@pytest.mark.parametrize("name,val", [
    ("call", "N0SIM"), ("call", "VE3/N0SIM/P"), ("grid", "FN42ab"), ("grid", "FN31"), ("grid", "AA00aa"), ("grid", "RR99xx"),
    ("date", "2026-12-02"), ("date", "2020-01-01"), ("utc", "0000"), ("utc", "2359"), ("band", "20 m"), ("band", "70 cm"),
    ("band", "other"), ("mode", "FT8"), ("mode", "SSB"), ("mode", "Weird-Mode"), ("rst_s", "599"), ("rst_s", "59"),
    ("rst_s", "-06"), ("rst_s", "+05"), ("freq", "14.074"), ("freq", "7.0745"), ("freq", "144.39"), ("snr", -12),
    ("power_w", 1500), ("qsl_req", "TNX QSL"), ("year", 2026)])
def test_slot_roundtrip(name, val):
    raw = SL.encode_slots({name: val})
    got, unknown = SL.decode_slots(R(raw))
    assert unknown == []
    assert got[name] == SL.norm(name, val)


def test_slot_qsos_roundtrip_and_lossless_text():
    q = [dict(call="W1AW", utc="1432", band="20 m", mode="FT8", rst_s="-06", rst_r="-11"),
         dict(call="K2QRP/QRP", utc="0059", band="40 m", mode="CW", rst_s="599", rst_r="559")]
    got, _ = SL.decode_slots(R(SL.encode_slots({"qsos": q})))
    assert got["qsos"] == [SL.norm_qso(x) for x in q]
    # strings are never altered: case, spacing, punctuation survive
    s = "Hello, World!  73 & best"
    assert SL.decode_slots(R(SL.encode_slots({"message": s})))[0]["message"] == s


def test_slot_registry_ids_unique_and_below_128():
    ids = list(SL.SLOTS)
    assert len(ids) == len(set(ids)) and max(ids) < 128 and ids == sorted(ids)
    assert len({v[0] for v in SL.SLOTS.values()}) == len(ids)


def test_unknown_slot_id_stops_list_without_error():
    raw = bytes([2, 1, 0x0a]) + b"N0SIM" + bytes([99, 1, 2])          # slot 1 (call) then an id this registry lacks
    got, unknown = SL.decode_alpha_slots(R(raw))
    assert got == {"call": "N0SIM"} and unknown == [99]


def test_bad_slot_values_raise():
    for name, val in (("grid", "EM8"), ("utc", "2460"), ("rst_s", "5"), ("date", "2019-01-01")):
        with pytest.raises(Exception):
            SL.encode_slots({name: val})
    with pytest.raises(KeyError):
        SL.encode_slots({"nope": 1})


def test_field_language():
    flat = SL.flat({"call": "N0SIM", "qth": "Redford, TN"})
    f = SL.expand_field
    assert f("{call}", flat) == "N0SIM"
    assert f("{call} {name}", flat) == ""                       # an absent slot empties the field
    assert f("{name|OM}", flat) == "OM"                         # ... unless it has a default
    assert f("{call}{? - {qth}?}{? - {grid}?}", flat) == "N0SIM - Redford, TN"
    assert f("73", flat) == "73"


# ------------------------------------------------------------------ themes
def test_themes_complete_and_orthogonal():
    assert len(TH.THEMES) >= 12
    for tid, t in TH.THEMES.items():
        assert t["id"] == tid
        assert list(t["colors"]) == TH.ROLES
        assert all(len(c) == 7 and c[0] == "#" for c in t["colors"].values())
        assert set(t["fonts"]) == set(TH.STYLES) and set(t["weights"]) == set(TH.STYLES)
        assert t["bg"] and t["frame"] and t["ornament"] and t["accent"]
    keys = {t["key"] for t in TH.THEMES.values()}
    for needed in ("parchment", "modern", "dark", "contrast", "retro", "tactical", "nautical", "christmas", "mono", "print"):
        assert needed in keys
    assert len({(t["bg"], t["frame"], t["ornament"], t["accent"]) for t in TH.THEMES.values()}) >= 10


def test_theme_contrast_floor():
    for t in TH.THEMES.values():
        c = t["colors"]
        assert TH.contrast(c["ink"], c["paper"]) >= 7, t["key"]
        assert TH.contrast(c["headink"], c["head"]) >= 4.5, t["key"]
        assert TH.contrast(c["accent"], c["panel"]) >= 4.5, t["key"]
        assert TH.contrast(c["muted"], c["paper"]) >= 4.5, t["key"]
    c = TH.get("contrast")["colors"]                    # the accessible theme: AAA everywhere text sits
    for fg, bg in (("ink", "paper"), ("muted", "paper"), ("accent", "paper"), ("headink", "head"), ("ink", "panel")):
        assert TH.contrast(c[fg], c[bg]) >= 7


def test_theme_lookup_and_overrides():
    assert TH.get("nautical")["id"] == TH.get(7)["id"] == 7
    t = TH.get(1, {"accent": "#112233"})
    assert t["colors"]["accent"] == "#112233" and t["overrides"] == {"accent": "#112233"}
    assert TH.THEMES[1]["colors"]["accent"] != "#112233"            # the table itself is untouched
    with pytest.raises(KeyError):
        TH.get(1, {"nope": "#000000"})
    with pytest.raises(KeyError):
        TH.get("nope")


# ------------------------------------------------------------------ blocks
def test_block_palette_has_required_blocks():
    names = {b["name"] for b in BL.list()}
    for need in ("header", "banner", "frame", "panel", "qso_table", "signal_report", "map_pin", "equip_block", "station_info",
                 "badge", "qr", "logo_placeholder", "separator", "icon", "chart_stub", "greeting"):
        assert need in names, need
    json.dumps(BL.list())


@pytest.mark.parametrize("theme", [1, 3, 11])
@pytest.mark.parametrize("name", [b["name"] for b in BL.list()])
def test_every_block_with_every_kind_of_theme(name, theme):
    w, h = next(b["size"] for b in BL.list() if b["name"] == name)
    b = Builder(w + 20, h + 20, bg="#ffffff")
    ex = T.example("classic-l")
    params = {"icon": {"name": "tower"}, "kv": {"label": "L", "fmt": "{call}"}, "text_line": {"fmt": "{call}"},
              "banner": {"text": "TEST"}}.get(name, {})
    ctx = BL.place(b, name, 10, 10, w, h, theme=theme, slots=ex, **params)
    doc = b.build()
    for c in ctx.chunks:
        doc.append(c)
    raw = encode(doc, file=True)
    assert decode(raw) is not None
    assert pixels(doc).getbbox()


def test_block_place_accepts_slots_as_keywords_and_rejects_typos():
    b = Builder(300, 60, bg="#ffffff")
    BL.place(b, "header", 4, 4, 292, 52, theme="modern", call="N0SIM", name="Cameron")
    with pytest.raises(TypeError):
        BL.place(b, "header", 4, 4, 292, 52, nope=1)


def test_icons_all_draw():
    for ic in BL.ICONS:
        b = Builder(60, 60, bg="#ffffff")
        BL.place(b, "icon", 2, 2, 56, 56, theme=1, name=ic)
        assert len(b.build()) >= 2


# ------------------------------------------------------------------ templates
def test_template_catalogue():
    keys = set(T.TEMPLATES)
    assert len(T.TEMPLATES) >= 24
    for fam in ("classic", "minimal", "contest", "pota", "sota", "dx", "sat", "holiday", "swl", "ft8", "eyeball"):
        assert f"{fam}-l" in keys and f"{fam}-p" in keys, fam
    ids = [t["id"] for t in T.TEMPLATES.values()]
    assert len(set(ids)) == len(ids) and ids == sorted(ids)
    for t in T.TEMPLATES.values():
        w, h = t["size"]
        assert (w > h) == (t["orient"] == "landscape")
    lst = T.list()
    json.dumps(lst)
    assert {r["orientation"] for r in lst} == {"landscape", "portrait"}


def test_templates_fit_in_their_layout():
    for t in T.TEMPLATES.values():
        T.compile_template(t["key"], 1)             # raises when a layout needs more room than the card has


@pytest.mark.parametrize("key", list(T.TEMPLATES))
def test_fill_every_template_every_theme_decodes(key):
    ex = T.example(key)
    for thid in TH.THEMES:
        doc = T.fill(key, theme=thid, **ex)
        raw = encode(doc, file=True)
        back = decode(raw)
        assert back is not None
        assert not doc.starter_warnings, (key, thid, doc.starter_warnings)
        assert len(raw) < 2400


def test_fill_is_plain_scribe_for_old_receivers():
    doc = T.fill("classic-l", **T.example("classic-l"))
    assert compute_caps(doc) & TR.CAP_TPLREF == 0
    assert not any(c.type == "x" and c.ext_id == TR.EXT_ID for c in doc)
    # a filled card needs nothing but the core (no template chunk, no extension but the equipment list)
    assert {c.type for c in doc} <= {"H", "D", "x"}


def test_fill_slot_validation():
    with pytest.raises(KeyError):
        T.fill("classic-l", nope=1)
    with pytest.raises(KeyError):
        T.fill("nope")
    d = T.fill("classic-l", call="WAY-TOO-LONG-CALL/P", **{k: v for k, v in T.example("classic-l").items() if k != "call"})
    assert d.starter_warnings and "WAY-TOO" not in "".join(d.starter_warnings) or d.starter_warnings


def test_missing_slots_draw_nothing_rather_than_placeholders():
    doc = T.fill("classic-l", call="N0SIM")
    text = " ".join(op[2] for c in doc if c.type == "D" for op in c.ops if op[0] == "TEXT")
    assert "N0SIM" in text and "{" not in text and "None" not in text


# ------------------------------------------------------------------ by reference
@pytest.mark.parametrize("key", list(T.TEMPLATES))
def test_by_reference_renders_identically_to_filled(pack, key):
    ex = T.example(key)
    for thid in (T.get(key)["default_theme"], 3):
        a = pixels(T.fill(key, theme=thid, **ex))
        b = pixels(T.fill_ref(key, theme=thid, **ex))
        assert ImageChops.difference(a, b).getbbox() is None, (key, thid)


def test_by_reference_is_much_smaller(pack):
    f_tot = r_tot = 0
    for key in T.TEMPLATES:
        ex = T.example(key)
        rf = len(encode(T.fill(key, **ex), file=True))
        rr = len(encode(T.fill_ref(key, **ex), file=True))
        assert rr < rf * 0.6, key
        f_tot += rf
        r_tot += rr
    assert r_tot < f_tot * 0.4


def test_reference_chunk_is_tiny_and_roundtrips():
    ex = {k: SL.norm(k, v) for k, v in T.example("classic-l").items() if k != "equip"}
    ref = TR.TplRef(1, None, {}, ex)
    back = TR.decode(TR.encode(ref))
    assert back.template == 1 and back.theme is None and back.slots == ex
    assert len(TR.encode(TR.TplRef(5, None, {}, {"call": "N0SIM"}))) <= 12
    r2 = TR.decode(TR.encode(TR.TplRef(1, 7, {"accent": "#e63946", "head": "#001122"}, {"call": "N0SIM"})))
    assert r2.theme == 7 and r2.overrides == {"accent": "#e63946", "head": "#001122"}
    with pytest.raises(ValueError):
        TR.decode(bytes([0x80, 1, 0]))                           # reserved flag bits


def test_theme_by_reference_costs_one_byte(pack):
    base = len(TR.encode(TR.TplRef(1, None, {}, {"call": "N0SIM"})))
    assert len(TR.encode(TR.TplRef(1, 7, {}, {"call": "N0SIM"}))) == base + 1
    assert len(TR.encode(TR.TplRef(1, 7, {"accent": "#e63946"}, {"call": "N0SIM"}))) == base + 1 + 1 + 4


def test_accent_override_matches_filled(pack):
    ex = T.example("pota-l")
    a = pixels(T.fill("pota-l", theme=7, accent="#00a86b", **ex))
    b = pixels(T.fill_ref("pota-l", theme=7, accent="#00a86b", **ex))
    assert ImageChops.difference(a, b).getbbox() is None
    plain = pixels(T.fill("pota-l", theme=7, **ex))
    assert ImageChops.difference(a, plain).getbbox() is not None      # the override really changed something


def test_two_overrides_and_any_theme_any_template(pack):
    for key, th in (("sat-p", 12), ("eyeball-l", 10), ("dx-l-multi", 8)):
        ex = T.example(key)
        ov = {"accent": "#ff00aa", "head": "#003355"}
        a = pixels(T.fill(key, theme=th, overrides=ov, **ex))
        b = pixels(T.fill_ref(key, theme=th, overrides=ov, **ex))
        assert ImageChops.difference(a, b).getbbox() is None


def test_receiver_without_pack_lists_the_contents():
    ex = T.example("classic-l")
    doc = T.fill_ref("classic-l", pack_id=2, **ex)                 # a pack id nobody has
    r = TR.find(doc)[0]
    assert r.pack_id == 2 and r.slots["call"] == ex["call"]
    title, lines, notice = TR.fallback_lines(r)
    assert any(ex["call"] in ln for ln in lines) and "pack" in notice
    im = pixels(doc)
    assert im.size == (640, 408) and im.getbbox()


def test_receiver_that_ignores_ext_67_still_decodes():
    doc = T.fill_ref("classic-l", **T.example("classic-l"))
    raw = encode(doc, file=True)
    back = decode(raw, supported=0xFFFF)                           # an old receiver: caps up to 32768 only
    assert back is not None


def test_advisory_bit_is_off_by_default_and_ignorable():
    from scribe.format import ADVISORY_CAPS, OPTIONAL_CAP_MASK
    doc = T.fill_ref("classic-l", **T.example("classic-l"))
    assert compute_caps(doc) & TR.CAP_TPLREF == 0
    assert compute_caps(doc, advisory=True) & TR.CAP_TPLREF
    assert TR.CAP_TPLREF & ADVISORY_CAPS and TR.CAP_TPLREF & OPTIONAL_CAP_MASK == TR.CAP_TPLREF
    assert TR.EXT_ID == 67


def test_ids_do_not_collide_with_other_extensions():
    from scribe import equip as E
    assert TR.EXT_ID not in (64, E.EXT_ID, 66) and TR.CAP_TPLREF not in (8192, 16384, 32768, 65536)
    reg = (ROOT / "spec" / "registry.md").read_text()
    assert "| 67 | starter-pack" in reg


def test_stale_pack_template_missing_falls_back(pack):
    r = TR.TplRef(250, None, {}, {"call": "N0SIM"})
    assert pack.templates.get(250) is None
    from scribe.format import Chunk, Doc
    d = Doc()
    d.append(Chunk("H", w=300, h=200, bg=0))
    d.append(TR.chunk(r))
    im = pixels(d)
    assert im.size == (300, 200)


# ------------------------------------------------------------------ the committed pack
def test_committed_manifest_and_pack_match_the_code():
    manifest, compiled = T.build_pack()
    mf = json.loads((SPEC / TR.MANIFEST_NAME).read_text())
    assert mf["templates"] == json.loads(json.dumps(manifest["templates"]))
    assert mf["themes"] == json.loads(json.dumps(manifest["themes"]))
    assert mf["slots"] == manifest["slots"] and mf["blocks"] == manifest["blocks"]
    p = TR.load_pack()
    assert p is not None and p.pack_id == 1
    assert set(p.compiled) == set(compiled)
    for k, c in compiled.items():
        assert p.compiled[k].ops == c.ops and p.compiled[k].tid == c.tid and p.compiled[k].bg == c.bg, k


def test_manifest_is_a_palette_the_editor_can_load():
    mf = T.manifest()
    assert len(mf["templates"]) == len(T.TEMPLATES) and len(mf["themes"]) == len(TH.THEMES)
    assert mf["roles"] == TH.ROLES and mf["ext_id"] == 67 and mf["capability_bit"] == 131072
    for t in mf["templates"]:
        assert set(t["slots"]) <= {v["name"] for v in mf["slots"].values()} | {"equip"}
        assert t["size"][0] != t["size"][1] and t["fields"] is not None and "layout" in t
        assert (OUT / "templates" / t["key"] / f"{t['key']}.png").is_file()
    assert {b["name"] for b in mf["blocks"]} >= {"header", "qso_table", "map_pin"}
    import hashlib
    sb = (SPEC / TR.SBTP_NAME).read_bytes()
    assert hashlib.sha256(sb).hexdigest() == mf["sbtp"]["sha256"] and len(sb) == mf["sbtp"]["bytes"]


def test_alpha_pack_ignores_cache_and_refuses_import(tmp_path, monkeypatch):
    import shutil
    from scribe import dicts, dictupdate

    monkeypatch.setenv("SCRIBE_DICT_CACHE", str(tmp_path))
    cached = tmp_path / "starter/v2"
    cached.mkdir(parents=True)
    for name in (TR.MANIFEST_NAME, TR.SBTP_NAME):
        shutil.copyfile(SPEC / name, cached / name.replace("-v1", "-v2"))
    assert dicts.installed_versions(7) == []
    assert dicts.path(7) == SPEC / TR.MANIFEST_NAME
    assert TR.load_pack().has(1, 1)
    with pytest.raises(ValueError, match="installed bundle"):
        TR.load_pack(cached)
    with pytest.raises(ValueError, match="installed bundle"):
        TR.load_sbtp(cached / "starter-pack-v2.sbtp")
    with pytest.raises(ValueError, match="installed bundle"):
        TR.install(TR.Pack({"pack_id": 1, "templates": [], "themes": []}, {}))
    assert TR.get_pack().has(1, 1)

    def fetch(url, headers):
        assert url == dictupdate.BASE + dictupdate.MANIFEST
        return dictupdate.Response(200, (ROOT / dictupdate.MANIFEST).read_bytes())

    fresh_cache = tmp_path / "fresh"
    report = dictupdate.update(cache=fresh_cache, fetch=fetch, names=["starter"])
    assert not (report.fetched or report.failed or (fresh_cache / "starter").exists())


@pytest.mark.parametrize("relative", ["spec/starter/" + TR.SBTP_NAME, "spec/starter/" + TR.MANIFEST_NAME,
                                      "spec/library/slot-registry-v1.json"])
def test_bundled_inventory_checks_each_installed_file(tmp_path, monkeypatch, relative):
    import shutil
    for name in ("spec/library/manifest-v1.json", "spec/library/slot-registry-v1.json",
                 "spec/starter/" + TR.MANIFEST_NAME, "spec/starter/" + TR.SBTP_NAME):
        dest = tmp_path / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, dest)
    monkeypatch.setattr(TR, "ROOT", tmp_path)
    path = tmp_path / relative
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="inventory mismatch"):
        TR.load_pack()


def test_vectors_match():
    v = json.loads((SPEC / "vectors.json").read_text())
    for e in v["slots"]:
        val = e["value"]
        assert SL.encode_slots({e["slot"]: val}).hex() == e["encoded_hex"]
    flat_cache = {}
    for e in v["fields"]:
        assert SL.expand_field(e["format"], SL.flat(e["slots"])) == e["expands_to"]
    for e in v["tplref"]:
        ref = TR.TplRef(e["template"], e["theme"], e["overrides"], e["slots"])
        assert TR.encode(ref).hex() == e["payload_hex"]
        back = TR.decode(bytes.fromhex(e["payload_hex"]))
        assert back.template == e["template"] and back.slots == e["slots"]


def test_previews_and_sheets_exist():
    for k in T.TEMPLATES:
        d = OUT / "templates" / k
        assert (d / f"{k}.png").is_file() and (d / f"{k}.sbrd").is_file() and (d / f"{k}.ref.sbrd").is_file()
        assert decode((d / f"{k}.sbrd").read_bytes()) is not None
    for b in BL.list():
        assert (OUT / "blocks" / f"{b['name']}.png").is_file() and (OUT / "blocks" / f"{b['name']}.sbrd").is_file()
    for t in TH.THEMES.values():
        assert (OUT / "themes" / f"{t['key']}.png").is_file()
    for n in ("contact_sheet.png", "matrix_landscape.png", "matrix_portrait.png", "blocks_sheet.png", "themes_sheet.png"):
        assert (OUT / n).stat().st_size > 20000


def test_committed_costs_are_consistent():
    c = json.loads((SPEC / "costs.json").read_text())
    assert c["combinations"] == len(T.TEMPLATES) * len(TH.THEMES)
    assert len(c["templates"]) == len(T.TEMPLATES)
    for r in c["templates"]:
        f = len(decode and (OUT / "templates" / r["key"] / f"{r['key']}.sbrd").read_bytes())
        assert f == r["filled"]
        assert r["ref"] == len((OUT / "templates" / r["key"] / f"{r['key']}.ref.sbrd").read_bytes())
        assert r["ref"] < r["filled"]


def test_suggest_greeting_uses_the_lexicon_holiday_table():
    assert BL.suggest_greeting("2026-12-24", call="N0SIM") == "Merry Christmas de N0SIM"
    assert BL.suggest_greeting("2026-01-01").startswith("Happy New Year 2026")
    assert BL.suggest_greeting("2026-04-05") == "Happy Easter"
    assert BL.suggest_greeting("2026-12-02") is None
    ex = T.example("holiday-l")
    ex["greeting"] = BL.suggest_greeting("2026-12-24", call="N0SIM")
    assert not T.fill("holiday-l", theme="christmas", **ex).starter_warnings


def test_manifest_documents_every_key_and_boxes_resolve_the_layout():
    mf = T.manifest()
    doc = (SPEC / "README.md").read_text()
    for k in mf:
        assert f"`{k}`" in doc or f"`{k}[]`" in doc, k
    for tk in ("layout", "boxes", "regions", "fields", "default_theme", "orientation"):
        assert f"`{tk}" in doc, tk
    for t in mf["templates"]:
        w, h = t["size"]
        assert t["boxes"], t["key"]
        for b in t["boxes"]:
            x, y, bw, bh = b["rect"]
            assert b["block"] in {x_["name"] for x_ in mf["blocks"]}
            assert x >= 0 and y >= 0 and x + bw <= w + 0.5 and y + bh <= h + 0.5 and bw > 0 and bh > 0, (t["key"], b)


def test_pack_is_dictionary_7_in_the_dictionary_manifest():
    import hashlib
    m = json.loads((ROOT / "spec" / "dictionaries" / "manifest.json").read_text())
    d = next(x for x in m["dictionaries"] if x["name"] == "starter")
    assert d["dict_ids"] == [7] and d["ext"] == [67]
    v = d["versions"][-1]
    assert v["path"] == "spec/starter/starter-pack-v1.json"
    comp = v["companions"][0]
    b = (ROOT / comp["path"]).read_bytes()
    assert comp["path"].endswith(".sbtp") and hashlib.sha256(b).hexdigest() == comp["sha256"] == T.manifest()["sbtp"]["sha256"]
