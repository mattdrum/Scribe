"""Compile immutable art metadata for the offline receiver (standard library only)."""
import hashlib
import json
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe/scribe"))
from art_template import FIELD, SLOT_NAMES, render_template

LIBRARY = ROOT / "spec/library/art-styles"
OUT = Path(sys.argv[1])
plans = []


@lru_cache(None)
def plan_id(template):
    # Run the importer's formatter once for every presence mask. Private-use
    # characters stand for slot values; the receiver only splices those values
    # into the selected form. Received punctuation is never parsed as syntax.
    fields = list(dict.fromkeys(m.groups() for m in FIELD.finditer(template)))
    if len(fields) > 9 or any(0xE000 <= ord(c) < 0xE010 for c in template):
        raise ValueError("unsupported field-map expression")
    symbolic = FIELD.sub(lambda m: "{field%d}" % fields.index(m.groups()), template)
    forms = []
    for mask in range(1 << len(fields)):
        values = {f"field{i}": chr(0xE000 + i) for i in range(len(fields)) if mask & (1 << i)}
        forms.append(render_template(symbolic, values))
    plans.append(([(SLOT_NAMES.get(k, (k,)), int(i) if i is not None else None)
                   for k, i in fields], forms))
    return len(plans) - 1


def verified_bytes(record):
    data = (LIBRARY / record["path"]).read_bytes()
    if not data or len(data) != record["bytes"]:
        raise ValueError(f"invalid size for {record['path']}")
    if hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise ValueError(f"digest mismatch for {record['path']}")
    return data


def load_map(record):
    field_map = json.loads(verified_bytes(record))
    if field_map["empty_rule"] != "omit":
        raise ValueError("unknown omission rule")
    return field_map["views"]


def compile_library():
    catalog = json.loads((LIBRARY / "catalog-v1.json").read_bytes())
    if catalog["lib_version"] != 2:
        raise ValueError("unexpected library version")
    index = {}
    assets = bytearray()
    for style in catalog["styles"]:
        mapping = load_map(style["field_map"])
        for view in style["views"]:
            key = tuple(view[k] for k in ("style_id", "template_id", "animated", "art_variant"))
            if key in index:
                raise ValueError(f"duplicate bundled view {key}")
            start = len(assets)
            fields = [(f["chunk_index"], f["op_index"], f["demo_text"], plan_id(f["template"]))
                      for f in mapping[view["name"]]]
            assets.extend(verified_bytes(view))
            index[key] = (start, len(assets), view["sha256"], fields)
    if not index or len(index) != catalog["asset_count"]:
        raise ValueError(f"expected {catalog['asset_count']} bundled views, found {len(index)}")
    return assets, list(index.items())


assets, index = compile_library()
(OUT / "art.bin").write_bytes(assets)
(OUT / "art.json").write_text(json.dumps((plans, index), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
