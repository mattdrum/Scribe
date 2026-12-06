#!/usr/bin/env python3
"""Generate and check the README's filled template examples and exact costs."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))

from PIL import Image, ImageChops, ImageStat
from scribe import hershey, templates, tplref
from scribe.builder import Builder
from scribe.format import Doc, FILE_MAGIC, decode, encode
from scribe.render import Interpreter, render_png, surface_to_pil
from scribe.tiles import configure

ASSETS = Path("docs/media/readme-templates")
START, END = ("<!-- readme-templates:start -->", "<!-- readme-templates:end -->")
CARDS = (
    ("holiday-l", "Holiday", "Seasonal artwork and a personal greeting."),
    ("classic-l", "Classic QSL", "Parchment, a station profile and the contact details."),
    ("pota-l", "Parks on the Air", "A park reference and badge frame the contact."),
    ("dx-l", "DX contact", "Entity, grid and QSL route alongside the signal report."),
    ("sat-l", "Satellite", "Uplink, downlink and the pass details in one card."),
    ("contest-l", "Contest", "An exchange and a compact contact table."),
    ("eyeball-l", "Eyeball QSO", "A convention keepsake from Newington, CT."),
    ("ft8-l", "FT8", "A digital contact log with frequency and reports."),
)
THEMES = (
    ("parchment", "Parchment", None, 0),
    ("nautical", "Nautical", None, 1),
    ("christmas", "Christmas", None, 1),
    ("park", "Park", None, 1),
    ("dark", "Dark", None, 1),
    ("parchment", "Parchment + accent", "#ad4527", 5),
)
STYLES = (
    ("field-day-log", "Field Day contact log", "01 / CONTACTS", "#173950", "#8cdaeb",
     ("Operator", "Station heard", "UTC", "Band / mode", "Exchange"),
     ("K2XYZ", "W1AW", "1500", "20 m / FT8", "2A CT")),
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
    doc = checked_decode(blob)
    # Same offline Natural Earth policy as the README front art. This is not
    # a receiver setting and must never suppress an OSM/OTM tile attribution.
    assert all((op[-1] & 15) in (0, 2)
               for chunk in doc for op in chunk.ops if op[0] == "MAPVIEW")
    with patch.object(Interpreter, "paint_attributions", lambda self: None, create=True):
        surface = render_png(doc, templates=cache, info=info)
    if not allow_notices:
        assert not any(info[k] for k in ("incomplete", "warnings", "notices")), info
    return surface, info


def draw_form_motif(t, kind, color):
    """Native decoration in the open right half of the title band."""
    if kind == "01 / CONTACTS":
        # Field Day: a pitched tent, guy lines and a small mast.
        t.polyline([(432, 66), (472, 31), (509, 66)], stroke=color, width=1.5)
        t.polyline([(467, 66), (472, 31), (487, 66)], stroke=color, width=1)
        t.line(422, 66, 526, 66, stroke=color, width=1)
        t.line(513, 60, 513, 36, stroke=color, width=1)
        t.arc(513, 37, 13, -70, 110, stroke=color, width=1)
        t.arc(513, 37, 19, -70, 110, stroke=color, width=1)
    elif kind == "02 / OBSERVATION":
        # Spotter form: radar rings, sweep and a three-drop echo.
        for radius in (10, 18, 26):
            t.circle(482, 48, radius, fill=None, stroke=color, width=1)
        t.line(482, 48, 500, 29, stroke=color, width=1.5)
        for x, y in ((462, 36), (472, 39), (468, 49)):
            t.circle(x, y, 2, fill=color, stroke=None)
    else:
        # Net roster: three check-ins meeting at the control station.
        hub = (485, 48)
        for x, y in ((449, 29), (440, 54), (514, 65)):
            t.line(*hub, x, y, stroke=color, width=1)
            t.circle(x, y, 3, fill=color, stroke=None)
        t.circle(*hub, 10, fill=None, stroke=color, width=1.5)
        t.circle(*hub, 3, fill=color, stroke=None)


def custom(tid, title, tag, dark, tint, labels, values):
    b = Builder(640, 360, bg="#f9faf7")
    t = b.template(tid)
    t.rect(0, 0, 640, 79, fill=dark, stroke=None)
    t.rect(0, 76, 640, 3, fill=tint, stroke=None)
    draw_form_motif(t, tag, tint)
    t.text(26, 51, title, font=1, size=22, width=2, tcolor="white")
    t.text(614, 17, tag, align="r", size=12, width=1, tcolor=tint)
    edge = "#c9d4d2"
    muted = "#415a60"

    def field(i, x, y, w, size=17, color=dark):
        while size > 10 and hershey.advance_width(1, values[i], size) > w:
            size -= 1
        assert hershey.advance_width(1, values[i], size) <= w, (labels[i], values[i])
        t.field(x, y, i, align="l", font=1, size=size, width=2, tcolor=color)

    def label(i, x, y):
        t.text(x, y, labels[i].upper(), align="l", size=11, width=1, tcolor=muted)

    if tag == "01 / CONTACTS":
        # Logbook: contact columns, with operator separated from the contact.
        label(0, 40, 127)
        field(0, 134, 127, 340)
        t.rect(26, 153, 588, 106, r=7, fill="white", stroke=edge, width=1)
        t.line(26, 187, 614, 187, stroke=edge, width=1)
        for i, x, w in ((1, 42, 163), (2, 218, 79), (3, 309, 130), (4, 463, 131)):
            if i != 1:
                t.line(x - 12, 153, x - 12, 259, stroke=edge, width=1)
            label(i, x, 176)
            field(i, x, 228, w)
    elif tag == "02 / OBSERVATION":
        # The measured value takes priority over station metadata.
        t.rect(26, 104, 174, 207, r=7, fill=dark, stroke=None)
        t.text(43, 137, labels[3].upper(), align="l", size=12, width=1, tcolor=tint)
        field(3, 43, 203, 138, size=29, color="white")
        for i, x, w in ((0, 222, 128), (1, 365, 155), (2, 535, 76)):
            label(i, x, 123)
            field(i, x, 151, w, size=14)
        t.rect(220, 178, 394, 133, r=7, fill="white", stroke=edge, width=1)
        label(4, 237, 206)
        field(4, 237, 251, 352)
    else:
        # Numbered roster, with net control above and open traffic below.
        for i, x, w in ((0, 40, 330), (3, 461, 133)):
            label(i, x, 117)
            field(i, x, 143, w, size=16)
        for i, y in ((1, 163), (2, 214)):
            t.rect(26, y, 588, 45, r=5, fill="white", stroke=edge, width=1)
            t.circle(51, y + 22, 12, fill=dark, stroke=None)
            t.text(51, y + 26, str(i), align="c", size=10, width=1, tcolor="white")
            label(i, 73, y + 26)
            field(i, 217, y + 28, 370)
        label(4, 40, 296)
        field(4, 156, 298, 425, size=15)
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
    files = {}
    cards = []
    for key, label, caption in CARDS:
        slots = starter_slots(key)
        stream, filled, view = starter_card(key, slots)
        files[ASSETS / f"{key}.sbrd"] = filled
        files[ASSETS / f"{key}.ref.sbrd"] = FILE_MAGIC + stream
        files[ASSETS / f"{key}.png"] = png_bytes(view)
        cards.append(dict(key=key, label=label, caption=caption,
                          stream_bytes=len(stream), filled_file_bytes=len(filled)))

    slots = starter_slots("classic-l")
    default_bytes = cards[1]["stream_bytes"]
    themes = []
    for theme, label, accent, expected_delta in THEMES:
        key = "classic-l" if theme == "parchment" and not accent else (
            f"classic-l-{theme}" if not accent else "classic-l-accent")
        stream, filled, view = starter_card("classic-l", slots, theme=theme, accent=accent)
        delta = len(stream) - default_bytes
        assert delta == expected_delta, (theme, accent, delta)
        files[ASSETS / f"{key}.png"] = png_bytes(view)
        files[ASSETS / f"{key}.ref.sbrd"] = FILE_MAGIC + stream
        files[ASSETS / f"{key}.sbrd"] = filled
        themes.append(dict(key=key, label=label, stream_bytes=len(stream), delta=delta))
    files[ASSETS / "starter-measurements.json"] = (
        json.dumps(dict(cards=cards, themes=themes), indent=2) + "\n").encode()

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


def starter_slots(key):
    # Spell out the authored example values instead of inheriting sample identities.
    family = key.split("-")[0]
    slots = dict(call="K2XYZ", qth="Newington, CT", grid="FN31pr",
                 their_call="W1AW", their_grid="FN31pr", date="2026-12-06",
                 utc="1500", band="20 m", mode="FT8", rst_s="-06", rst_r="-11",
                 power_w=40, greeting="73 and thanks",
                 rig_text="HF field rig", ant_text="Portable dipole")
    slots.update({
        "holiday": dict(greeting="Merry Christmas and 73", year=2026,
                        message="Wishing you clear skies and good signals"),
        "pota": dict(park_ref="K-0000", venue="Training Park, CT", band="40 m", mode="SSB", rst_s="59", rst_r="57"),
        "dx": dict(dxcc="United States", qsl_req="TNX QSL", qsl_via="LoTW", mode="CW", rst_s="599", rst_r="579"),
        "sat": dict(satellite="AO-91", sat_mode="V/U FM", uplink="145.960", downlink="435.250",
                    max_el=62, pass_utc="1844", band="70 cm", mode="FM", rst_s="59", rst_r="59"),
        "contest": dict(contest="Training Contest CW", exch_s="001 A 72 CT", score=8400,
                        mode="CW", rst_s="599", rst_r="579"),
        "eyeball": dict(event="Radio Convention Drill", venue="Convention Hall, CT", qth="Newington, CT",
                        tagline="Good signals, better company", message="Great to meet in person!"),
        "ft8": dict(freq="14.074"),
    }.get(family, {}))
    contacts = {
        "contest": (
            ("W1AW", "1501", "20 m", "599", "579"),
            ("WA4XAB", "1502", "20 m", "599", "559"),
            ("KA0XTT", "1503", "40 m", "579", "559"),
            ("W1QTH", "1504", "40 m", "589", "579"),
            ("W1AW", "1511", "80 m", "599", "589"),
            ("WA4XAB", "1522", "15 m", "579", "559"),
        ),
        "ft8": (
            ("W1AW", "1501", "20 m", "-06", "-11"),
            ("WA4XAB", "1502", "20 m", "+02", "-03"),
            ("KA0XTT", "1503", "20 m", "-15", "-10"),
            ("W1QTH", "1504", "20 m", "-09", "-07"),
            ("W1AW", "1506", "20 m", "-03", "+01"),
        ),
    }
    if family in contacts:
        slots["qsos"] = [dict(call=call, utc=utc, band=band, mode=slots["mode"],
                             rst_s=sent, rst_r=received)
                         for call, utc, band, sent, received in contacts[family]]
    return slots


def starter_card(key, slots, **theme):
    ref_doc = templates.fill_ref(key, **theme, **slots)
    filled_doc = templates.fill(key, **theme, **slots)
    assert not ref_doc.starter_warnings and not filled_doc.starter_warnings, (
        key, theme, ref_doc.starter_warnings, filled_doc.starter_warnings)
    stream = encode(ref_doc, file=False)
    filled = encode(filled_doc, file=True)
    doc = checked_decode(stream)
    assert doc[1].type == "x" and doc[1].ext_id == tplref.EXT_ID
    ref = tplref.decode(doc[1].data)
    assert ref.template == templates.get(key)["id"]
    # Exercise the native reference and filled paths; show what the by-reference
    # recipient actually sees, not a copied image from the starter sample tree.
    view, _ = artwork(stream)
    artwork(filled)
    return stream, filled, view


def readme_section(files):
    vectors = json.loads(files[ASSETS / "vectors.json"])
    starter = json.loads(files[ASSETS / "starter-measurements.json"])
    at = ASSETS.as_posix()

    def image(key, label, width):
        return f'<img src="{at}/{key}.png" width="{width}" alt="{label}">'

    def card(row):
        key, label = row["key"], row["label"]
        return (f'{image(key, label, 420)}<br><strong>{label}</strong> · {row["caption"]}<br>'
                f'[**{row["stream_bytes"]:,} B stream**]({at}/{key}.ref.sbrd?raw=1) · '
                f'[{row["filled_file_bytes"]:,} B filled file]({at}/{key}.sbrd?raw=1)')

    def style(row):
        key, label = row["key"], row["label"]
        return (f'{image(key, label, 280)}<br><strong>{label}</strong><br>'
                f'[{row["stream_bytes"]:,} B stream]({at}/{key}.ref.sbrd?raw=1) ({row["delta"]:+d} B)<br>'
                f'[Filled .sbrd]({at}/{key}.sbrd?raw=1)')

    lines = [
        START, "## Templates", "",
        "A template is a reusable card layout with its own artwork, labels and space for your details. "
        "If both stations have the matching Starter Pack, you send a reference and the filled-in values, "
        "not the drawing or its pixels. Send the filled file when the other station doesn’t have the layout.",
        "", "| | |", "|---|---|",
    ]
    for i in range(0, len(starter["cards"]), 2):
        lines.append("| " + " | ".join(map(card, starter["cards"][i:i + 2])) + " |")
    lines.extend([
        "", "Stream sizes are measured SCRIBE payloads, excluding the eight-byte file signature and "
        "radio overhead. The reference downloads include the file signature so they open as .sbrd files.",
        "", "### Same template, your style", "",
        "All six cards below use the same Classic QSL layout and contact. Only the theme or accent changes.",
        "", "| | | |", "|---|---|---|",
    ])
    for i in range(0, len(starter["themes"]), 3):
        lines.append("| " + " | ".join(map(style, starter["themes"][i:i + 3])) + " |")
    lines.extend([
        "", "A whole theme is +1 B today (+0 B for the default). Independent border, font and logo "
        "switches and the logo slot (ADR 0013 style ID, switch block and slot 171) aren’t on the wire yet. "
        "Night Field is the app’s look, not a card theme.",
        "", "### Make your own", "",
        "Draw a layout, add numbered fields and share the exact layout with the other station. "
        f"The [step-by-step guide]({at}/README.md) shows how to build, share and fill it with the current tools.",
        "", "| Custom template | Filled file | Stream with shared layout |", "|---|---:|---:|",
    ])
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
