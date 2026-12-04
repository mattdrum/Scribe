"""ADR 0013 library composition, fallback and lossless forwarding."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import format as F, tplref
from scribe.render import render_png

VECTORS = json.loads((ROOT / "spec/library/fallback-vectors.json").read_text())


def test_composed_artwork_matches_every_published_t_chunk():
    pack = tplref.load_pack(tplref.PACK_DIR)
    legacy = tplref.load_sbtp(tplref.PACK_DIR / tplref.SBTP_NAME)
    assert len(pack.compiled.library["styles"]) == 29
    assert len(pack.compiled.library["themes"]) == 14
    assert set(legacy) <= set(pack.compiled)
    for key, original in legacy.items():
        assert F.encode(F.Doc([pack.compiled[key]])) == F.encode(F.Doc([original])), key


@pytest.mark.parametrize("case", VECTORS, ids=lambda c: c["name"])
def test_fallback_vector(case):
    raw = bytes.fromhex(case["payload_hex"])
    ref = tplref.decode(raw)
    pack = tplref.load_pack(tplref.PACK_DIR)
    schema, alias, theme, warning = pack.resolve(ref)
    artwork = pack.templates.get(alias, {})
    assert (schema, artwork.get("key"), theme, warning) == (
        case["schema"], case["artwork"], case["theme"], case["warning"])
    ext = F.Chunk("x", ext_id=67, data=raw)
    original = F.encode(F.Doc([F.Chunk("H", w=640, h=408, bg=1, ops=[]), ext]))
    stored = F.decode(original)
    info = {}
    render_png(stored, info=info)
    assert [[r["id"], r["value"]] for r in info["extra_fields"]] == case["extras"]
    if warning:
        assert info["warnings"].count(warning) == 1
    assert F.encode(stored) == original
    assert ref.forward_payload() == raw
    assert tplref.encode(ref) == raw


def test_header_bounds_and_alpha_flags():
    for raw in (b"\x10\x05\x00", bytes.fromhex("8805013204ff"), bytes.fromhex("28050163")):
        with pytest.raises(ValueError):
            tplref.decode(raw)


def test_vector_source():
    subprocess.run([sys.executable, str(ROOT / "tools/build_library_vectors.py"), "--check"], check=True)


def test_canonical_styles_fit_existing_alias_budgets():
    pack = tplref.load_pack()
    for row in tplref.schema_defaults().values():
        for style, artwork in row.get("styles", {}).items():
            alias = next(i for i, t in pack.templates.items() if t["key"] == artwork)
            for values in ({"pass_utc": "0000"}, {"message": "Riverbend radio club"}):
                explicit = tplref.TplRef(row["id"], style=int(style), slots=values)
                if artwork in row.get("aliases", ()):
                    assert tplref.encode(explicit) == tplref.encode(tplref.TplRef(alias, slots=values))
                else:
                    restored = tplref.decode(tplref.encode(explicit))
                    assert (restored.template, restored.style) == (row["id"], int(style))
                    assert pack.resolve(restored)[1] == alias

def test_reply_preserves_opaque_fields_and_original_for_forwarding():
    case = next(c for c in VECTORS if c["name"] == "extra_fields_received_order")
    raw = bytes.fromhex(case["payload_hex"])
    ref = tplref.decode(raw)
    ref.slots["call"] = "K4XYZ"
    reply = tplref.decode(tplref.encode(ref))
    assert reply.slots["call"] == "K4XYZ"
    assert reply.received_fields[:3] == ref.received_fields[:3]
    assert reply.received_fields[4:] == ref.received_fields[4:]
    assert ref.forward_payload() == raw


def test_alias_resolution_vectors():
    cases = json.loads((ROOT / "spec/library/alias-resolution-vectors.json").read_text())
    pack = tplref.load_pack()
    aliases = {i: t["key"] for i, t in pack.templates.items()}
    assert len(cases) == 26
    for case in cases:
        for form in ("alpha_hex", "keyed_hex", "explicit_hex"):
            ref = tplref.decode(bytes.fromhex(case[form]))
            row, name = tplref.selected_artwork(ref.template, ref.style, aliases, ref.switches)
            assert (row["id"], row["style_set"], name) == (case["schema"], case["style_set"], case["name"])
            assert pack.resolve(ref)[1] == case["alias"]
        canonical = tplref.TplRef(case["schema"], style=case["style"], switches=case["switches"])
        assert tplref.encode(canonical).hex() == case["keyed_hex"]


@pytest.mark.parametrize("case", json.loads((ROOT / "spec/library/quill-vectors.json").read_text()), ids=lambda c: c["name"])
def test_quill_vectors(case):
    from scribe import slots
    raw = bytes.fromhex(case["hex"])
    ref = tplref.decode(raw)
    assert (ref.template, ref.style) == (29, case["style"])
    assert ref.slots == case["slots"]
    assert tplref.encode_new(ref) == raw
    assert slots.flat(ref.slots)["utc_s"] == "14:32:15"
    with pytest.raises(ValueError):
        tplref.encode_new(tplref.TplRef(29, style=ref.style, slots={"quill_lane": 9}))


def test_quill_previews_and_alpha_mode_comparator():
    from scribe import style_library
    assert style_library.compile_bytes() == style_library.ARTWORK.read_bytes()
    subprocess.run([sys.executable, str(ROOT / "tools/build_quill_cards.py"), "--check"], check=True)
    sys.path.insert(0, str(ROOT / "tools"))
    from alpha_slot_budget import alpha_text, value_size
    assert value_size("mode", "QUILL") == 1 + sum(alpha_text("QUILL"))
