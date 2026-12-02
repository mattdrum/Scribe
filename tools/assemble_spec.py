#!/usr/bin/env python3
"""Build spec/scribe-1.0.md from SPEC.md plus spec/addenda.md.

The prototype SPEC.md remains in scribe/SPEC.md. A few sentences there disagree
with the encoder; the replacements below follow the code. Re-run after editing
either source:

    python tools/assemble_spec.py
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REPLACEMENTS = [
    (
        "# SCRIBE: Symbolic Compact Radio Instruction-Based Exchange, core version 1 (draft)",
        "# SCRIBE 1.0 draft — Part 1: core grammar",
    ),
    (
        "**Status:** prototype draft, December 2026. This is an open, fully documented encoding,",
        "**Status:** SCRIBE 1.0 draft, December 2026. The keywords MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are used as in RFC 2119 and RFC 8174, and they apply only when capitalised. This is an open, fully documented encoding,",
    ),
    (
        "Symbol id ranges: 0-127 user (S chunk), 128-255 lib 2, 256-511 lib 5, 512-4095 future\n"
        "registered libraries, ≥4096 private.",
        "Symbol id ranges: 0–127 user (S chunk), 128–255 library 2, 256–511 library 5 "
        "(24 symbols defined, ids 256–279; 280–511 reserved), 512–639 library 10 "
        "(49 symbols defined, ids 512–560), 640–4095 future registered libraries, ≥4096 private.",
    ),
    (
        "| 10 | map symbols v1 | 512-767 (49 used) | yes | as 2; an unknown id draws a labelled box. APRS primary-table codes and GPX symbol names are part of the library (§15.4) |",
        "| 10 | map symbols v1 | 512–639 (49 used, ids 512–560) | yes | as 2; an unknown id draws a labelled box. APRS primary-table codes and GPX symbol names are part of the library (§15.4) |",
    ),
    (
        "| opcode in 0xE0-0xEF in a **v1** stream | stream invalid → reject |",
        "| opcode not defined in v1, including 0xE0–0xEF, in a **v1** stream | that chunk's parse stops. Chunks already accepted are kept. The reference decoder does not raise `ScribeReject` and does not record the \"Skipped\" notice (that notice is only for a newer core). A report list receives an error. A strict profile MAY fail the whole stream. |",
    ),
    (
        "s ox  s oy          origin (canvas units), SHOULD be the top-left of the drawing\n"
        "u step              canvas units per grid step\n"
        "u w   u h           extent in grid steps (the placeholder box of a receiver without SCHEM; 0 = unknown)\n"
        "b flags             0 IEC | 1 RKM values (4k7) | 2 hop crossings | 3 hide refdes\n"
        "                    | 4 hide values | 5 extension list | 6 nets | 7 wires",
        "s ox  s oy          origin (canvas units), SHOULD be the top-left of the drawing\n"
        "u step              canvas units per grid step\n"
        "b flags             0 IEC | 1 RKM values (4k7) | 2 hop crossings | 3 hide refdes\n"
        "                    | 4 hide values | 5 extension list | 6 nets | 7 wires\n"
        "u w   u h           extent in grid steps (the placeholder box of a receiver without SCHEM; 0 = unknown)",
    ),
    (
        "box of `w × step` by `h × step` canvas units at `(ox, oy)` labelled \"schematic (needs a newer\n"
        "   decoder)\"; otherwise it draws nothing there.",
        "box of `w × step` by `h × step` canvas units at `(ox, oy)`, dashed, labelled on three lines\n"
        "   \"SCHEMATIC\", \"needs SCRIBE schematic support\", \"upgrade this receiver\"; otherwise it draws nothing there.",
    ),
    (
        "49 symbols in a ±16 box, pin tip or centre at the origin, ids 512-560.",
        "49 symbols in a ±16 box, pin tip or centre at the origin, ids 512–560. "
        "The library's allocated range is 512–639.",
    ),
]


HEADER = """\
<!--
SCRIBE 1.0 draft, Part 1 of 3. Normative, December 2026.
The reference implementation in scribe/scribe/ is the tie-breaker if this text
and the code disagree. Appendices A–C are generated from that code.
Part 2: spec/transport.md. Part 3: spec/quill.md (design and feasibility).
-->

"""

NOTE_Q = (
    "**`q` is not in the core chunk table.** `CHUNK_TYPES` does not list it. "
    "A core decoder therefore treats `q` as an unknown lower-case chunk and skips it, "
    "which is what section 17 relies on. The QR profile (`scribe/qr.py`) parses "
    "`u index`, `u total`, and a big-endian uint16 set id itself.\n\n"
)


def main():
    text = (ROOT / "scribe" / "SPEC.md").read_text()
    text = "".join(line for line in text.splitlines(True) if "PROTOTYPE:" not in line)
    for old, new in REPLACEMENTS:
        if old not in text:
            raise SystemExit(f"pattern missing:\n{old[:120]}")
        text = text.replace(old, new, 1)
    needle = "**Chunk class by letter case**"
    if needle not in text:
        raise SystemExit("chunk-class sentence missing")
    text = text.replace(needle, NOTE_Q + needle, 1)
    addenda = (ROOT / "spec" / "addenda.md").read_text()
    out = HEADER + text
    if not out.endswith("\n"):
        out += "\n"
    out += "\n" + addenda
    if not out.endswith("\n"):
        out += "\n"
    dest = ROOT / "spec" / "scribe-1.0.md"
    dest.write_text(out)
    print(f"wrote {dest} ({out.count(chr(10))} lines)")


if __name__ == "__main__":
    main()
