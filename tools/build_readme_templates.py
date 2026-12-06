#!/usr/bin/env python3
"""Generate and check the README's filled template examples and exact costs."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))

from PIL import Image, ImageChops, ImageStat
from scribe import hershey, templates, tplref
from scribe.builder import Builder
from scribe.format import Doc, FILE_MAGIC, decode, encode
from scribe.render import render_png, surface_to_pil
from scribe.tiles import configure

ASSETS = Path("docs/media/readme-templates")
START, END = ("<!-- readme-templates:start -->", "<!-- readme-templates:end -->")
QSL = dict(call="K2XYZ", their_call="W1AW",
           date="2026-12-06", utc="1500", band="20 m", mode="FT8", rst_s="-06",
           greeting="Thanks for the contact!")
STYLES = (
    ("field-day-log", "Field Day contact log", "01 / CONTACTS", "#173950", "#8cdaeb",
     ("Operator", "Station heard", "UTC", "Band / mode", "Exchange"),
     ("K2XYZ", "W1AW", "1500", "20 m / FT8", "2A TEST")),
    ("weather-report", "Weather spotter report", "02 / OBSERVATION", "#19443d", "#abdfb2",
     ("Observer", "Site", "UTC", "Rain", "Conditions"),
     ("WA4XAB", "Training Site A", "1510", "12 mm", "Drill: ponding")),
    ("net-check-in", "Net check-in sheet", "03 / ROSTER", "#463058", "#efc8ff",
     ("Net control", "Check-in 01", "Check-in 02", "UTC", "Traffic"),
     ("KA0XTT", "K2XYZ", "W1QTH", "1520", "None pending")),
)


def checked_decode(blob):
    report = []
    doc = decode(blob, report=report, policy="reject")
    assert report and all(status == "ok" for _, status in report)
    assert not doc.warnings and not doc.undecodable
    assert encode(doc) == blob
    return doc


def artwork(blob, cache=None, *, allow_notices=False):
    info = {}
    surface = render_png(checked_decode(blob), templates=cache, info=info)
    if not allow_notices:
        assert not any(info[k] for k in ("incomplete", "warnings", "notices")), info
    return surface, info


def custom(tid, title, tag, dark, tint, labels, values):
    b = Builder(640, 360, bg="#f9faf7")
    t = b.template(tid)
    t.rect(0, 0, 640, 79, fill=dark, stroke=None)
    t.rect(0, 76, 640, 3, fill=tint, stroke=None)
    t.text(26, 51, title, font=1, size=22, width=2, tcolor="white")
    t.text(614, 30, tag, align="r", size=12, width=1, tcolor=tint)
    for i, (label, value) in enumerate(zip(labels, values, strict=True)):
        x, y = (26 if i % 2 == 0 else 329), 101 + i // 2 * 74
        w = 588 if i == 4 else 285
        assert hershey.advance_width(1, value, 17) <= w - 36
        t.rect(x, y, w, 60, r=7, fill="white", stroke="#c9d4d2", width=1)
        t.text(x + 14, y + 19, label.upper(), align="l", font=0, size=11, width=1, tcolor="#415a60")
        t.field(x + 14, y + 46, i, align="l", font=1, size=17, width=2, tcolor=dark)
    t.text(28, 340, "EXERCISE ONLY  /  FICTIONAL DATA", align="l", size=11, width=1, tcolor="#415a60")
    layout = b.build(include=("T",))
    f = b.fields_chunk(tid, values)
    return encode(layout, file=True), encode(Doc([f]), file=False), encode(Doc([*layout, f]), file=True)


def png_bytes(surface):
    result = BytesIO()
    surface.write_to_png(result)
    return result.getvalue()


def build():
    configure(online=False)
    built = encode(templates.fill_ref("minimal-l", **QSL), file=True)
    doc = checked_decode(built)
    assert [c.type for c in doc] == ["H", "x"] and doc[1].ext_id == tplref.EXT_ID
    ref = tplref.decode(doc[1].data)
    assert ref.template == templates.get("minimal-l")["id"]
    assert ref.slots == templates._prep_slots(QSL)
    surface, _ = artwork(built)
    jpg = BytesIO()
    surface_to_pil(surface).save(jpg, "JPEG", quality=82, subsampling=0, optimize=False)
    files = {
        ASSETS / "qsl.sbrd": built, ASSETS / "qsl.png": png_bytes(surface),
        ASSETS / "qsl.jpg": jpg.getvalue(), ASSETS / "qsl.txt": (
            "QSL from K2XYZ to W1AW. "
            "2026-12-06 1500 UTC, 20 m FT8, RST -06. Thanks for the contact!\n"
        ).encode("ascii"),
    }
    vectors = []
    for index, style in enumerate(STYLES, 1):
        name, title, *_unused, labels, values = style
        layout, stream, filled = custom(index, *style[1:])
        t = checked_decode(layout)[0]
        f = checked_decode(stream)[0]
        assert t.type == "T" and f.type == "F" and f.tid == t.tid == index
        assert f.tcrc == t.received_tcrc and list(f.values) == list(values)
        via_shared, _ = artwork(stream, {index: t})
        via_self_contained, _ = artwork(filled)
        assert surface_to_pil(via_shared).tobytes() == surface_to_pil(via_self_contained).tobytes()
        _, missing = artwork(stream, allow_notices=True)
        assert any("template is missing or does not match" in msg for msg in missing["incomplete"])
        files.update({ASSETS / f"{name}.{suffix}": data for suffix, data in {
            "template.sbrd": layout, "values.sbrd": FILE_MAGIC + stream,
            "sbrd": filled, "png": png_bytes(via_self_contained),
        }.items()})
        vectors.append(dict(name=name, label=title, template_id=index, template_crc=f.tcrc,
                            fields=dict(zip(labels, values, strict=True)), layout_file_hex=layout.hex(),
                            values_stream_hex=stream.hex(), filled_file_hex=filled.hex(),
                            layout_file_bytes=len(layout), stream_bytes=len(stream),
                            filled_file_bytes=len(filled)))
    files[ASSETS / "vectors.json"] = (json.dumps(vectors, indent=2) + "\n").encode()
    return files


def readme_section(files):
    ref, png, jpg, txt = (len(files[ASSETS / name]) for name in
                          ["qsl.sbrd", "qsl.png", "qsl.jpg", "qsl.txt"])
    vectors = json.loads(files[ASSETS / "vectors.json"])
    at = ASSETS.as_posix()
    lines = [
        START, "## Templates", "",
        "A template is a reusable blank card: it holds the layout, labels and artwork. "
        "When both stations already have the matching layout, you send its reference and "
        "the filled-in values, not the layout or its pixels. If they don’t share that layout, "
        "send a filled card that includes it instead. Anyone can make a template.",
        "", "### Built-in example: Minimal QSL", "",
        f'<img src="{at}/qsl.png" width="520" alt="Filled Minimal QSL from K2XYZ to W1AW">', "",
        "| Same contact, four representations | Measured bytes |", "|---|---:|",
        f"| [SCRIBE by reference]({at}/qsl.sbrd?raw=1), same installed Starter Pack "
        f"| **{ref - len(FILE_MAGIC):,} B stream** ({ref:,} B file) |",
        f"| [PNG]({at}/qsl.png), lossless, same 640×408 render | {png:,} B |",
        f"| [JPEG]({at}/qsl.jpg), quality 82, 4:4:4, same 640×408 render | {jpg:,} B |",
        f"| [Plain ASCII]({at}/qsl.txt), same contact fields and note, no layout | {txt:,} B |",
        "",
        "The stream size is the exact SCRIBE payload handed to a radio transport. It includes "
        "SCRIBE framing and checksums but excludes the eight-byte file signature, radio "
        "framing, error correction and retries. Plain text is a good alternative when "
        "the recipient doesn’t need the layout.", "", "### Make your own", "",
        "Draw the static labels and shapes, place numbered fields where answers should go, "
        "and give both stations the exact same layout. Fill the fields in order and check "
        f"the recipient’s preview. The [step-by-step guide]({at}/README.md) shows how to "
        "build, share and fill a custom layout using the current reference tools.",
        "", "| Custom template | Filled file | Stream with shared layout |", "|---|---:|---:|",
    ]
    for row in vectors:
        name = row["name"]
        lines.append(f'| <img src="{at}/{name}.png" width="288" alt="{row["label"]}"><br>'
                     f'[{row["label"]}]({at}/{name}.sbrd?raw=1) · '
                     f'[Layout]({at}/{name}.template.sbrd?raw=1) · '
                     f'[Values]({at}/{name}.values.sbrd?raw=1) | '
                     f'{row["filled_file_bytes"]:,} B | {row["stream_bytes"]:,} B |')
    return "\n".join(lines + ["", "The custom layouts use local IDs, not new built-in "
                               "template IDs. The stream figures omit the one-time layout delivery.", END])


def sync_readme(block):
    old = (ROOT / "README.md").read_text()
    if START in old:
        assert old.count(START) == old.count(END) == 1
        revised, count = re.subn(re.escape(START) + r".*?" + re.escape(END),
                                 lambda _: block, old, flags=re.S)
        assert count == 1
        return revised
    anchor = '## <img src="docs/media/readme-v2/branding/quill.png"'
    assert old.count(anchor) == 1
    return old.replace(anchor, block + "\n\n" + anchor)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = build()
    if args.check:
        for name, data in files.items():
            actual = (ROOT / name).read_bytes()
            if name.suffix in {".jpg", ".png"}:
                # Cairo/codec versions can differ. Compare decoded pixels while
                # displaying the exact byte count of each committed baseline.
                with Image.open(BytesIO(actual)) as a, Image.open(BytesIO(data)) as b:
                    assert a.size == b.size, name
                    difference = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
                    assert max(ImageStat.Stat(difference).mean) < 0.6, name
                files[name] = actual
            else:
                assert data == actual, name
        assert sync_readme(readme_section(files)) == (ROOT / "README.md").read_text()
    else:
        (ROOT / ASSETS).mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            (ROOT / name).write_bytes(data)
        (ROOT / "README.md").write_text(sync_readme(readme_section(files)))
    print(readme_section(files))


if __name__ == "__main__":
    main()
