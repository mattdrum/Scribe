"""Update the registry inventory with the evidence from one complete audit run."""

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument(
    "directory",
    type=Path,
    help="Directory with Pages.json, App.json, App-78.json, strokes.json, workflows.jsonl and secondary.jsonl",
)
args = parser.parse_args()
folder = args.directory
matrix_file = Path("docs/editor/COVERAGE_MATRIX.md")
registry = [
    tuple(c.strip() for c in line.split("|")[1:5])
    for line in matrix_file.read_text().splitlines()
    if "| 0x" in line
]
grammar_source = Path("spec/scribe-1.0.md").read_text()
special = dict(
    re.findall(r"^\| [0-9A-F]{2} (\w+) \| ([^|]+?) \|", grammar_source, re.MULTILINE)
)
special["SCHEM"] = (
    "origin, step, flags, extent, extensions, parts, optional nets and wires (§16)"
)
special["MOPT"] = (
    "b flags, b units, b coordfmt, optional extension byte and options (§15)"
)
# Keep the readable family/chunk labels, but source every opcode and its grammar from the appendix.
appendix = Path("spec/appendix-opcodes.md").read_text()
opcodes = {
    name: (code, fields)
    for code, name, fields in re.findall(
        r"^\| `(0x\w{2})` \| `(\w+)` \| `([^`]+)` \|", appendix, re.MULTILINE
    )
}
assert {
    (h, n) for f, h, n, _ in registry if f not in {"Capability", "Chunk", "Extension"}
} == {(h, n) for n, (h, _) in opcodes.items()}
registry = [
    (
        f,
        h,
        n,
        ("u len, " + special[n])
        if opcodes.get(n, ("", g))[1] == "!"
        else opcodes.get(n, ("", g))[1],
    )
    for f, h, n, g in registry
]
hosts = ["Pages", "App", "App-78"]


def load(name):
    return json.loads((folder / (name + ".json")).read_text())


def lines(name):
    return dict(
        json.loads(line)
        for line in (folder / (name + ".jsonl")).read_text().splitlines()
    )


controls = lines("workflows")
extra = lines("secondary")
runs = {h: load(h) for h in hosts}
pixels = load("strokes")["visible"]
target = {
    "TEXT": "text",
    "LINE": "line",
    "POLYLINE": "polyline",
    "RECT": "rect",
    "ELLIPSE": "ellipse",
    "ARC": "arc",
    "USE": "icon",
    "GEOMARK": "pin",
    "GEOPATH": "path",
    "CHART": "chart",
    "QR": "qr",
    "IMAGE": "image",
    "SCHEM": "circuit",
    "ext 64": "dim",
}
conditional = {"REQLIB", "XOPM", "PATTERN", "HATCH", "MLINE", "MLAYER", "M3_MESH"} | {
    "chunk X",
    "chunk T",
    "chunk F",
    "chunk r",
    "chunk x",
}
one_operand = {
    "WIDTH",
    "ALPHA",
    "FONT",
    "TSIZE",
    "TCOLOR",
    "FILL",
    "STROKE",
    "TALIGN",
    "ROTATE",
}
header = """# Editor coverage at Checkpoint 0

The 186 rows comprise 149 registered opcodes, 13 chunks, five extensions and 19 capability masks. The four ratings in each editor column are **create / edit / preview / explain**, in that order. The editors are Pages main, App main and the exact #78 App build. The engine proof has its own results.

**Y** records an intentional UI action or a demonstrated receiver effect for the row. **Partial** records generated side effects, a subset of operands, feedback alone, or a one-line instruction. **No** means the exercised routes offered no evidence for that action. The counts are gaps against full coverage. An intentionally invisible private opcode or a capability declaration can correctly have a preview gap. The tests measure the three browser editors, including their integrated card and dictionary tools. Separate protocol utilities, the future shared engine and hand-written input do not earn create credit.

For each row, open the witness named in the first four columns, then the matched control with that one element removed or switched off. The **File** evidence is the source used by the witness builder. **Draw** names an action from a blank file and the downloaded file is decoded. **Field** names the Pages tree property changed before downloading and decoding the same opcode. **Drag** uses the App’s own exported object, reopens it, drags it, then compares its operands. **Help** reads the active tool hint. **Preview** names the browser signals that differed in Pages / App / #78 order. “pixels” means the independent WASM raster also changed. A changed notice, DOM-only change, missing paint, or a known failing variant earns at most partial. For HATCH and MLINE see the [stroke comparisons](STROKE_INVENTORY.md). Identical cells share the same reproduction. Header masks are toggled in isolation. No mask is credited with drawing the feature it merely declares.

[Browser file and control comparison](audit-scripts/browser-matrix.mjs) · [Witness construction](audit-scripts/witnesses.mjs) · [Blank-file workflows](audit-scripts/workflows.py) · [Secondary UI](audit-scripts/secondary.py) · [Receiver pixels](audit-scripts/strokes.mjs) · [Custom-symbol replay](audit-scripts/selection.py)

## Gaps by family

Each group of four numbers counts rows below Y for create / edit / preview / explain. A partial result counts as one gap in that column. Counts in different columns can refer to the same row.

| Family | Rows | Pages main C/E/P/H | App main C/E/P/H | App #78 C/E/P/H |
|---|---:|---|---|---|
"""
counts = defaultdict(lambda: [[0] * 4 for _ in hosts])
sizes = defaultdict(int)
rows = []
for family, hexcode, label, fields in registry:
    key = " ".join(label.split()[:2]) if family == "Extension" else label
    assert all(key in runs[h] and not runs[h][key].get("error") for h in hosts), key
    assert key in pixels
    ev = []
    reference = runs["Pages"][key]["source"]
    preview_notes = []
    values = []
    for hi, h in enumerate(hosts):
        r = runs[h][key]
        flowing = controls[["Pages main", "App main", "App #78"][hi]]
        addon = extra[h]
        c = e = p = helptext = "no"
        draw = None
        tool = target.get(key)
        for action, v in flowing.items():
            if not isinstance(v, dict):
                continue
            produced = (
                key in v.get("ops", [])
                or (family == "Chunk" and key[6:] in v.get("chunks", []))
                or (family == "Capability" and int(hexcode, 16) & v.get("caps", 0))
            )
            if produced and draw is None:
                c, draw = "partial", action
        for action in ["compact", "equipment", "word", "layer", "block"]:
            if action not in addon:
                continue
            v = addon[action]
            if key.startswith("ext ") and int(key[4:]) in v["extensions"]:
                c, draw = (
                    "Y",
                    {
                        "compact": "card reference",
                        "equipment": "dictionary equipment",
                        "word": "dictionary term",
                    }.get(action, action)
                    if c != "Y"
                    else draw,
                )
            elif draw is None and (
                key in v["ops"] or family == "Chunk" and key[6:] in v["chunks"]
            ):
                c, draw = "partial", action
        if tool and tool in flowing:
            c, draw = "Y", tool
        if key in {"chunk D", "chunk H"}:
            c, draw = "Y", "New"
        if key == "chunk p" and hi:
            c, draw = "Y", "Reply"
        if h == "Pages" and key in {"chunk S", "SYMDEF"}:
            c, draw = "Y", "Make symbol"
        if h == "Pages" and key in {"chunk D", "chunk H", "chunk S"}:
            e = "partial" if key == "chunk D" else "no"
        if h != "Pages" and key == "chunk D":
            e = "partial"
        if key in {"chunk D"}:
            ev.append("Edit drawing child")
        if draw:
            ev.append("Draw " + draw)
        if r.get("edit"):
            e = "Y" if key in one_operand else "partial"
            ev.append("Field " + r["edit"])
        if h == "Pages" and key == "ext 67":
            e = "partial"
            ev.append("Edit card callsign")
        if key == "SCHEM" and h == "Pages":
            e = "partial"
            ev.append("Circuit → connect pins")
        if hi and tool and flowing.get(tool, {}).get("moveTarget"):
            e = "partial"
            ev.append("Drag " + tool)
        if hi and key == "XOP" and flowing["dim"].get("moveTarget"):
            e = "partial"
            ev.append("Drag dim")
        if h == "Pages" and tool and flowing.get(tool, {}).get("hint"):
            helptext = "partial"
            ev.append("Help " + tool)
        if h == "Pages" and key in {"MARKERS", "XOP"}:
            related = "arrow" if key == "MARKERS" else "dim"
            helptext = "partial"
            ev.append("Help " + related)
        diff = set(r["diff"])
        signals = sorted(diff)
        if pixels[key] and "picture" in diff:
            signals.append("pixels")
        if {
            "pages",
            "transport",
            "signature",
            "audio",
            "motion",
        } & diff or "pixels" in signals:
            p = "Y"
        elif diff:
            p = "partial"
        if p != "no" and (key in conditional or family == "Capability"):
            p = "partial"
        preview_notes.append("+".join(signals) or "none")
        rating = [c, e, p, helptext]
        for j, grade in enumerate(rating):
            if grade != "Y":
                counts[family][hi][j] += 1
        values.append(" / ".join(rating))
    sizes[family] += 1
    notes = " · ".join(dict.fromkeys(ev))
    if len(set(preview_notes)) == 1:
        preview_notes = preview_notes[:1]
    rows.append(
        " | ".join(
            [
                family,
                hexcode,
                label,
                fields,
                *values,
                "File "
                + reference
                + (" · " + notes if notes else "")
                + " · Preview "
                + " / ".join(preview_notes),
            ]
        )
    )
assert len(registry) == 186 and all(len(runs[h]) == 186 for h in hosts)


def row(items):
    return "| " + " | ".join(map(str, items)) + " |\n"


def totals(grid):
    return [" / ".join(map(str, counts)) for counts in grid]


out = header
for family, grid in counts.items():
    out += row([family, sizes[family], *totals(grid)])
overall = [[sum(g[i][j] for g in counts.values()) for j in range(4)] for i in range(3)]
out += row(["**All**", sum(sizes.values()), *totals(overall)])
out += "\n## Registry rows\n\n| Family | Hex | Name | Operand grammar | Pages main C/E/P/H | App main C/E/P/H | App #78 C/E/P/H | Reproduction |\n|---|---|---|---|---|---|---|---|\n"
out += "".join("| " + r + " |\n" for r in rows)
matrix_file.write_text(out)
