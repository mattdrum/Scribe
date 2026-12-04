"""Generate both QUILL QSL previews and their wire vectors from fictional contacts."""
import argparse
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import templates, tplref
from scribe.format import decode, encode
from scribe.render import render_png


def artifacts():
    cases = []
    for orientation, variant, lane, net in (("l", "HF", 0, "no-net"), ("p", "FM", 8, "net")):
        name = f"quill-{orientation}"
        slots = dict(call="W1AW", their_call="N0CALL", date="2026-12-04", mode="QUILL",
                     band="20 m" if variant == "HF" else "2 m", freq="14.090" if variant == "HF" else "145.500",
                     quill_variant=variant, quill_bps=250, quill_lane=lane, quill_net=net, snr=-6, utc_s=52335)
        doc = templates.fill_ref(name, **slots)
        ref = tplref.find(doc)[0]
        payload = tplref.encode(ref)
        png = io.BytesIO()
        render_png(decode(encode(doc))).write_to_png(png)
        yield ROOT / f"samples/starter/templates/{name}/{name}.png", png.getvalue()
        cases.append(dict(name=name, template=29, style=ref.style, slots=slots, hex=payload.hex(),
                          slots_only=len(payload), comparator="ft8-" + orientation))
    yield ROOT / "spec/library/quill-vectors.json", (json.dumps(cases, indent=2) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    for path, data in artifacts():
        if check:
            if path.read_bytes() != data:
                sys.exit(f"Regenerate {path.name}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
