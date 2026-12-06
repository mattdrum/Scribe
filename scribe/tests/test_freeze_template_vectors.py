"""Check the ADR 0013 wire fixtures against the common framed-field reader."""
import hashlib
import json
import re
import runpy
from copy import deepcopy
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image
from scribe import compact_slots, keyed_slots, slots
from scribe.format import R, W

FIXTURES = Path(__file__).resolve().parents[2] / "spec/library/freeze"


def cases(file):
    return json.loads((FIXTURES / file).read_bytes())


@pytest.mark.parametrize("v", cases("slots.json"), ids=lambda v: v["name"])
def test_slot_envelope(v):
    raw = bytes.fromhex(v["slots_hex"])
    r = R(raw)
    field, = keyed_slots.decode(r)
    assert r.p == r.end and (field.slot_id, field.wire_class) == (v["slot"], v["wc"])
    body = bytes.fromhex(v["body_hex"])
    if v["wc"] == 3:
        assert field.value == keyed_slots.TypedValue(v["type"], v["sem_ver"], body)
    elif v["wc"] == 2:
        assert field.value == body
    else:
        w = W()
        (w.s if v["wc"] == 1 else w.u)(field.value)
        assert bytes(w.b) == body
    assert keyed_slots.encode([field]) == raw


def test_inventory_and_type_coverage():
    subprocess.run([sys.executable, FIXTURES / "check_manifest.py"], check=True)
    assert {v["type"] for v in cases("slots.json")} == set(range(1, 60))


def test_append_only():
    check = runpy.run_path(str(FIXTURES / "check_manifest.py"))["check_successor"]
    v1 = json.loads((FIXTURES.parent / "manifest-v1.json").read_bytes())
    v2 = deepcopy(v1)
    v2["lib_version"] = 2
    v2["objects"].append({**v2["objects"][0], "version": 2})
    check(v1, v2)
    for action in ("remove", "renumber", "rehash"):
        bad = deepcopy(v2)
        if action == "remove":
            bad["objects"].pop(0)
        elif action == "renumber":
            bad["objects"][0]["id"] = 999
        else:
            bad["objects"][0]["hash"]["digest"] = "00" * 32
        with pytest.raises(ValueError):
            check(v1, bad)


GENERIC = [(39, 27), (59, 40), (79, 60), (99, 80), (119, 100), (159, 120),
           (179, 160), (199, 180), (214, 200), (229, 215), (239, 230), (255, 0)]


@pytest.fixture(scope="module")
def alias_registry():
    """Join the frozen §5.3 alias table to the §6 template/style-set registry."""
    adr = (FIXTURES.parents[2] / "docs/adr/0013-template-registry-v1.md").read_text()
    alias_table = adr.split('### 5.3 Mapping', 1)[1].split('**How the split was decided', 1)[0]
    template_table = adr.split('## 6.', 1)[1].split('## 7.', 1)[0]
    sets = {}
    for row in template_table.splitlines():
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        if len(cells) == 5 and cells[0].isdigit():
            sets[int(cells[0])] = cells[-1]
    aliases = {}
    for alias, template, style, description in re.findall(
            r"^\| (\d+) \| [^|]+ \| (\d+) [^|]+ \| (\d+) ([^|]+) \|$", alias_table, re.M):
        aliases[int(alias)] = dict(template=int(template), set=sets[int(template)], style=int(style),
                                   switches=[[6, 1]] if "switch map=off" in description else [])
    assert set(aliases) == set(range(1, 27))
    return aliases


def test_complete_alias_vector_pairs():
    names = [v["name"] for v in cases("template-headers.json") if v["name"].startswith("alias_")]
    assert sorted(names) == sorted(f"alias_{encoding}_{n}"
                                   for n in range(1, 27) for encoding in ("alpha", "keyed"))


@pytest.mark.parametrize("v", cases("template-headers.json"), ids=lambda v: v["name"])
def test_header(v, alias_registry):
    raw = bytes.fromhex(v["payload_hex"])
    r = R(raw)
    flags = r.u8()
    if flags & 0xf0 and not flags & 8:
        assert v["expect"] == "damaged"
        return
    pack = r.u() if flags & 4 else 1
    assert pack == 1
    minimum = r.u() if flags & 64 else 1
    if minimum == 0:
        assert v["expect"] == "damaged"
        return
    template = r.u()
    style = r.u() if flags & 16 else 0
    theme = r.u() if flags & 1 else 0
    if flags & 2:
        r.raw(4 * r.u())
    switches = [(r.u(), r.u()) for _ in range(r.u())] if flags & 32 else []
    headers = [(r.u(), r.raw(r.u())) for _ in range(r.u())] if flags & 128 else []
    if v["name"].startswith("alias_"):
        _, encoding, number = v["name"].split("_")
        assert template == int(number) and flags == {"alpha": 0, "keyed": 8}[encoding]
        assert alias_registry[template] == v["expected_alias"]
        assert r.u() == 0 and r.p == r.end
        return
    tail = r.raw(r.end - r.p)
    fields = compact_slots.decode_list(tail)
    name = v["name"]
    if name.startswith("unknown_template_"):
        if template < 256:
            generic = next(value for end, value in GENERIC if template <= end)
        else:
            family = template >> 8
            generic = GENERIC[family - 1][1] if 1 <= family <= 11 else 0
        assert v["expect"].startswith(f"generic {generic}," if generic else "minimal/kv")
        assert fields == [keyed_slots.Field(19, 0, 5)]
    elif name in ("future_template_hint", "future_style_hint", "unknown_hint"):
        hint = R(dict(headers)[1]).u()
        assert hint == (4999 if name == "unknown_hint" else 61)
        if name == "future_style_hint":
            assert R(dict(headers)[2]).u() == 2
    elif name in ("capability_header", "wide_capability_header"):
        summary = R(dict(headers)[7])
        assert minimum == 1 and summary.u() == 2
        assert summary.u() == (63 if name == "capability_header" else 1 << 63)
        assert summary.p == summary.end
    elif name == "unknown_switch_ignore":
        assert switches == [(99, 1), (11, 1)]
    elif name == "keyed_slots_basic":
        assert len(raw) == 37
        decoded, extras = slots.decode_fields(fields)
        assert not extras and decoded["call"] == "W1QTH" and decoded["their_call"] == "WA4XAB"
        assert decoded["date"] == "2026-11-28" and decoded["grid"] == "FN31"
    elif name == "style_theme_compose":
        assert (template, style, theme) == (27, 13, 7)
        assert slots.decode_fields(fields) == (v["inputs"], [])
        png = FIXTURES / "postcard.png"
        assert hashlib.sha256(png.read_bytes()).hexdigest() == v["png_sha256"]
        with Image.open(png) as image:
            assert image.size == (640, 408)
            assert hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest() == v["rgba_sha256"]
    elif name == "slot_wc_mismatch":
        assert slots.decode_fields(fields) == ({"power_w": 5}, [1])
    elif name.startswith("library_v"):
        assert minimum == (1 if name == "library_v1_default" else 2)
