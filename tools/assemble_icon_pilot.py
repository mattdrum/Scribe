"""Assemble the before/after caches from render_icon_pilot.py into mobile review pages."""

import argparse
import csv
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from scribe import mapsyms, stdlib, themes
from scribe.fieldicons import ALIASES, ICONS
from scribe.schematic.symlib import REG

P = argparse.ArgumentParser(description=__doc__)
P.add_argument("before", type=Path)
P.add_argument("after", type=Path)
P.add_argument("out", type=Path)
args = P.parse_args()
out = args.out
(out / "sheets").mkdir(parents=True, exist_ok=True)
old, new = [
    json.loads((d / "costs.json").read_text()) for d in (args.before, args.after)
]
fonts = {}


def font(size, bold=False):
    k = (size, bold)
    if k not in fonts:
        fonts[k] = ImageFont.truetype(
            "DejaVuSans" + ("-Bold" if bold else "") + ".ttf", size
        )
    return fonts[k]


def write(d, x, y, t, size=15, color="#172e3c", bold=False):
    d.text((x, y), t, fill=color, font=font(size, bold))


def chunks(xs, n):
    return [xs[i : i + n] for i in range(0, len(xs), n)]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def md(path, lines):
    path.write_text("\n\n".join(lines).rstrip() + "\n")


def take(label, base, row):
    with Image.open(base / (label + ".png")) as p:
        return p.crop((0, row * 68 + 8, 204, row * 68 + 60))


def top(d, title):
    d.rectangle((0, 0, 451, 59), fill="#233747")
    write(d, 8, 3, title, 17, "white", True)


def namebar(d, y, title, detail):
    d.rectangle((0, y, 451, y + 51), fill="#e8edf0")
    write(d, 7, y + 3, title, 16, bold=True)
    write(d, 7, y + 29, detail, 13)


def delta(label):
    return " / ".join(f"{a - b:+d}" for a, b in zip(new[label], old[label]))


def compare(items, name, title):
    height = 156
    im = Image.new("RGB", (452, 60 + len(items) * height), "#e8edf0")
    d = ImageDraw.Draw(im)
    top(d, title)
    write(d, 44, 33, "Before  ·  13 / 26 / 44", 14, "white")
    write(d, 248, 33, "After  ·  13 / 26 / 44", 14, "white")
    y = 60
    for label, subject in items:
        namebar(d, y, subject, "Δ encoded bytes at 13 / 26 / 44 px    " + delta(label))
        for j in (0, 1):
            yy = y + 52 + j * 52
            write(d, 2, yy + 16, ["Light", "Dark"][j], 13)
            im.paste(take(label, args.before, j), (44, yy))
            im.paste(take(label, args.after, j), (248, yy))
        y += height
    im.save(out / "sheets" / name, optimize=True)


def equipment(items, name):
    height = 364
    im = Image.new("RGB", (452, 60 + len(items) * height), "#e8edf0")
    d = ImageDraw.Draw(im)
    top(d, "Ham equipment  ·  thin / default / heavy")
    write(d, 44, 33, "Symbolic  ·  13 / 26 / 44", 14, "white")
    write(d, 248, 33, "Stylized  ·  13 / 26 / 44", 14, "white")
    y = 60
    for item in items:
        namebar(
            d,
            y,
            item,
            "Reference: " + ICONS[item].reference + "   ·   Light above, dark below",
        )
        for j in range(6):
            yy = y + 52 + j * 52
            d.rectangle((0, yy, 43, yy + 51), fill="#e8edf0" if j < 3 else "#324656")
            write(
                d,
                2,
                yy + 17,
                ["Thin", "Spec", "Heavy"][j % 3],
                12,
                "#162e3d" if j < 3 else "white",
            )
            for x, v in ((44, "symbolic"), (248, "stylized")):
                label = item.lower().replace(" ", "-") + "-" + v
                im.paste(take(label, args.after, j), (x, yy))
        y += height
    im.save(out / "sheets" / name, optimize=True)


book = "https://www.arrl.org/arrl-antenna-book"
hand = "https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf"
references = {
    "Supports": ("Antenna Book · building antenna systems and towers", book),
    "Directional": ("Antenna Book · multielement arrays, HF Yagis and quads", book),
    "Wire": ("Antenna Book · dipoles and monopoles, multiband HF antennas", book),
    "Vertical": ("Antenna Book · dipoles and monopoles, ground effects", book),
    "Broadband": ("Antenna Book · VHF, UHF and microwave antenna systems", book),
    "Loops": ("Antenna Book · loop antennas, HF Yagis and quads", book),
    "Microwave": ("Antenna Book · microwave antennas and space communications", book),
    "Station": ("Handbook · assembling a station and transceivers", hand),
    "Digital": ("Handbook · DSP, digital communications and station interfacing", hand),
    "RF equipment": ("Handbook · RF power amplifiers", hand),
    "Matching": ("Antenna Book · transmission line system techniques", book),
    "Measurement": ("Handbook · test equipment and measurement", hand),
    "Power": ("Handbook · power supplies", hand),
    "Feed lines": ("Antenna Book · transmission lines", book),
    "Grounding": ("Antenna Book · ground effects, building antenna systems", book),
    "Keying": ("Handbook · modulation and assembling a station", hand),
    "Audio": ("Handbook · station audio and interfacing", hand),
    "Packet": ("Handbook · digital communications", hand),
    "Repeater": ("Handbook · repeaters and assembling a station", hand),
    "Video": ("Handbook · image communications", hand),
}
ham = [k for k, i in ICONS.items() if i.reference != "Incident"]


def low_contrast_proofs(family):
    weak = []
    for variety in ("symbolic", "stylized"):
        label = family.lower().replace(" ", "-") + "-" + variety
        for row, theme, paper_name in ((0, "modern", "light"), (3, "dark", "dark")):
            paper = themes.get(theme)["colors"]["paper"]
            cell = take(label, args.after, row).crop((0, 0, 68, 52))
            pixels = cell.getcolors(68 * 52)
            if all(themes.contrast(bytes(rgb).hex(), paper) < 3 for _, rgb in pixels):
                weak.append(f"{variety} on {paper_name}")
    return weak


weak_proofs = {family: low_contrast_proofs(family) for family in ham}
weak_count = sum(len(proofs) for proofs in weak_proofs.values())
guide = "../../design/ICON-SYSTEM.md"
page = [
    "# Ham equipment",
    f"{len(ham)} families. Each left column is the symbolic or functional drawing. Each right column is the stylized drawing. Sizes run left to right from 13 to 26 to 44 px. Read the first three rows on light paper and the next three on dark paper. **Spec** means explicit WIDTH 1. Thin is 0.375, spec is 0.5 and heavy is 1 grid unit at 1:1. [Back to comparisons](README.md) · [Design guide]("
    + guide
    + ")",
    f"At 13 px, {weak_count} of {len(ham) * 4} thin specimens have no pixel at 3:1 contrast with their paper. The affected variety and theme appear under each sheet. Use the half-grid default for these single-pixel-density legends. Check the pictured details at native size when judging recognition.",
    "The byte triples below each sheet count one local definition and its first placement at each size. For a new family these bytes are the cost of adding it. A repeated placement costs 5 bytes at the origin. Candidate IDs in this pack are document-local.",
]
for i, group in enumerate(chunks(ham, 3), 1):
    n = f"ham-sweep-{i:02}.png"
    equipment(group, n)
    page.extend(
        [
            "## " + group[0] + (" through " + group[-1] if len(group) > 1 else ""),
            f"![Symbolic and stylized stroke sweep for {', '.join(group)}](sheets/{n})",
        ]
    )
    for k in group:
        ic = ICONS[k]
        title, url = references[ic.reference]
        circuit_source = ""
        if k in {
            "Battery",
            "Ground rod",
            "Linear amplifier",
            "Microphone",
            "Headphones",
            "Balun",
            "Unun",
            "Coax feedline",
            "Dummy load",
            "Lightning arrestor",
            "SWR power meter",
        }:
            circuit_source = " · [IEC 60617 circuit conventions](https://webstore.iec.ch/en/publication/2723)"
        cost = lambda variant: "/".join(
            map(str, new[k.lower().replace(" ", "-") + "-" + variant])
        )
        weak = weak_proofs[k]
        flag = " **13 px thin:** " + ", ".join(weak) + " below 3:1." if weak else ""
        page.append(
            f"**{k}.** {ic.cue} Symbolic {cost('symbolic')} B. Stylized {cost('stylized')} B.{flag} [{title}]({url}){circuit_source}"
        )
md(out / "HAM.md", page)
# Existing review counts and original verdicts come from the Package C inventory.
audit = list(csv.DictReader((out.parent / "symbol-audit/inventory.csv").open()))
legacy = {int(r["id"].split()[1]): r for r in audit if r["id"].startswith("USE ")}
badges = [r for r in audit if r["id"].startswith("pack/badge/")]
review = [
    "# Package C2 field icon pilot",
    f"**[Review all {len(ham)} paired ham drawings and their stroke sweeps](HAM.md)** · [Re-grade of all 49 waypoint symbols and nine badges](REGRADE.md) · [Design guide](../../design/ICON-SYSTEM.md) · [Identity proposal](../../adr/proposed-field-icon-families.md)",
    "The 1xx drawings, schematic bodies and weather glyphs supply the reference line language. The filled waypoint set uses a second language built around fixed fills, dark edging and initials. The pilot compares the new artwork against the existing drawings at the same origin. Every normal proof starts with the specified WIDTH 1. Each sheet reads **before on the left, after on the right**, light above dark, with 13, 26 and 44 px in each cell.",
    "Open the decoder-ready [ham equipment drawing](ham.sbrd) or [incident drawing](incident.sbrd) to inspect the pilot independently of the sheets. Both carry their own local definitions.",
    "The individual byte deltas accompany the drawings. For legacy USEs, compare the 6-byte installed reference with the new local definition plus first USE. Later placements reuse their definition. For badges, count expanded drawing ops with an empty reference, excluding palette setup. Schematic paint is resolved by the receiver, so its payload delta is zero. Costs use origin (0,0), exclude file framing and use no compression. [Exact costs](costs.csv)",
    "New equipment has no previous registered drawing. The ham page lists its first-placement cost and both varieties; the before/after sheets below cover every changed existing symbol, including every distinct IEC body.",
    "[Ham radio](#ham-radio) · [SAR and ICS](#sar-and-ics) · [Starter badges](#starter-badges) · [Schematic](#schematic) · [Reproduce](#reproduce)",
]
groups = {}
for cat in ("Ham radio", "SAR and ICS"):
    groups[cat] = [
        (f"use-{sid}", f"USE {sid} · {ALIASES[sid]}")
        for sid in sorted(ALIASES)
        if legacy[sid]["category"] == cat
    ]
groups["Starter badges"] = [
    ("badge-" + r["name"], "Badge · " + r["name"].upper()) for r in badges
]
groups["Schematic"] = [
    (
        f"schem-{int(r['id'].split()[1])}-{r['id'].split()[2].lower()}",
        r["id"] + " · " + r["name"],
    )
    for r in audit
    if r["id"].startswith("SCHEM ")
]
rows = []
for cat, items in groups.items():
    review.append("## " + cat)
    if cat == "SAR and ICS":
        review.append(
            "The NAPSG guideline reserves a diamond for an incident hazard, a triangle for an issued public warning, a rounded rectangle for infrastructure and deployable resources, and a circle for fixed incident resources. Compare the fire and danger diamonds, the hospital and police infrastructure frames, and the EOC and field-aid circles. The eye and person are observations. A helicopter remains the vehicle even though its GPX export names a helipad. The candidate symbols do not assign severity or dispatch status. [NAPSG guideline, sections III–VI](https://www.napsgfoundation.org/wp-content/uploads/2015/10/IncidentSymbol_Guideline_20160830_v2.0_PDF.pdf)"
        )
    if cat == "Starter badges":
        review.append(
            "These are standalone authored badges. The version-1 transmitted template keeps its original drawing and checksum. An absent reference takes no space in the new badge. A supplied reference is printed below the emblem."
        )
    if cat == "Schematic":
        review.append(
            "145 types and 45 distinct IEC bodies. Thin details and pin positions are the existing geometry. Compare the dark cells to see the change to component and wire ink."
        )
    for i, chunk in enumerate(chunks(items, 9), 1):
        n = slug(cat) + f"-{i:02}.png"
        compare(chunk, n, cat)
        review.append(
            f"![{cat}, {chunk[0][1]} through {chunk[-1][1]}, before and after](sheets/{n})"
        )
        for label, subject in chunk:
            rows.append(
                [
                    subject,
                    *old[label],
                    *new[label],
                    *[a - b for a, b in zip(new[label], old[label])],
                    n,
                ]
            )
for k in ham:
    for var in ("symbolic", "stylized"):
        label = k.lower().replace(" ", "-") + "-" + var
        rows.append(
            [
                k + " · " + var,
                "",
                "",
                "",
                *new[label],
                "",
                "",
                "",
                f"ham-sweep-{ham.index(k) // 3 + 1:02}.png",
            ]
        )
with (out / "costs.csv").open("w", newline="") as fp:
    wr = csv.writer(fp, lineterminator="\n")
    wr.writerow(
        [
            "subject",
            "before_13",
            "before_26",
            "before_44",
            "after_13",
            "after_26",
            "after_44",
            "delta_13",
            "delta_26",
            "delta_44",
            "sheet",
        ]
    )
    wr.writerows(rows)
review += [
    "## Reproduce",
    "The command below uses a separate checkout of the reviewed audit for the original renderer and starter block. Run with the project’s Python rendering dependencies, Pillow and DejaVu Sans. Each specimen passes through SCRIBE encode, decode and the Cairo reference renderer. Pillow arranges the resulting pixels and adds labels.",
    "~~~sh\ngit worktree add --detach /tmp/scribe-c2-before aceb8cc219c05fbc388338e0cb2c9e5801de992d\nPYTHONPATH=/tmp/scribe-c2-before/scribe python tools/render_icon_pilot.py before /tmp/scribe-c2-before-png\nPYTHONPATH=scribe python tools/render_icon_pilot.py after /tmp/scribe-c2-after-png\nPYTHONPATH=scribe python tools/assemble_icon_pilot.py /tmp/scribe-c2-before-png /tmp/scribe-c2-after-png docs/review/icon-pilot\npython tools/check_slot_budgets.py\n~~~",
]
md(out / "README.md", review)


# Re-evaluate the family on its own original artwork, independent of the proposed replacements.
notes = [
    "The filled pin and inset dominate the page beside the lighter 1xx outline pin language.",
    "The pennant shares its contour with flag_blue and loses its black staff on dark paper.",
    "The second flag relies on blue fill without a second distinguishing cue.",
    "The simple triangle already has a legible perimeter; move its fixed green/black paints to a role.",
    "The square keyline is sound, but its blue interior and dark rim disappear together.",
    "The diamond geometry is clean; its fixed yellow needs a use-time paint.",
    "The familiar star contour is already strong and only needs a theme-aware paint policy.",
    "The centred waypoint dot is genuinely solid and can keep its geometry with a named paint.",
    "The two strokes make an unambiguous X; their colour belongs to the caller.",
    "The stock building mixes an outlined roof with a filled block and a separate door colour.",
    "The solid vehicle body and black wheels lose their separation on dark paper.",
    "The cargo box, cab and black wheels depend on contrasting fills.",
    "The bicycle uses fixed black for its frame and wheels; retain the wheel centres in a new line drawing.",
    "The sail and hull divide the object by colour and the blue hull disappears.",
    "The navy silhouette loses the entire airframe on dark paper.",
    "The solid rotorcraft reads as a dark blob; rotor, skids and tail need separate centrelines.",
    "The square and cross duplicate the aid station; identify the hospital as a building.",
    "The cross has useful geometry but its fixed contrasting rim and fill need a named medical role.",
    "The two nested flame fills need a split-tip outline with a distinct inner turn.",
    "The star-and-shield fill treatment leaves only a star on dark paper.",
    "The filled roof and rectangular building repeat the house without a school-specific cue.",
    "The filled tent and black door lose the entrance on dark paper.",
    "The roof and doorway depend on separate colour regions and resemble the school.",
    "The water drop is solid blue with a black border; a role-coloured outline should retain the tip.",
    "The ICP letters crowd a dark box; a facility marker must read before its initials.",
    "The EOC disc relies on three tiny letters and a fixed purple backing.",
    "The mast has no caller-controlled ink; its monochrome outline disappears on dark paper.",
    "The short hard-black Yagi loses all elements on dark paper; use the common fed-array body.",
    "The D on a filled star provides little packet-relay information at legend size.",
    "The fixed purple wavefronts and black mast recede into dark paper.",
    "The disk survives apart from the string; the balloon needs an identifiable envelope and tether.",
    "The large W inside an aqua disk denotes a station only by text and colour.",
    "The reflector and feed are missing as recognizable parts of the receiving assembly.",
    "The head remains after the dark body disappears; the person needs one coherent silhouette.",
    "The box and cross depend on white bodywork and black wheels to read as an ambulance.",
    "A stripe on a rectangle cannot identify a fire engine without its ladder and cab.",
    "The filled H sign shares medical and lodging interpretations; a bed conveys lodging directly.",
    "The reversed cross repeats the hospital vocabulary; the shelter outline can identify a field site.",
    "The summit relies on coloured faces and a snow patch instead of a clear peak contour.",
    "The two small letters crowd the sign; the trail signpost should read from its shape.",
    "The P is an established identifier; retain the letter and give its keyline a role-coloured stroke.",
    "The triangle can imply an issued warning; use the hazard diamond for the legacy Danger Area feature.",
    "The fixed black hose disappears leaving an anonymous filled box.",
    "Three equal bars inside a plate resemble III rather than eating utensils.",
    "The small filled figures and coloured backing merge, losing the facility cue.",
    "The fixed eye fill needs an open contour and clearly separated pupil.",
    "The graticule remains a usable diagram once its hard-black strokes inherit ink.",
    "The solid camera rectangle and lens merge in the dark view.",
    "The violet television and its lettering depend on fill; scan lines and antenna can express ATV.",
]
minor = {515, 516, 517, 518, 519, 520, 529, 552, 558}
reg = [
    "# Re-grade of the original waypoint and badge families",
    "[Back to the pilot](README.md) · [Historical audit](../symbol-audit/README.md)",
    "The revised judgement considers fitness for the shared centreline system, including caller-controlled weight and theme. **40 of 49 waypoints need redraw; 9 retain usable geometry with a fix. All nine starter badges need a layout redraw.** The 1xx outlines, circuit geometry and weather glyphs remain the design references. The circuit paint issue is assessed separately from its geometry. The rows below supersede the corresponding historical verdicts in #95.",
]
assert len(notes) == 49
regrades = [
    (
        f"use-{sid}",
        f"USE {sid} · {legacy[sid]['name']}",
        legacy[sid]["verdict"],
        "fix" if sid in minor else "redraw",
        notes[sid - 512],
    )
    for sid in range(512, 561)
]
for r in badges:
    regrades.append(
        (
            "badge-" + r["name"],
            r["id"],
            r["verdict"],
            "redraw",
            f"The {r['name'].upper()} artwork uses theme roles, but inverts the motif inside a coloured disc and reserves a box for an absent reference.",
        )
    )
with (out / "regrade.csv").open("w", newline="") as fp:
    wr = csv.writer(fp, lineterminator="\n")
    wr.writerow(("id_and_name", "historical_verdict", "revised_verdict", "reason"))
    wr.writerows(r[1:] for r in regrades)
for i, chunk in enumerate(chunks(regrades, 8), 1):
    im = Image.new("RGB", (422, 56 + len(chunk) * 91), "#e8edf0")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 421, 55), fill="#233747")
    write(d, 8, 4, "Original artwork · revised grades", 17, "white", True)
    write(
        d,
        8,
        30,
        "Light  ·  13 / 26 / 44 px                 Dark  ·  13 / 26 / 44 px",
        13,
        "white",
    )
    y = 56
    for label, subject, previous, now, why in chunk:
        write(d, 6, y + 7, subject, 15, bold=True)
        write(d, 270, y + 7, previous + " → " + now, 14, "#873b27")
        im.paste(take(label, args.before, 0), (4, y + 35))
        im.paste(take(label, args.before, 1), (214, y + 35))
        y += 91
    n = f"regrade-{i:02}.png"
    im.save(out / "sheets" / n, optimize=True)
    reg += [
        "## " + chunk[0][1] + " through " + chunk[-1][1],
        f"![Original symbols with revised verdicts](sheets/{n})",
        "| ID and name | Verdict | Reason |\n|---|---|---|\n"
        + "\n".join(f"| {s} | **{v}** | {r} |" for _, s, _, v, r in chunk),
    ]
md(out / "REGRADE.md", reg)


# Two decoder-ready authoring specimens let reviewers inspect local IDs and edit use-time ink.
from scribe import format as F, themes, fieldicons
from scribe.builder import Builder

for title, names in (
    ("ham", ham),
    ("incident", [k for k in ICONS if ICONS[k].reference == "Incident"]),
):
    th = themes.get("dark")
    cols = 2
    doc = Builder(
        612, 32 + ((len(names) + cols - 1) // cols) * 46, bg=th["colors"]["paper"]
    )
    doc.cur.add("WIDTH", 1)
    doc.cur.add("CAPJOIN", 5)
    for index, key in enumerate(names):
        x, y = 10 + (index % cols) * 306, 26 + (index // cols) * 46
        doc.style(stroke=fieldicons.paint_for(key, th), width=0.5)
        variants = ("symbolic", "stylized") if title == "ham" else ("stylized",)
        for j, variety in enumerate(variants):
            fieldicons.place(doc, key, x + 15 + 35 * j, y, 26, variety)
        doc.text(x + 77, y + 4, key, size=9, tcolor=th["colors"]["ink"], width=0.7)
    wire = F.encode(doc.build())
    F.decode(wire)
    (out / (title + ".sbrd")).write_bytes(wire)
