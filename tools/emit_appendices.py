#!/usr/bin/env python3
"""Write the normative appendix tables from the reference implementation.

    python tools/emit_appendices.py          # write spec/appendix-*.md
    python tools/emit_appendices.py --check  # fail if the checked-in tables drifted
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import format as F  # noqa: E402
from scribe import libs  # noqa: E402
from scribe import mapsyms  # noqa: E402
from scribe.schematic import symlib  # noqa: E402
from scribe.schematic import values as V  # noqa: E402
from scribe.stdlib import SCHEM_IDS, STDLIB_IDS  # noqa: E402


def _ops():
    lines = [
        "# Appendix A. Opcode grammar",
        "",
        "Extracted from `scribe.scribe.format.OPS` and `register_ops`. Semantics are in",
        "the core specification. A field of `!` is a length-prefixed body (`u len`, then",
        "`len` bytes) registered by maps or schematics. `PRIV_xx` is always a `bytes` value",
        "(`u n`, then `n` bytes) so any decoder can skip it.",
        "",
        "| Code | Name | Fields |",
        "|---|---|---|",
    ]
    for code, name, fields in F.OPS:
        lines.append(f"| `0x{code:02X}` | `{name}` | `{fields or '—'}` |")
    lines.append("")
    lines.append(f"{len(F.OPS)} opcodes, including the 16 private codes `0xF0`–`0xFF`.")
    lines.append("")
    return "\n".join(lines)


def _libraries():
    lines = [
        "# Appendix B. Libraries",
        "",
        "Hashes are the first 4 bytes of SHA-256 over the canonical bytes defined in",
        "`scribe.libs` (8 bytes would not fit the `h4` field; the stream header carries",
        "only the first 2). They detect a mismatch. They are not an authentication code.",
        "",
        "## B.1 Registry",
        "",
        "| id | name | version | range | in set 1 | hash4 |",
        "|---|---|---:|---|---|---|",
    ]
    # import side effects already registered 9 and 10
    for lid in sorted(libs.REGISTRY):
        name, ver, rng, _desc = libs.REGISTRY[lid]
        inset = "yes" if libs.LIBSETS.get(1, {}).get(lid) == ver else "no"
        try:
            h = libs.lib_hash(lid).hex()
        except Exception as e:
            h = f"(unavailable: {e})"
        lines.append(f"| {lid} | {name} | {ver} | {rng} | {inset} | `{h}` |")
    lines += [
        "",
        "Library 6 (STX1) is core grammar, not a member of set 1. Set 1 therefore names",
        "nine libraries: 1, 2, 3, 4, 5, 7, 8, 9 and 10.",
        "",
        "## B.2 Palette (library 3)",
        "",
        "| slot | name | R | G | B |",
        "|---:|---|---:|---:|---:|",
    ]
    for i, (name, rgb) in enumerate(zip(F.STD_COLOR_NAMES, F.STD_PALETTE)):
        lines.append(f"| {i} | {name} | {rgb[0]} | {rgb[1]} | {rgb[2]} |")
    lines += ["", "## B.3 Hershey fonts (library 1)", "", "| id | file |", "|---:|---|"]
    for i, name in enumerate(F.FONTS):
        lines.append(f"| {i} | {name} |")
    lines += ["", "## B.4 General symbols (library 2), USE ids", "", "| id | name |", "|---:|---|"]
    for name, sid in sorted(STDLIB_IDS.items(), key=lambda kv: kv[1]):
        lines.append(f"| {sid} | {name} |")
    lines += [
        "",
        "## B.5 Schematic USE symbols (library 5)",
        "",
        "Twenty-four bodies, ids 256–279. Ids 280–511 are reserved in this library.",
        "The 145-type schematic library is library 9 (Appendix C), not these USE ids.",
        "",
        "| id | name |",
        "|---:|---|",
    ]
    for name, sid in sorted(SCHEM_IDS.items(), key=lambda kv: kv[1]):
        lines.append(f"| {sid} | {name} |")
    lines += [
        "",
        "## B.6 Map symbols (library 10)",
        "",
        f"Allocated range 512–639. {len(mapsyms.SYMS)} symbols are defined, ids "
        f"{mapsyms.SYM_BASE}–{mapsyms.SYM_BASE + len(mapsyms.SYMS) - 1}. "
        "Drawing is the op list in `mapsyms.py`. The APRS column is the primary-table code.",
        "",
        "| index | id | name | APRS | GPX `<sym>` |",
        "|---:|---:|---|---|---|",
    ]
    for i, (name, aprs, gpx, _ops) in enumerate(mapsyms.SYMS):
        lines.append(f"| {i} | {mapsyms.SYM_BASE + i} | {name} | {aprs or '—'} | {gpx} |")
    lines += ["", "## B.7 Part-number table (library 9 text values)", ""]
    lines.append("Index `k` in a text value (`k > 0`) selects entry `k - 1`.")
    lines.append("")
    lines.append("| k | part |")
    lines.append("|---:|---|")
    for i, p in enumerate(V.PARTS):
        lines.append(f"| {i + 1} | {p} |")
    lines += ["", "## B.8 IC pin-name table", ""]
    lines.append("| k | name |")
    lines.append("|---:|---|")
    for i, p in enumerate(V.PINNAMES):
        lines.append(f"| {i + 1} | `{p}` |")
    lines.append("")
    catalog = json.loads((ROOT / "web/library.json").read_text())
    for library, title in [(11, "Common logos"), (12, "Radio front panels")]:
        lines += [f"## {title} (library {library})", "", "| ID | Symbol |", "| ---: | --- |"]
        for item in catalog:
            if item.get("requires", [None])[0] == library:
                lines.append(f"| {item['id']} | {item['name']} |")
        lines.append("")
    flags = json.loads((ROOT / "web/flags.json").read_text())
    lines += ["## Flags (library 13)", "", "| ID | Code | Flag |", "| ---: | --- | --- |"]
    lines.extend(f"| {item['id']} | {item['code']} | {item['name']} |" for item in flags)
    states = json.loads((ROOT / "web/state-flags.json").read_text())
    lines += ["", "## U.S. state flags (library 15)", "", "| ID | Code | Flag |", "| ---: | --- | --- |"]
    lines.extend(f"| {item['id']} | {item['code']} | {item['name']} |" for item in states)
    lines += ["", "Library 14 gradient symbol IDs are defined in §31 of the specification.", ""]
    from scribe.station import pack
    station = pack()
    lines += ["## Station symbols and project parts (library 16)", "",
              "Equipment IDs and the three existing radio front panels are specified in §31. "
              "The following short IDs are individually assigned.", "", "| ID | Symbol |", "| ---: | --- |"]
    lines.extend(f"| {sid} | {station['catalog'][sid]['name']} |"
                 for sid in sorted(station["draw"], key=int) if int(sid) < 32768)
    lines.append("")
    return "\n".join(lines)


def _schem():
    lines = [
        "# Appendix C. Schematic symbol library 9",
        "",
        f"{len(symlib.REG)} types. Pins are listed in index order. "
        "`IEC` means the type has a distinct IEC 60617 body; connectivity does not change. "
        "A type index below 128 is one varint byte.",
        "",
        "| idx | name | category | refdes | pins | IEC |",
        "|---:|---|---|---|---|---|",
    ]
    for info in symlib.REG:
        pins = " ".join(p[0] for p in info.pins())
        iec = "yes" if info.build("iec").ops != info.build("ieee").ops else ""
        lines.append(f"| {info.idx} | {info.name} | {info.cat} | {info.prefix or '—'} | {pins} | {iec} |")
    lines.append("")
    return "\n".join(lines)


FILES = {
    "appendix-opcodes.md": _ops,
    "appendix-libraries.md": _libraries,
    "appendix-schematics.md": _schem,
}


def main():
    check = "--check" in sys.argv
    outdir = ROOT / "spec"
    outdir.mkdir(exist_ok=True)
    failed = False
    for name, fn in FILES.items():
        text = fn()
        if not text.endswith("\n"):
            text += "\n"
        path = outdir / name
        if check:
            have = path.read_text() if path.exists() else ""
            if have != text:
                print(f"drift: {path}")
                failed = True
        else:
            path.write_text(text)
            print(f"wrote {path} ({text.count(chr(10))} lines)")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
