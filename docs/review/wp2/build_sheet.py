"""Build local WP2 visual studies using only shipped SCRIBE draw operations.

From the repo root: PYTHONPATH=scribe python docs/review/wp2/build_sheet.py
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import hashlib
import json

from PIL import Image, ImageDraw, ImageFont

from scribe.builder import Builder
from scribe import format as F, hershey
from scribe.render import render_png


HERE = Path(__file__).resolve().parent
W, H = 640, 432
BASES = {
    "dark": {"paper": "#101D24", "panel": "#304953B3", "head": "#172D37",
             "ink": "#F3F8F8", "muted": "#BDCFD3", "rail": "#FAD691", "alert": "#241506"},
    "light": {"paper": "#F1F5F5", "panel": "#FFFFFFBA", "head": "#DBE8EB",
              "ink": "#132C36", "muted": "#425C66", "rail": "#FAD691", "alert": "#241506"},
}
EXAMPLES = [
    {
        "key": "ics213", "abbr": "ICS-213", "title": "General Message", "kind": "MESSAGE",
        "catalog": "§2.1 form 1, ICS 213 General Message; §2.7 form-thread",
        "marker": "WA4XAB", "time": "14:11 UTC", "chip": "REPLY REQUESTED",
        "colors": {"dark": "#92DEE5", "light": "#155865"},
        "labels": [("ORIGIN", "Shelter Desk"), ("RECIPIENT", "Field Logistics"), ("SUBJECT", "Generator fuel")],
        "body": ["Need 4 fuel cans by 1600 UTC.", "Reply with an estimated arrival time."],
        "footer": "SENDER STATEMENT / NOT AN APPROVAL",
    },
    {
        "key": "damage", "abbr": "DAMAGE SURVEY", "title": "Initial Assessment", "kind": "SITE NOTE",
        "catalog": "§2.3 form 19, Damage Survey; §2.7 form-summary-card",
        "marker": "KA0XTT", "time": "14:29 UTC", "chip": "SECTOR C",
        "colors": {"dark": "#FFD7A2", "light": "#764706"},
        "labels": [("SECTOR", "C / Millturn"), ("STRUCTURE", "Residential"), ("CONDITION", "Minor damage")],
        "body": ["Two outbuildings lost roof panels.", "No personal details were recorded."],
        "footer": "TEAM 02 / INITIAL OBSERVATION ONLY",
    },
    {
        "key": "checkin", "abbr": "NET CHECK-IN", "title": "Station Arrival", "kind": "NET NOTE",
        "catalog": "§2.6 template 107, net-checkin-full; §2.7 NET compact path",
        "marker": "W1QTH", "time": "14:32 UTC", "chip": "NO TRAFFIC",
        "colors": {"dark": "#A9E7B9", "light": "#1B5C39"},
        "labels": [("NET", "Riverbend Drill"), ("TACTICAL", "North Gate"), ("PATH", "VHF / voice")],
        "body": ["At the sector gate on portable power.", "Ready to relay for the next 30 minutes."],
        "footer": "LOCATION SHOWN BY OPERATOR CHOICE",
    },
    {
        "key": "skywarn", "abbr": "SKYWARN", "title": "Spotter Report", "kind": "WX NOTE",
        "catalog": "§2.1 form 10, SKYWARN Spotter Report; G35/G44",
        "marker": "KA0XTT", "time": "14:46 UTC", "chip": "MEASURED",
        "colors": {"dark": "#D6CEFF", "light": "#4C3884"},
        "labels": [("EVENT", "Severe wind"), ("PEAK WIND", "64 mph"), ("LOCATION", "Millturn Ridge")],
        "body": ["Measured gust at 14:45 UTC.", "Tree down across the access path."],
        "footer": "SENDER UNITS RETAINED / 64 MPH",
    },
]


def rgb(text):
    return tuple(bytes.fromhex(text[1:7]))


def blend(color, back):
    weight = int(color[7:9], 16) / 255
    return tuple(round(weight * fg + (1-weight) * bg) for fg, bg in zip(rgb(color), rgb(back)))


def luminance(color):
    def linear(ch):
        ch = ch/255
        return ch/12.92 if ch <= .04045 else ((ch + .055)/1.055)**2.4
    return sum(w*v for w, v in zip((.2126, .7152, .0722), map(linear, color)))


def contrast(a, b):
    lo, hi = sorted((luminance(a), luminance(b)))
    return (hi+.05)/(lo+.05)


def motif(b, key, c, a):
    """Headline artwork never underlies text."""
    if key == "ics213":
        b.rect(512, 38, 83, 50, r=5, stroke=a, fill=None, width=2.5)
        b.polyline([(513,40),(553,64),(594,40)], stroke=a, width=2.5)
        b.polyline([(513,85),(538,62)], stroke=a, width=2)
        b.polyline([(594,85),(569,62)], stroke=a, width=2)
        b.line(476, 52, 505, 52, stroke=a, width=2)
        b.line(486, 73, 505, 73, stroke=a, width=2)
    elif key == "damage":
        b.polygon([(523,60),(553,37),(583,60),(583,86),(523,86)], fill=None, stroke=a, width=2.5)
        b.rect(547, 67, 13, 19, stroke=a, fill=None, width=2)
        b.polyline([(497,84),(504,95),(574,95),(601,73)], stroke=a, width=2)
        b.circle(497, 84, 4, fill=a, stroke=None)
        b.circle(601, 73, 4, fill=a, stroke=None)
    elif key == "checkin":
        b.line(506,76,596,76,stroke=a,width=2)
        b.polyline([(505,61),(526,61),(536,45),(551,78),(567,56),(582,61),(596,61)], stroke=a, width=3)
        b.circle(506,76,4,fill=a,stroke=None)
        b.circle(551,76,4,fill=a,stroke=None)
        b.circle(596,76,4,fill=a,stroke=None)
    else:
        for r in (15, 29, 43):
            b.circle(552,63,r,fill=None,stroke=a,width=1.7)
        b.line(552,63,585,36,stroke=a,width=3)
        b.circle(565, 73, 4, fill=a, stroke=None)


def card(study, mode):
    c = BASES[mode]
    a = study["colors"][mode]
    b = Builder(W, H, bg=c["paper"])
    sample_refs = {}

    def label(text, x, y, size, role, bg, xy, font=0, right=607, top=18):
        fill = a if role == "accent" else c[role]
        if (role, bg) in sample_refs:
            assert sample_refs[(role,bg)][0] == rgb(fill)
        sample_refs[(role,bg)] = (rgb(fill), xy)
        # Fit the actual Hershey ink, not character count or an unrelated font.
        # Bounds include one canvas unit on each side for the stroke radius.
        for chosen in range(size, 11, -1):
            glyphs, _ = hershey.place(font, text, x, y, chosen, 0)
            points = [pt for line in glyphs for pt in line]
            if (max(px for px, _ in points) + 1 <= right
                    and min(py for _, py in points) - 1 >= top):
                break
        else:
            raise ValueError(f"{study['key']} / {mode}: {text!r} does not fit")
        b.text(x, y, text, size=chosen, align="l", font=font, width=2.0, tcolor=fill)

    # Solid text plate to the left, diagonal texture and native vector icon to the right.
    # Gradient and hatch are deliberately excluded from text contrast calculations.
    b.rect(18, 18, 604, 92, r=11, fill=c["head"], stroke=None)
    g = b.lingrad(446, 18, 622, 102, [(0,c["head"]),(1,c["paper"])])
    b.rect(451, 22, 162, 84, r=9, fill=g, stroke=None)
    hatch = b.pal.hatch("/", 13, 1.0, c["muted"] + "25")
    b.rect(457, 24, 146, 78, r=9, fill=hatch, stroke=None)
    motif(b, study["key"], c, a)
    b.rect(30, 31, 5, 66, r=2, fill=a, stroke=None)
    label(study["abbr"] + "  /  WP2 STUDY", 46, 51, 17, "accent", "header", (410,30), right=433, top=30)
    label(study["title"], 45, 88, 33, "ink", "header", (410,30), font=1, right=433, top=58)

    b.rect(18, 118, 604, 36, r=8, fill=c["rail"], stroke=None)
    # Small custom P_LINES icon with no font dependence.
    b.polyline([(35,145),(43,128),(52,145),(35,145)], stroke=c["alert"], width=2, fill=None)
    b.line(43,133,43,139,stroke=c["alert"],width=2)
    b.circle(43,142,1,fill=c["alert"],stroke=None)
    label("EXERCISE - NOT REAL", 60, 143, 19, "alert", "rail", (306,136), font=1, right=295, top=124)
    label(study["time"], 506, 141, 15, "alert", "rail", (306,136), top=124)

    for i,(name,value) in enumerate(study["labels"]):
        x = 18 + i*206
        b.rect(x, 163, 192, 74, r=9, fill=c["panel"], stroke=None)
        label(name, x+13, 190, 13, "accent", "panel", (198,178), right=x+179, top=171)
        label(value, x+13, 221, 18, "ink", "panel", (198,178), font=1, right=x+179, top=195)

    b.rect(18, 246, 604, 123, r=9, fill=c["panel"], stroke=None)
    label(study["kind"], 32, 273, 14, "accent", "body", (350,270), top=253)
    label(study["chip"], 414, 273, 14, "muted", "body", (350,270), top=253)
    b.line(32, 284, 607, 284, stroke=a, width=1)
    for i,line in enumerate(study["body"]):
        label(line,32,313+30*i,19,"ink","body",(350,270),font=1)

    label(study["marker"],24,396,18,"accent","paper",(609,400),font=1,right=148,top=377)
    label(study["footer"],156,397,13,"muted","paper",(609,400),top=380)
    b.line(24,411,616,411,stroke=a,width=1.4)
    return b, sample_refs


def render(study,mode):
    b, refs = card(study,mode)
    data = F.encode(b.build())
    doc = F.decode(data, policy="reject")
    assert F.encode(doc) == data
    found = {op[-1] for c in doc for op in c.ops if op[0] == "TEXT"}
    need = {study["title"], study["marker"], "EXERCISE - NOT REAL", *study["body"],
            *[value for _,value in study["labels"]]}
    assert need <= found, need - found
    buf = BytesIO()
    info = {}
    render_png(doc, info=info).write_to_png(buf)
    assert not info["incomplete"] and not info["warnings"] and not info["notices"], info
    im = Image.open(buf).convert("RGB")
    assert im.size == (W,H)
    c = BASES[mode]
    expected = {"panel":blend(c["panel"], c["paper"]), "body":blend(c["panel"], c["paper"]),
                "paper":rgb(c["paper"]), "header":rgb(c["head"]), "rail":rgb(c["rail"])}
    results = {}
    for (role,area),(ink,point) in refs.items():
        paper = im.getpixel(point)
        assert max(abs(a-b) for a,b in zip(paper,expected[area]))<=2,(study["key"],mode,role,area,point,paper,expected[area])
        ratio = contrast(ink,paper)
        assert ratio >= 4.5,(study["key"],mode,role,area,ratio)
        results[f"{role} on {area}"]={"ink":ink,"rendered_background":paper,"sample_xy":point,"contrast":round(ratio,3)}
    name = f'{study["key"]}-{mode}.sbrd'
    (HERE/name).write_bytes(data)
    frames = (len(data)-7+79)//80
    return im, {"source":name, "file_bytes":len(data), "application_bytes":len(data)-7,
                "data_frames":frames,"seconds":round((2+7*frames)*.18,2),
                "sha256":hashlib.sha256(data).hexdigest(),"contrast":results}


def main():
    sheet = Image.new("RGB",(1316,1972),"#101C23")
    draw = ImageDraw.Draw(sheet)
    small=ImageFont.truetype("DejaVuSans.ttf",19)
    large=ImageFont.truetype("DejaVuSans-Bold.ttf",34)
    draw.text((24,19),"SCRIBE Field Forms",fill="#F3F8F8",font=large)
    draw.text((25,63),"WP2 layout studies  /  existing SCRIBE wire  /  not official forms",fill="#BDCFD3",font=small)
    report={}
    for i,study in enumerate(EXAMPLES):
        y=106+466*i
        results={}
        for j,mode in enumerate(("dark","light")):
            im,out=render(study,mode)
            x=18 + 652*j
            draw.text((x+3,y),f'{study["abbr"]}  /  {mode.upper()}  /  {out["file_bytes"]} B',
                      fill=study["colors"]["dark"],font=small)
            sheet.paste(im,(x,y+28))
            results[mode]=out
        report[study["key"]]={"catalog":study["catalog"],"variants":results}
    # Quantize only the composite sheet, not any SCRIBE content or contrast probe.
    sheet.quantize(colors=256,method=Image.Quantize.MEDIANCUT).save(HERE/"sample-sheet.png",optimize=True)
    (HERE/"measurements.json").write_text(json.dumps(report,indent=2)+"\n")
    rows=[]
    for study in EXAMPLES:
        r=report[study["key"]]["variants"]
        cells=[]
        for mode in ("dark","light"):
            v=r[mode]
            minimum=min(p["contrast"] for p in v["contrast"].values())
            cells.append(f'[{mode}]({v["source"]}) · {v["file_bytes"]} B · {v["seconds"]:.2f} s · {minimum:.2f}:1')
        rows.append(f'| {study["title"]} ({study["catalog"]}) | {" | ".join(cells)} |')
    (HERE/"README.md").write_text(
        "# WP2 field forms: presentation studies\n\n"
        "![Four fictional SCRIBE field forms, dark and light](sample-sheet.png)\n\n"
        "These are offline presentation studies, not official layouts, typed form records, assigned styles, "
        "or WP3 palette picks. The existing SCRIBE renderer draws every panel, hatch, path, and word from "
        "the linked native file. Calls and places are fictional; all four show an exercise warning. "
        "The message attribution is a sender statement, not proof of approval.\n\n"
        "| Form / template catalog mapping | Dark source · .sbrd bytes · FM estimate · min contrast | Light source · .sbrd bytes · FM estimate · min contrast |\n"
        "|---|---|---|\n" + "\n".join(rows) + "\n\n"
        "Catalog mapping: [TEMPLATE_CATALOG_V1](../../research/TEMPLATE_CATALOG_V1.md). "
        "No new opcodes, slots, or form identifiers are encoded. These are full-art file sizes, not the byte "
        "cost of a typed-form response or a library reference.\n\n"
        "Airtime: [SCRIBE §33](../../../spec/scribe-1.0.md#33-fm-bulletin-vhfuhf-acoustic-or-cabled), "
        "mode 16, 80 payload bytes per data frame, no callsign suffix or parity, two lead symbols. "
        "Application bytes = file bytes − 8 byte magic + one suffix-length byte. "
        "Seconds = (2 + 7 × ceil(application bytes / 80)) × 0.18. Station ID, retransmission, "
        "and QUILL timing are excluded. No RF or other transmit test was run.\n\n"
        "Contrast: the generator composites each translucent plate, samples the resulting Cairo-rendered "
        "background, and compares its luminance to each authored opaque text role using WCAG contrast "
        "(4.5:1 minimum). Decorative gradient and hatch are not behind text. Exact sampled RGB values, "
        "ratios, file hashes, and frame counts are in [measurements.json](measurements.json). This "
        "checks these eight studies, not certification of all future styles.\n\n"
        "Regenerate with `PYTHONPATH=scribe python docs/review/wp2/build_sheet.py`.\n")


if __name__ == "__main__":
    main()
