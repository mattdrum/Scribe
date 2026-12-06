"""WP0b #45 card replay for offline research only; never loaded by the apps.

One portable drawing per orientation, and a separate, quarantined reproduction
of the old draft's byte experiment. The numeric proposals are not registered,
and these vectors are neither an encoder feature nor qualified for transport.
"""
import argparse
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import blocks, compact_slots, format as F, keyed_slots as wire, slots, templates, themes, tplref
from scribe.render import render_png

DIR = ROOT / "docs/review/quill-qsl-wp0"
PROVISIONAL = {"schema": 29, "styles": (26, 27), "mode": 36,
               "utc_s": 104, "variant": 208, "speed": 209, "lane": 210, "net": 211}
TIME = 52335


def preview(values, *, portrait):
    """Reuse #45's layout on the authored drawing path, without a registry."""
    from scribe.templates import B, Cl, Rw
    cells = [B("kv", label=label, fmt=fmt) for label, fmt in (
        ("VARIANT", "{quill_variant}"), ("SPEED", "{quill_bps} b/s"), ("LANE", "{quill_lane}"),
        ("NETWORK", "{quill_net}"), ("SNR", "{snr} dB"), ("UTC", "{utc_s}Z"))]
    columns = 2 if portrait else 3
    grid = [("1fr", Rw(*[("1fr", cell) for cell in cells[i:i + columns]]))
            for i in range(0, len(cells), columns)]
    layout = Cl((70, B("header")), (28, B("banner", text="QUILL  /  QSL")),
                ("1fr", B("to_radio")), *grid,
                (36, B("text_line", fmt="{date}   {band}   {mode}   {freq} MHz", align="c")))
    w, h = (408, 640) if portrait else (640, 408)
    cx = blocks.Ctx(w, h, themes.get(12), "fill", {k:v for k,v in values.items() if k in slots.KEYED_NAMES})
    cx.flat.update({k:str(v) for k,v in values.items() if k.startswith("quill_")})
    cx.flat["utc_s"] = f"{TIME//3600:02d}:{TIME//60%60:02d}:{TIME%60:02d}"
    cx.place("page", (0, 0, w, h))
    templates.lay(cx, layout, cx.body)
    if cx.warnings:
        raise ValueError("template preview text does not fit")
    doc = cx.b.build()
    assert not any(ch.type in ("x", "T", "F", "r") for ch in doc)
    return doc


def historical_candidate(values, *, portrait):
    """Generate old #45's provisional payload in a test-only adapter."""
    p = PROVISIONAL
    visible = {name: values[name] for name in ("call", "their_call", "date", "band", "freq", "snr")}
    fields = compact_slots.read_fields(slots.encode_slots(visible))
    fields += [wire.Field(index, 0, value) for index, value in (
        (8, p["mode"]), (p["utc_s"], TIME), (p["variant"], 2 if portrait else 1),
        (p["speed"], values["quill_bps"]), (p["lane"], values["quill_lane"]),
        (p["net"], 2 if portrait else 1))]
    fields.sort(key=lambda field: field.slot_id)
    return tplref._write(tplref.TplRef(p["schema"], style=p["styles"][portrait]), fields)


def artifacts():
    published = json.loads((ROOT / "spec/starter/costs.json").read_text())
    ceiling_by_key = {row["key"]: row["slots_only"] for row in published["templates"]}
    base = json.loads((ROOT / "spec/library/alpha-slot-budgets.json").read_text())
    cases = []
    for portrait, variant, lane, net in ((False, "HF", 0, "no-net"), (True, "FM", 8, "net")):
        layout = "portrait" if portrait else "landscape"
        counter = "ft8-p" if portrait else "ft8-l"
        # Fictional calls and contact. Frequency is illustrative only, never a default.
        new = dict(call="W1QTH", their_call="N0CALL", date="2026-12-04", mode="QUILL",
                   band="2 m" if portrait else "20 m", freq="145.500" if portrait else "14.090",
                   quill_variant=variant, quill_bps=250, quill_lane=lane, quill_net=net, snr=-6)
        values = {**new, "utc_s": TIME}
        display = {k:v for k,v in new.items() if k in slots.KEYED_NAMES}
        # The ordinary drawing carries these only as text, not reserved fields.
        # Rebuild with explicit trial-only values inserted into the local field view.
        by_value = F.encode(preview({**display, **{k:v for k,v in new.items() if k.startswith("quill_")}}, portrait=portrait))
        decoded = F.decode(by_value, policy="reject")
        assert F.encode(decoded) == by_value
        svg_content = " ".join(str(op) for c in decoded for op in c.ops)
        for word in (variant, "250 b/s", net, "14:32:15Z"):
            assert word in svg_content, (layout, word)
        payload = historical_candidate(values, portrait=portrait)
        ref = tplref.decode(payload)
        assert ref.forward_payload() == payload and tplref.encode(ref) == payload
        assert ref.slots.get("mode") != "QUILL" and PROVISIONAL["variant"] in ref.unknown_slots
        current = tplref.load_pack(tplref.PACK_DIR)
        assert current.resolve(ref)[3] == "Shown with the default style."
        ceiling = min(ceiling_by_key[counter], base[counter])
        assert len(payload) <= ceiling
        bitmap = io.BytesIO()
        render_png(decoded).write_to_png(bitmap)
        yield DIR / f"{variant.lower()}-{layout}.png", bitmap.getvalue()
        cases.append(dict(name=f"quill-{layout}", status="provisional-not-a-registry",
                          fictional=values, reference_hex=payload.hex(), slots_only=len(payload),
                          comparator=counter, ceiling=ceiling, by_value_document=len(by_value)))
    yield DIR / "provisional-vectors.json", (json.dumps(cases, indent=2) + "\n").encode()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    for path, data in artifacts():
        if not args.check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        elif path.suffix == ".json" and path.read_bytes() != data:
            raise SystemExit(f"Provisional vector differs: {path.name}")
        elif path.suffix == ".png":
            # Cairo implementations may serialize pixels differently. Validate
            # that the preview exists at its documented size, not the PNG bytes.
            from PIL import Image
            with Image.open(io.BytesIO(data)) as source, Image.open(path) as checked:
                assert checked.size == source.size


if __name__ == "__main__":
    main()
