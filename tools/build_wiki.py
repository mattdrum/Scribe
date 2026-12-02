#!/usr/bin/env python3
"""Split the SCRIBE 1.0 draft into GitHub-wiki pages under docs/wiki/.

    python tools/build_wiki.py

Pages use [[Wiki Links]]. Gallery images point at raw.githubusercontent.com
so a published wiki can render them without copying the binaries.
"""
from __future__ import annotations

import re
from pathlib import Path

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
    "Transport": [("spec/transport.md", None)],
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
    "File-Format": ["Opcodes", "Records", "Transport", "QUILL-HF"],
    "Opcodes": ["File-Format", "Maps", "Schematics", "Audio", "3D"],
    "Records": ["Maps", "File-Format"],
    "Maps": ["Records", "Libraries", "Samples-Gallery"],
    "Schematics": ["Libraries", "Opcodes", "Samples-Gallery"],
    "Audio": ["3D", "Opcodes", "Samples-Gallery"],
    "3D": ["Audio", "Opcodes"],
    "Libraries": ["Opcodes", "Schematics", "Maps"],
    "Mismatch-Policy": ["File-Format", "Security", "Getting-Started"],
    "Security": ["Mismatch-Policy", "Registry"],
    "Registry": ["File-Format", "Security"],
    "Transport": ["File-Format", "QUILL-HF", "QUILL-V"],
    "QUILL-HF": ["QUILL-V", "Transport", "Security"],
    "QUILL-V": ["QUILL-HF", "Transport"],
}


def _page(name, body):
    links = " ".join(f"[[{p}]]" for p in SEE.get(name, []))
    head = f"# {name.replace('-', ' ')}\n\nPart of the [[Home|SCRIBE 1.0 draft]]. {links}\n\n"
    return head + body.strip() + "\n"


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
- [[3D]]
- [[Libraries]]
- [[Transport]]
- [[QUILL-HF]]
- [[QUILL-V]]
- [[Mismatch-Policy]]
- [[Security]]
- [[Registry]]
- [[Samples-Gallery]]
- [[FAQ]]
- [[Glossary]]

The normative text is the SCRIBE 1.0 draft in the code repository (`spec/`). These pages are that text, split up. QUILL is a design and feasibility study, not an on-air mode.

![QSL card]({raw}/samples/gallery/qsl_card/qsl_card.png)
""".format(raw=RAW)


def _sidebar():
    names = [
        "Home", "Getting-Started", "File-Format", "Opcodes", "Records", "Maps",
        "Schematics", "Audio", "3D", "Libraries", "Transport", "QUILL-HF", "QUILL-V",
        "Mismatch-Policy", "Security", "Registry", "Samples-Gallery", "FAQ", "Glossary",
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
        (WIKI / f"{name}.md").write_text(_page(name, "\n\n".join(chunks)))
    pages = sorted(p.name for p in WIKI.glob("*.md"))
    print(f"wrote {len(pages)} wiki pages")
    for p in pages:
        print(" ", p)


if __name__ == "__main__":
    main()
