"""Build edition-specific v1 verse tables from the pinned eBible.org VPL archives.

Run with the paths to eng-kjv_vpl.zip and engwebp_vpl.zip, respectively.
"""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
EDITIONS = (
    (9, "kjv", "eng-kjv", "0017af3b36d1d95b413f2f2092370562f0aea0b7b488585493bb8f94c78d06bc"),
    (10, "web", "engwebp", "8970a1482027f9417305ed3a4ff5166548fb36ad2dcdad29c041de294c3ac506"),
)
NAMES = dict(line.split(" ", 1) for line in """GEN Genesis
EXO Exodus
LEV Leviticus
NUM Numbers
DEU Deuteronomy
JOS Joshua
JDG Judges
RUT Ruth
1SA 1 Samuel
2SA 2 Samuel
1KI 1 Kings
2KI 2 Kings
1CH 1 Chronicles
2CH 2 Chronicles
EZR Ezra
NEH Nehemiah
EST Esther
JOB Job
PSA Psalms
PRO Proverbs
ECC Ecclesiastes
SNG Song of Solomon
ISA Isaiah
JER Jeremiah
LAM Lamentations
EZK Ezekiel
DAN Daniel
HOS Hosea
JOL Joel
AMO Amos
OBA Obadiah
JON Jonah
MIC Micah
NAM Nahum
HAB Habakkuk
ZEP Zephaniah
HAG Haggai
ZEC Zechariah
MAL Malachi
TOB Tobit
JDT Judith
ESG Greek Esther
WIS Wisdom
SIR Sirach
BAR Baruch
S3Y Song of the Three
SUS Susanna
BEL Bel and the Dragon
1MA 1 Maccabees
2MA 2 Maccabees
1ES 1 Esdras
MAN Prayer of Manasseh
2ES 2 Esdras
MAT Matthew
MRK Mark
LUK Luke
JHN John
ACT Acts
ROM Romans
1CO 1 Corinthians
2CO 2 Corinthians
GAL Galatians
EPH Ephesians
PHP Philippians
COL Colossians
1TH 1 Thessalonians
2TH 2 Thessalonians
1TI 1 Timothy
2TI 2 Timothy
TIT Titus
PHM Philemon
HEB Hebrews
JAS James
1PE 1 Peter
2PE 2 Peter
1JN 1 John
2JN 2 John
3JN 3 John
JUD Jude
REV Revelation""".splitlines())


def build(archive, edition):
    ident, name, source, digest = edition
    if hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Archive differs from {source} v1 snapshot")
    with ZipFile(archive) as z:
        root = ElementTree.fromstring(z.read(f"{source}_vpl.xml"))
    books, texts, seen = {}, [], set()
    for verse in root:
        book, chapter, number = (verse.attrib[k] for k in ("b", "c", "v"))
        books[book] = NAMES[book]
        ref = f"{book} {chapter}:{number}"
        if ref in seen:
            raise ValueError(f"Repeated reference {ref}")
        seen.add(ref)
        texts.append(["".join(verse.itertext()).strip(), ref])
    dest = ROOT / "spec" / "scripture" / f"{name}-v1.json"
    header = dict(id=ident, version=1, edition=name.upper(), source=source, books=books)
    with dest.open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(header, ensure_ascii=False)[:-1] + ', "texts":[\n')
        f.write(",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in texts))
        f.write("]}\n")
    print(name, len(books), len(texts), dest.stat().st_size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs=2, type=Path)
    for path, edition in zip(parser.parse_args().archives, EDITIONS):
        build(path, edition)
