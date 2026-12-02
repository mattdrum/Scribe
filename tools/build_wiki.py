#!/usr/bin/env python3
"""Split the SCRIBE 1.0 draft into GitHub-wiki pages under docs/wiki/.

    python tools/build_wiki.py

Pages use [[Wiki Links]]. Gallery images point at raw.githubusercontent.com
so a published wiki can render them without copying the binaries.
"""
from __future__ import annotations

import re
from pathlib import Path

from hero_md import hero_markdown

ROOT = Path(__file__).resolve().parents[1]
WIKI = ROOT / "docs" / "wiki"
RAW = "https://raw.githubusercontent.com/mattdrum/Scribe/main"

# (page, list of (source, heading-prefix or None for the whole file))
# heading-prefix matches the start of a '## ' heading in that source.
PAGES = {
    "Getting-Started": [
        ("spec/scribe-1.0.md", "1. "),
        ("spec/scribe-1.0.md", "14. "),
        ("spec/scribe-1.0.md", "18. "),
    ],
    "File-Format": [
        ("spec/scribe-1.0.md", "2. "),
        ("spec/scribe-1.0.md", "3. "),
        ("spec/scribe-1.0.md", "4. "),
        ("spec/scribe-1.0.md", "11. "),
        ("spec/scribe-1.0.md", "17. "),
        ("spec/scribe-1.0.md", "20. "),
        ("spec/scribe-1.0.md", "25. "),
    ],
    "Opcodes": [
        ("spec/scribe-1.0.md", "5. "),
        ("spec/scribe-1.0.md", "7. "),
        ("spec/scribe-1.0.md", "8. "),
        ("spec/scribe-1.0.md", "9. "),
        ("spec/appendix-opcodes.md", None),
    ],
    "Records": [("spec/scribe-1.0.md", "12. ")],
    "Maps": [("spec/scribe-1.0.md", "15. ")],
    "Schematics": [
        ("spec/scribe-1.0.md", "16. "),
        ("spec/appendix-schematics.md", None),
    ],
    "Audio": [("spec/scribe-1.0.md", "10. ")],
    "3D": [("spec/scribe-1.0.md", "13. ")],
    "Libraries": [
        ("spec/scribe-1.0.md", "6. "),
        ("spec/appendix-libraries.md", None),
    ],
    "Mismatch-Policy": [
        ("spec/scribe-1.0.md", "19. "),
        ("spec/scribe-1.0.md", "23. "),
    ],
    "Security": [
        ("spec/scribe-1.0.md", "21. "),
        ("spec/scribe-1.0.md", "22. "),
    ],
    "Registry": [
        ("spec/scribe-1.0.md", "24. "),
        ("spec/scribe-1.0.md", "26. "),
        ("spec/registry.md", None),
    ],
    "Equipment-Dictionary": [("spec/scribe-1.0.md", "29. ")],
    "Lexicon": [("spec/scribe-1.0.md", "30. ")],
    "Starter-Pack": [("spec/scribe-1.0.md", "31. ")],
    "Dictionaries": [("spec/scribe-1.0.md", "32. ")],
    "Transport": [("spec/transport.md", None)],
    "References-and-Threads": [("spec/scribe-1.0.md", "28. ")],
    "QUILL-HF": [("spec/quill.md", "HF")],
    "QUILL-V": [("spec/quill.md", "V")],
}


def _sections(path: Path):
    text = path.read_text()
    parts = re.split(r"\n(?=## )", text)
    out = []
    for part in parts:
        if part.startswith("## "):
            title = part.splitlines()[0][3:].strip()
            out.append((title, part.strip() + "\n"))
        else:
            out.append((None, part.strip() + "\n"))
    return out


def _take(source, prefix):
    sections = _sections(ROOT / source)
    if prefix is None:
        body = []
        for title, text in sections:
            if title is None:
                # drop the document title; the wiki page has its own
                lines = text.splitlines()
                if lines and lines[0].startswith("# "):
                    lines = lines[1:]
                body.append("\n".join(lines).strip())
            else:
                body.append(text.strip())
        return "\n\n".join(x for x in body if x)
    kept = []
    for title, text in sections:
        if title and (title.startswith(prefix) or prefix in ("HF", "V") and _quill_keep(title, prefix)):
            kept.append(text.strip())
    if prefix in ("HF", "V"):
        return _quill_split(source, prefix)
    return "\n\n".join(kept)


def _quill_split(source, which):
    text = (ROOT / source).read_text()
    marker = "## QUILL-V:"
    if marker not in text:
        raise SystemExit("QUILL-V heading missing")
    head, tail = text.split(marker, 1)
    if which == "HF":
        lines = head.splitlines()
        if lines and lines[0].startswith("# "):
            lines = lines[1:]
        return "\n".join(lines).strip()
    return ("## QUILL-V:" + tail).strip()


def _quill_keep(title, prefix):
    return False


SEE = {
    "Getting-Started": ["File-Format", "Opcodes", "Mismatch-Policy", "Samples-Gallery"],
    "File-Format": ["Opcodes", "Records", "Transport", "References-and-Threads", "QUILL-HF"],
    "Opcodes": ["File-Format", "Maps", "Schematics", "Audio", "Animation", "3D"],
    "Records": ["Maps", "File-Format"],
    "Maps": ["Records", "Libraries", "Samples-Gallery"],
    "Schematics": ["Libraries", "Opcodes", "Samples-Gallery"],
    "Audio": ["Animation", "3D", "Opcodes", "Samples-Gallery"],
    "Animation": ["3D", "Audio", "Opcodes", "Samples-Gallery"],
    "3D": ["Animation", "Audio", "Opcodes", "Samples-Gallery"],
    "Libraries": ["Opcodes", "Schematics", "Maps"],
    "Mismatch-Policy": ["File-Format", "Security", "Getting-Started", "References-and-Threads"],
    "Security": ["Mismatch-Policy", "Registry"],
    "Registry": ["File-Format", "Security"],
    "Equipment-Dictionary": ["Lexicon", "3D", "Mismatch-Policy", "Registry", "Samples-Gallery"],
    "Starter-Pack": ["Equipment-Dictionary", "Lexicon", "Maps", "Mismatch-Policy", "Registry", "Samples-Gallery"],
    "Lexicon": ["Equipment-Dictionary", "Dictionaries", "Starter-Pack", "Maps", "Mismatch-Policy", "Registry", "Samples-Gallery"],
    "Dictionaries": ["Lexicon", "Equipment-Dictionary", "Starter-Pack", "Maps", "Registry", "Samples-Gallery"],
    "Transport": ["File-Format", "References-and-Threads", "QUILL-HF", "QUILL-V"],
    "References-and-Threads": ["Transport", "File-Format", "Mismatch-Policy", "Samples-Gallery"],
    "QUILL-HF": ["QUILL-V", "Transport", "Security"],
    "QUILL-V": ["QUILL-HF", "Transport"],
}


def _equip_examples():
    """Wiki block for the equipment dictionary: sample pictures, the byte-savings table, where the data lives."""
    g = RAW + "/samples/gallery"
    sav = (ROOT / "spec/equipment/SAVINGS.md").read_text().split("\n", 2)[2].strip()
    stats = (ROOT / "spec/equipment/STATS.md").read_text()
    total = re.search(r"\| \*\*total\*\* \| \| \*\*(\d+)\*\*", stats).group(1)
    return "\n".join([
        "### Examples", "",
        "The equipment on these cards is illustrative. The names and specifications are not in the files: each line is a "
        "dictionary code plus a few attributes, and the viewer expands it from its own copy.", "",
        f"![station_card]({g}/station_card/station_card.png)", "",
        "**station_card**: a station card with a 15-item equipment list (an `x` chunk, ext 65) beside a QSO table.", "",
        f"![fieldday_setup]({g}/fieldday_setup/fieldday_setup.png)", "",
        "**fieldday_setup**: three stations, each its own list with a title and a layout box.", "",
        f"![model_tower_equip]({g}/model_tower_equip/model_tower_equip.png)", "",
        "**model_tower_equip**: the dimensioned ROHN 25G tower. Its `Model` row is PARAM key 26, a dictionary code that the viewer prints as the entry name.", "",
        "### Byte savings", "", sav, "",
        "### The data", "",
        f"The dictionary has {total} entries in 13 categories (about 835 of them rigs). Files, in the repository under `spec/equipment/`: "
        "`equipment-dict-v1.json` (the bundle for editors and viewers), `equipment-dict-v1.sbeq` (compact binary), the `*.csv` sources, "
        "`SOURCES.md`, `STATS.md`, `SAVINGS.md`, `VECTORS.md` and `vectors.json`. "
        "The reference API is `scribe/scribe/equip.py`: `load()`, `Dictionary.find / search / best`, `suggest()`, `encode / decode`, "
        "`chunk / from_chunk`, `lines()`, `to_binary / from_binary`.", ""])


def _lexicon_examples():
    """Wiki block for lexicon text: the two samples, the savings table, where the tables live."""
    g = RAW + "/samples/gallery"
    sav = (ROOT / "spec/lexicon/SAVINGS.md").read_text().split("\n", 2)[2].strip().replace("## Gallery", "#### Gallery")
    return "\n".join([
        "### Examples", "",
        f"![pota_spot]({g}/pota_spot/pota_spot.png)", "",
        "**pota_spot**: a park pin on a map plus a spot line. `US-2942` is a 5-byte structured reference (no park table is "
        "sent or bundled); `FT8`, `TNX`, `ES`, `73` and the park-name words are terms; the encoder kept the lexicon form "
        "because it was smaller than plain text.", "",
        f"![holiday_qsl]({g}/holiday_qsl/holiday_qsl.png)", "",
        "**holiday_qsl**: a holiday QSL greeting. `73 and Merry Christmas` and `Happy New Year` are single terms; the year "
        "and the call are ordinary text in the greeting's slots.", "",
        "### Byte savings", "", sav, "",
        "### The data", "",
        "In the repository under `spec/lexicon/`: `lexicon-v1.json` (terms, names, holidays, fields), `terms.csv`, "
        "`given_names.csv`, `surnames.csv`, `holidays.csv`, `SOURCES.md` (ITU, ARRL, SSA, Census, OPM and the rest), "
        "`STATS.md`, `SAVINGS.md` and `POTA.md` (why the park list is not bundled). The reference API is "
        "`scribe/scribe/lexicon.py` (`code_text`, `place`, `smallest`, `render`, `holiday_date`, `greeting_text`) and the "
        "shared suggest-or-replace policy `scribe/scribe/matcher.py`.", ""])


def _starter_examples():
    """Wiki block for the starter pack: contact sheets, the template x theme matrix, byte costs, how to use it."""
    g = RAW + "/samples/starter"
    costs = (ROOT / "spec/starter/COSTS.md").read_text()
    per_theme = costs.split("## Cost per theme", 1)[1].split("## Overrides", 1)[0].strip().split("\n", 2)[2]
    return "\n".join([
        "### Every template", "",
        "One picture per template, default theme, with the bytes of the filled-in card and of the by-reference form "
        "(example data: K4MBD, Matthew, Chuckey TN, EM86pe, and illustrative contacts).", "",
        f"![contact sheet]({g}/contact_sheet.png)", "",
        "### Every theme", "",
        f"![themes]({g}/themes_sheet.png)", "",
        "### Every template with every theme", "",
        "26 templates x 14 themes = 364 ready combinations; the same cards, one theme per column.", "",
        f"![matrix, landscape templates]({g}/matrix_landscape.png)", "",
        f"![matrix, portrait templates]({g}/matrix_portrait.png)", "",
        "### Drop-in blocks", "",
        "The building blocks the templates are made of. Each is available through `scribe.blocks.place(...)` and as a "
        "`.sbrd` + `.png` under `samples/starter/blocks/`.", "",
        f"![blocks]({g}/blocks_sheet.png)", "",
        f"![block variants]({g}/block_variants_sheet.png)", "",
        "### Byte cost per theme", "",
        "Average over all templates, same data. By reference, a theme costs 0 or 1 byte.", "", per_theme, "",
        "### Using it", "",
        "```python",
        "from scribe import templates, blocks",
        "templates.list()                                   # id, key, family, size, slots, example data",
        "doc = templates.fill('pota-l', theme='nautical', accent='#00a86b',",
        "                     call='K4MBD', name='Matthew', grid='EM86pe',",
        "                     their_call='W1AW', park_ref='K-4571')   # plain SCRIBE, any receiver draws it",
        "ref = templates.fill_ref('pota-l', theme='nautical', ...)   # by reference; needs the pack at the receiver",
        "blocks.place(builder, 'qso_table', 20, 200, 600, 100, theme='dark', qsos=[...])",
        "```", "",
        "`python -m scribe.templates list|themes|blocks|fill KEY out.sbrd --theme N --ref slot=value ...` does the same from the "
        "command line. The editor palette is `spec/starter/starter-pack-v1.json`.", "",
        "### The data", "",
        "In the repository under `spec/starter/`: `starter-pack-v1.json` (manifest), `starter-pack-v1.sbtp` (compiled templates), "
        "`COSTS.md`, `costs.json`, `vectors.json`. Rebuilt and checked by `tools/build_starter.py` (`--check` in the test suite). "
        "Code: `scribe/scribe/{slots,themes,blocks,templates,tplref}.py`.", ""])
def _dict_examples():
    """Wiki block for the SPEC 32 dictionaries: the form, map and phrase-book samples, savings, update summary."""
    g = RAW + "/samples/gallery"
    sav = (ROOT / "spec/dictionaries/SAVINGS.md").read_text().split("\n", 2)[2].strip().replace("## ", "#### ")
    readme = (ROOT / "spec/dictionaries/README.md").read_text()
    viewer = readme[readme.index("**Viewer summary.**"):readme.index("## Relation")].strip()
    return "\n".join([
        "### Examples", "",
        f"![ics213_form]({g}/ics213_form/ics213_form.png)", "",
        "**ics213_form**: the gallery's ICS-213 sent as a form record (ext 68): 258 B against 709 B for the drawn "
        "[ics213](" + g + "/ics213/ics213.png). Only the ten filled fields travel; date and time are typed, the message "
        "text uses the phrase book; the viewer draws the form from its forms dictionary.", "",
        f"![skywarn_report]({g}/skywarn_report/skywarn_report.png)", "",
        "**skywarn_report**: a SKYWARN spotter report on a map with NWS zone TNZ042 (Northwest Greene). The zone and county "
        "are places-dictionary codes, the event and hail size are enums from the weather dictionary.", "",
        f"![welfare_message]({g}/welfare_message/welfare_message.png)", "",
        "**welfare_message**: an ARRL radiogram, precedence WELFARE. Its 181-character text is four phrase-book entries "
        "(Safe and Well, ARL FOUR, ARL SIX and a shelter phrase with a slot): 29 bytes.", "",
        "### Byte savings", "", sav, "",
        "### Updates (viewer summary)", "", viewer, "",
        "### The data", "",
        "Under `spec/`: `dictionaries/` (`manifest.json`, `README.md`, `SAVINGS.md`), `places/`, `forms/`, `weather/` and "
        "`phrases/`, each with its CSV sources, the `*-v1.json` bundle and `SOURCES.md`. Builders: `tools/build_places.py`, "
        "`build_forms.py`, `build_weather.py`, `build_phrases.py`, `build_manifest.py`, `dict_savings.py`. Reference API: "
        "`scribe/scribe/dicts.py` (registry, loaders), `forms.py` (ext 68), `dictupdate.py` (update client), and the "
        "lexicon subs in `lexicon.py`.", ""])


def _gallery_blurbs():
    """sample name -> (blurb, sbrd bytes), read from the gallery README table."""
    out = {}
    for line in (ROOT / "samples/gallery/README.md").read_text().splitlines():
        m = re.match(r"\| !\[\]\([^)]*\) \[(\w+)\]\([^)]*\) \| (\d+) \|.*\| ([^|]*) \|$", line)
        if m:
            out[m.group(1)] = (m.group(3).strip(), m.group(2))
    return out


def _examples(gifs=(), audios=(), columns=2):
    """Embedded previews for a feature page. GIFs animate in a wiki; audio is a piano-roll
    image that links to the MP3, because wiki markdown cannot play <video> or <audio>."""
    info = _gallery_blurbs()
    g = RAW + "/samples/gallery"
    lines = []
    if gifs:
        lines += ["### Examples (looping GIFs)", "",
                  "Rendered frame by frame by the SCRIBE renderer from the `.sbrd` files in the [[Samples-Gallery]].", ""]
        lines += ["| " + " | ".join([""] * columns) + " |", "|" + "---|" * columns]
        cells = []
        for n in gifs:
            blurb, size = info[n]
            cells.append(f"![{n}]({g}/{n}/{n}.gif)<br>**{n}**: {blurb} ({size} B)")
        for i in range(0, len(cells), columns):
            row = cells[i:i + columns]
            row += [""] * (columns - len(row))
            lines.append("| " + " | ".join(row) + " |")
        lines.append("")
    if audios:
        lines += ["### Listen (click a picture to play the MP3)", "",
                  "The receiver synthesizes these from a few bytes of notes. The MP3 is what the reference synthesizer produces.", ""]
        for n in audios:
            blurb, size = info[n]
            mid = f" · [MIDI]({g}/{n}/{n}.mid)" if (ROOT / f"samples/gallery/{n}/{n}.mid").exists() else ""
            lines += [f"[![{n}]({g}/{n}/{n}_roll.png)]({g}/{n}/{n}.mp3)", "",
                      f"**{n}**: {blurb} ({size} B). [Play MP3]({g}/{n}/{n}.mp3){mid}", ""]
    return "\n".join(lines)


def _dims_examples():
    """Dimensioned models: the rotating 3D view next to the drafting-style drawing view."""
    g = RAW + "/samples/gallery"
    titles = {
        "model_yagi": "DK7ZB 3-element 2 m Yagi",
        "model_tower": "ROHN 25G tower, four 10 ft sections",
        "model_ground_plane": "2 m quarter-wave ground plane",
    }
    lines = ["### Dimensioned models (real designs)", "",
             "The dimension lines are drawn by the receiver from `XOP 64`, in the GIF and in the orthographic drawing view. "
             "Byte counts are the whole `.sbrd` file. Sources and calculations: "
             f"[DIMENSIONS.md]({RAW}/samples/gallery/DIMENSIONS.md).", "",
             "| 3D, rotating | Drawing view |", "|---|---|"]
    for n, t in titles.items():
        a = (ROOT / f"samples/gallery/{n}/{n}.sbrd").stat().st_size
        d = (ROOT / f"samples/gallery/{n}/{n}_drawing.sbrd").stat().st_size
        lines.append(f"| ![{n}]({g}/{n}/{n}.gif)<br>**{n}**: {t}. {a} B | "
                     f"![{n}_drawing]({g}/{n}/{n}_drawing.png)<br>**{n}_drawing**: {d} B |")
    lines.append("")
    return "\n".join(lines)


EXAMPLES = {
    "Audio": dict(audios=("audio_jingle", "audio_cw", "song_sync"), gifs=("song_sync",)),
    "3D": dict(gifs=("model_tree", "model_satellite", "model_house")),
}

ANIMATION_BODY = """\
## Animation (A chunk, ancillary)

An `A` chunk holds a **timeline** and **tracks**. Nothing is rendered ahead of time and no
frames are sent: the receiver evaluates every track at the current time `t` and redraws. A
3-second animation is 408 bytes in SCRIBE, against 52,478 bytes as animated WebP.

| hex | op | args | meaning |
|---|---|---|---|
| 80 | OBJ | u id, P pivot | starts an animatable object (wrap it in PUSH/POP) |
| 81 | OBJ_END | | |
| 82 | TIMELINE | u duration (10 ms ticks), b fps, b loop | |
| 83 | TRACK | u obj, b prop, b ease, u n, n x (u dt ticks, s dvalue) | keys are delta-coded |

Properties: 0 tx, 1 ty (grid units); 2 rotation (1/1024 turn); 3 scale (1/256); 4 opacity
(0-255); 5 visible (0/1); 6, 7, 8 rx, ry, rz of the 3D content inside the object (see [[3D]]).
Ease: 0 linear, 1 step (hold), 2 smoothstep. The object's transform at time `t` is
`T(pivot + (tx,ty)) . R(rot) . S(scale) . T(-pivot)`. Before the first key a property holds
the first value; after the last key it holds the last value.

**Cycle flag.** If bit 7 of the ease byte is set, the track repeats after its last key with
period `t_last - t_first`. A spinning model or a radar sweep is two keys. Sequences (slides,
blinking, reveals) are `visible` tracks with step ease. An audio clip can start on a key of a
track (`START_KEY`, see [[Audio]]), which is how a picture is synced to a note.

### Examples (looping GIFs)

A GIF is how a wiki shows motion. The radar and
the models loop forever (cycle flag); the progress marks and the synced call sign run once
and hold on the last frame.

{examples}
"""


def _page(name, body):
    links = " ".join(f"[[{p}]]" for p in SEE.get(name, []))
    head = f"# {name.replace('-', ' ')}\n\nPart of the [[Home|SCRIBE 1.0 draft]]. {links}\n\n"
    return head + body.strip() + "\n"


def _refs_samples(level="##"):
    """The samples/refs README as wiki markdown: relative links become raw URLs; its title is dropped."""
    text = (ROOT / "samples/refs/README.md").read_text()
    lines = text.splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    text = "\n".join(lines).strip()
    text = text.replace("](", f"]({RAW}/samples/refs/")
    text = text.replace(f"]({RAW}/samples/refs/http", "](http")
    if level != "##":
        text = text.replace("\n## ", "\n" + level + " ")
    return text


MISMATCH_EXTRA = """\
### Capability bits: the position decides the class

An unknown capability bit is **ignorable** when it is one of bits 14 to 29 and **must-understand** from bit 30. The first v1 decoders treated every bit they did not know as must-understand, so a sender that set an ignorable bit for a feature added later would be rejected by them under policy `reject`. The class is now readable from the bit's position, and the encoder leaves the *advisory* bits (8192 dimensions, 16384 refs) unset by default. A gateway can remove them from an old file with `set_caps`. See the File-Format page, section 3.1.1.

A reference to a message the receiver does not hold is the same kind of mismatch: the message is drawn on its own, with an "original not received" notice. See [[References-and-Threads]].
"""


def _gallery():
    readme = (ROOT / "samples/gallery/README.md").read_text()
    # point images at raw URLs so the wiki host can fetch them
    readme = readme.replace("](", f"]({RAW}/samples/gallery/")
    readme = readme.replace(f"]({RAW}/samples/gallery/http", "](http")
    readme = re.sub(r"!\[\]\(([^)]+)\)", lambda m: f"![]({m.group(1)})", readme)
    # relative links like (qsl_card/qsl_card.png) became raw; good.
    # The table's [name](name/name.png) also got the prefix. Good.
    body = (
        "Each sample is reproduced from `samples/gallery/build.py`. "
        "QSL cards use K4MBD, Matthew, Chuckey, Tennessee, EM86.\n\n"
        + readme
        + "\n\n## References, threads and store-and-forward\n\n"
        + _refs_samples("###").split("\n", 2)[2].lstrip()
    )
    return _page("Samples-Gallery", body)


def _home():
    return """\
# SCRIBE

**Symbolic Compact Radio Instruction-Based Exchange**, draft 1.0.

Like stage 0 for the Starship: most of the complexity is on the ground. The receiver already holds the fonts, the symbols, the dictionary, the renderer and the synthesizer. The payload is the instructions.

A receiver that lacks a library, a dictionary, a map layer or a newer grammar still draws what it can, says what it could not, and suggests an upgrade.

- [[Getting-Started]]
- [[File-Format]]
- [[Opcodes]]
- [[Records]]
- [[Maps]]
- [[Schematics]]
- [[Audio]]
- [[Animation]]
- [[3D]]
- [[Libraries]]
- [[Equipment-Dictionary]]
- [[Lexicon]]
- [[Starter-Pack]]
- [[Transport]]
- [[References-and-Threads]]
- [[QUILL-HF]]
- [[QUILL-V]]
- [[Mismatch-Policy]]
- [[Security]]
- [[Registry]]
- [[Samples-Gallery]]
- [[FAQ]]
- [[Glossary]]

The normative text is the SCRIBE 1.0 draft in the code repository (`spec/`). These pages are that text, split up. QUILL is a design and feasibility study, not an on-air mode.

{hero}
## Imagery credits

The aerial imagery under the hero map and in the gallery maps comes from the receiver's own basemap, not from the SCRIBE bytes
(USDA, USGS The National Map, public domain). Full credits are on the [[Maps]] page.
""".format(raw=RAW, hero=hero_markdown(RAW + "/"))


def _sidebar():
    names = [
        "Home", "Getting-Started", "File-Format", "Opcodes", "Records", "Maps",
        "Schematics", "Audio", "Animation", "3D", "Libraries", "Equipment-Dictionary", "Lexicon", "Dictionaries", "Starter-Pack", "Transport", "References-and-Threads", "QUILL-HF",
        "QUILL-V", "Mismatch-Policy", "Security", "Registry", "Samples-Gallery", "FAQ", "Glossary",
    ]
    return "\n".join(f"[[{n}]]" for n in names) + "\n"


def _footer():
    return "SCRIBE 1.0 draft. Open specification. The reference decoder prints a disassembly of any stream.\n"


def _faq():
    return _page("FAQ", """\
**What is a .sbrd file?**
A file-form SCRIBE stream: eight magic bytes, then the same bytes that would go over the air. See [[File-Format]].

**Why is a QSL card a few hundred bytes?**
The receiver already has the font, the palette and the symbol library. The file only says which operators to run. See [[Getting-Started]] and [[Samples-Gallery]].

**What if my receiver is older than the file?**
It draws what it understands, names the mismatch, and suggests an upgrade. It does not refuse the message because a library or the core version is newer. See [[Mismatch-Policy]].

**Does QUILL exist as a modem?**
No. [[QUILL-HF]] and [[QUILL-V]] are a design and a feasibility study. SCRIBE messages can ride any digital mode that carries bytes, or the [[Transport]] framing on a packet link.

**Can I send music?**
The audio operators can describe a tune, and the receiver synthesizes it. On an amateur frequency the service rules on music still apply. See [[Security]].

**Can a message answer, mark up or correct an earlier one?**
Yes, with one optional `p` chunk that names the earlier message by a short hash. A reply that names its parent costs 9 bytes, and a receiver that lacks the parent draws the message on its own and says so. See [[References-and-Threads]].

**Where are the test vectors?**
`spec/vectors/VECTORS.md` in the repository, regenerated by `spec/vectors/build_vectors.py`. See [[Registry]].
""")


def _glossary():
    return _page("Glossary", """\
**Chunk.** A typed frame: type byte, length, payload, CRC-16. A bad CRC drops that frame only.

**File form.** The stream with the eight-byte magic `89 53 43 52 42 0D 0A 1A` in front. Extension `.sbrd`.

**Stream form.** The on-air bytes. Version byte, capability varint, library-set varint, then chunks. No magic.

**Paint.** 0 means none. Otherwise the palette slot is one less than the paint number.

**Pen.** The last point an operator used. The next point is a delta from it.

**Profile.** viewer-minimal, full, mesh, or QR. A claim about what an implementation supports. See [[Getting-Started]].

**PARTS.** The packet transport: one-byte overhead for a message that fits, Reed-Solomon for one that does not. See [[Transport]].

**Message ID.** The first 4 to 8 bytes of a SHA-256 over a message's canonical bytes. Computed by the receiver, never sent for the message itself. See [[References-and-Threads]].

**REF chunk.** The ancillary `p` chunk that names an earlier message and says how: reply, quote, annotate, supersede, ack, forward or root. See [[References-and-Threads]].

**QUILL.** Quiet Universal Instruction Link Layer. A companion weak-signal design. Not built. See [[QUILL-HF]] and [[QUILL-V]].

**STX1.** The short-text coder (library 6). Printable ASCII and newline. Anything else is raw UTF-8.

**Must-understand.** An upper-case chunk, or a capability bit marked that way. A same-version decoder that lacks it rejects, unless it is in best-effort mode.

**Ignorable.** A lower-case chunk, or an ignorable capability. Skip it and say so when a person would care.
""")


def main():
    if WIKI.exists():
        for p in WIKI.glob("*.md"):
            p.unlink()
    WIKI.mkdir(parents=True, exist_ok=True)
    (WIKI / "Home.md").write_text(_home())
    (WIKI / "_Sidebar.md").write_text(_sidebar())
    (WIKI / "_Footer.md").write_text(_footer())
    (WIKI / "FAQ.md").write_text(_faq())
    (WIKI / "Glossary.md").write_text(_glossary())
    (WIKI / "Samples-Gallery.md").write_text(_gallery())
    for name, specs in PAGES.items():
        chunks = []
        for source, prefix in specs:
            got = _take(source, prefix)
            if not got.strip():
                raise SystemExit(f"empty section {source} {prefix} for {name}")
            chunks.append(got.strip())
        if name in EXAMPLES:
            chunks.append(_examples(**EXAMPLES[name]).strip())
        if name == "3D":
            chunks.append(_dims_examples().strip())
        if name == "Equipment-Dictionary":
            chunks.append(_equip_examples().strip())
        if name == "Lexicon":
            chunks.append(_lexicon_examples().strip())
        if name == "Starter-Pack":
            chunks.append(_starter_examples().strip())
        if name == "Dictionaries":
            chunks.append(_dict_examples().strip())
        if name == "References-and-Threads":
            chunks.append("## Samples\n\n" + _refs_samples("###").split("\n", 2)[2].lstrip())
        if name == "Mismatch-Policy":
            chunks.append(MISMATCH_EXTRA.strip())
        if name == "Maps":
            chunks.append((ROOT / "samples/gallery/CREDITS.md").read_text().strip())
        (WIKI / f"{name}.md").write_text(_page(name, "\n\n".join(chunks)))
    ex = _examples(gifs=("anim_radar", "anim_progress", "song_sync", "model_tree"), columns=2)
    ex = ex.split("\n", 3)[3] if ex.startswith("###") else ex
    (WIKI / "Animation.md").write_text(_page("Animation", ANIMATION_BODY.replace("{examples}", ex.strip())))
    pages = sorted(p.name for p in WIKI.glob("*.md"))
    print(f"wrote {len(pages)} wiki pages")
    for p in pages:
        print(" ", p)


if __name__ == "__main__":
    main()
