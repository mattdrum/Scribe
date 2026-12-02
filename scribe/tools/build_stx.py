"""Builds the STX1 standard text model (lib/stx1.bin) from public-domain English
(Norvig's big.txt, Project Gutenberg texts) plus a generic ham/EMCOMM phrasebook.
None of the sample messages are in the training text."""
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scribe.textcode import build_model

ROOT = Path(__file__).resolve().parent.parent
text = (ROOT / "refs/corpus_norvig_big.txt").read_text(errors="ignore")
lines = [l.strip() for l in text.split("\n") if l.strip()]
rng = random.Random(1)
# generic radio / emergency phrasebook (generated, not copied from the samples)
calls = ["W1AW", "K2ABC", "N0XYZ", "KD9QRS", "WB4LMN", "VE3ABC", "G4XYZ", "DL1AAA", "JA1ZZZ", "AA7BB"]
words = ("net control check in traffic emergency priority routine welfare message relay repeater simplex "
         "frequency power antenna battery radio station operator please copy confirm acknowledge "
         "request need supplies food medical staff vehicle road hospital county city police fire "
         "red cross volunteers team status report update weather wind rain snow storm damage outage "
         "phone internet available unavailable tonight tomorrow morning afternoon evening hours minutes "
         "approximately estimated arrival depart location address contact name signal received sent "
         "mode band meters watts grid QTH QSL QRZ QRM QRN QSB QSY QRT RST UTC local time date").split()
for _ in range(20000):
    k = rng.random()
    if k < 0.3:
        s = " ".join(rng.choice(words) for _ in range(rng.randint(3, 10)))
        s = s.capitalize() + rng.choice([".", ".", "", "?"])
    elif k < 0.5:
        s = f"{rng.choice(calls)} de {rng.choice(calls)} {rng.choice(words)} {rng.randint(1, 599)} {rng.choice(['73', 'K', 'BK', 'AR', 'SK'])}"
    elif k < 0.65:
        s = f"{rng.randint(0, 23):02d}{rng.randint(0, 59):02d}{rng.choice('ZL')} {rng.choice(words)} {rng.uniform(1.8, 450):.3f} MHz"
    elif k < 0.8:
        s = f"{rng.randint(1, 500)} {rng.choice(words)} {rng.choice(words)}, {rng.choice(words)} {rng.choice(words)}."
    else:
        s = rng.choice(lines).upper()
    lines.append(s)
build_model("\n".join(lines))
print("ok", (ROOT / "lib/stx1.bin").stat().st_size)
