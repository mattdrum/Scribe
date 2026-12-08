"""Check that every bar of a tune has the same length (pickup excepted)."""
import mel
from fractions import Fraction as Fr


def build(bars, pickup):
    notes, starts, t = [], [Fr(0)], Fr(0)
    for b in bars:
        for tok in b.split():
            p, d = tok.split('/')
            d = mel.parse_dur(d)
            if p != 'r':
                notes.append((t, d, mel.pitch(p)))
            t += d
        starts.append(t)
    return notes, starts


def problems(bars, pickup):
    _, st = build(bars, pickup)
    lens = [st[i + 1] - st[i] for i in range(len(st) - 1)]
    body = lens[1:] if pickup else lens
    probs = []
    if len(set(body)) > 1:
        probs.append(f"bar lengths differ: {[str(x) for x in lens]}")
    if pickup and lens[0] >= body[0]:
        probs.append(f"pickup not shorter: {[str(x) for x in lens]}")
    return probs
