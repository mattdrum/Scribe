#!/usr/bin/env python3
"""Convert the tracked assembly listings (*.asm, *.scribe-asm) to match their converted cards.

Run from the repository root after migrate.py --in-place. A listing sits next to the card it describes.
- A listing that is an exact disassembly of the alpha card is replaced by the disassembly of the converted card.
- A hand-annotated listing keeps its comments: the .scribe header gains grammar 2, the H chunk becomes the
  header .canvas, and each .chunk line records the compression mode the converted card carries.
Every result is checked: assembling it must give back the converted card byte for byte.
"""
import ast
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import asm, format as F  # noqa: E402

BASE = sys.argv[1] if len(sys.argv) > 1 else "HEAD~1"      # the revision that still holds the alpha cards
# Listings with no card of their own, or whose card is a repacked derivative: converted, then only checked to assemble.
NO_CARD = {"scribe/samples/p2/qsl.scribe-asm", "docs/media/readme-v2/front-art/showcase.scribe-asm"}
HEADER = re.compile(r"^\.scribe (\{.*?\})(\s*;.*)?$")
CHUNK = re.compile(r"^\.chunk (\w) (\{.*\})(.*)$")


def move_header_meta(line):
    """META keys that 0.2 carries in the message header (TITLE, AUTHOR, CREATED) leave the record."""
    m = re.match(r"^META (\[.*\])(\s*;.*)?$", line)
    if not m:
        return line
    kept = [kv for kv in ast.literal_eval(m[1]) if kv[0] not in ("TITLE", "AUTHOR", "CREATED")]
    return ("META " + repr(kept) + (m[2] or "")) if kept else None


def transform(text, cmodes, msg=None):
    out, in_canvas, chunk_index = [], False, 0
    for line in text.splitlines():
        m = HEADER.match(line)
        if m:
            head = ast.literal_eval(m[1])
            head["version"], head["grammar"] = 2, 2
            order = ["version", "grammar"] + [k for k in head if k not in ("version", "grammar")]
            out.append(".scribe {" + ", ".join(f"{k!r}: {head[k]!r}" for k in order) + "}" + (m[2] or ""))
            if msg:
                out.append(f".msg {msg!r}")
            continue
        m = CHUNK.match(line)
        if m:
            fields = ast.literal_eval(m[2])
            if m[1] == "H":
                out.append(f".canvas {fields['w']} {fields['h']} {fields['bg']}")
                in_canvas = True
                continue
            in_canvas = False
            cmode = cmodes[chunk_index] if chunk_index < len(cmodes) else 0
            chunk_index += 1
            fields.pop("cmode", None)
            if cmode:
                fields["cmode"] = cmode
            out.append(f".chunk {m[1]} " + "{" + ", ".join(f"{k!r}: {v!r}" for k, v in fields.items()) + "}" + m[3])
            continue
        if line.startswith("META "):
            line = move_header_meta(line)
            if line is None:
                continue
        out.append(("  " + line) if in_canvas and line.strip() else line)
    return "\n".join(out) + "\n"


def main():
    listings = subprocess.check_output(["git", "ls-files", "*.asm", "*.scribe-asm"], cwd=ROOT, text=True).split()
    pure = hand = 0
    bad = []
    for name in listings:
        path = ROOT / name
        card = ROOT / Path(name).with_suffix(".sbrd")
        if any(line.startswith(".scribe ") and "'grammar': 2" in line for line in path.read_text().splitlines()[:3]):
            continue        # already a 0.2 listing
        if name in NO_CARD:
            new = transform(path.read_text(), [], None)
            try:
                F.decode(asm.assemble(new))
            except Exception as error:
                bad.append((name, f"{type(error).__name__}: {error}"))
                continue
            path.write_text(new)
            hand += 1
            continue
        if not card.exists():
            bad.append((name, "no card next to the listing"))
            continue
        wire = card.read_bytes()
        decoded = F.decode(wire)
        if getattr(decoded, "grammar", None) != 2:
            bad.append((name, "card is not converted"))
            continue
        old = subprocess.run(["git", "show", f"{BASE}:{card.relative_to(ROOT)}"], cwd=ROOT, capture_output=True).stdout
        text = path.read_text()
        if old and getattr(F.decode(old), "grammar", None) != 2 and asm.disassemble(old) == text:
            new, pure = asm.disassemble(wire), pure + 1
        else:
            new, hand = transform(text, [c.cmode for c in decoded], getattr(decoded, "msg", None)), hand + 1
        try:
            same = asm.assemble(new) == wire
        except Exception as error:      # reported below
            same, new = False, f"{type(error).__name__}: {error}"
        if not same:
            bad.append((name, new if new.startswith(("Syntax", "Value", "Key")) else "assembling the listing differs from the card"))
            continue
        path.write_text(new)
    print(f"{pure} listings regenerated from their cards, {hand} annotated listings converted")
    for name, why in bad:
        print("NOT CONVERTED", name, why)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

