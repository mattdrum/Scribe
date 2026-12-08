"""Small helpers: melody strings -> [(start_ql, dur_ql, midi)], excerpting, and seed/NMD readers."""
from __future__ import annotations
import os, re, sys
from fractions import Fraction as Fr

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.environ.get("TUNES_STUDY_DIR", "/workspace/scribe-02/tunes")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(STUDY, "scripts"))
import libfile  # noqa: E402
import tune_resolve as R  # noqa: E402

NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
DMAP = {'w': Fr(4), 'dh': Fr(3), 'h': Fr(2), 'dq': Fr(3, 2), 'q': Fr(1), 'de': Fr(3, 4), 'e': Fr(1, 2),
        'ds': Fr(3, 8), 's': Fr(1, 4), 't': Fr(1, 3), 'qt': Fr(2, 3),
        # sixteenths written as fractions of a quarter: 1/4, 3/4 (dotted eighth), 1/2 ...
        }


def pitch(name):
    n = NAMES[name[0].upper()]
    i = 1
    while name[i] in '#b':
        n += 1 if name[i] == '#' else -1
        i += 1
    return 12 * (int(name[i:]) + 1) + n


def parse_dur(d):
    if d in DMAP:
        return DMAP[d]
    if '/' in d:
        a, b = d.split('/')
        return Fr(int(a), int(b))
    return Fr(d)


def tune(spec):
    """'C4/q E4/e | G4/h' -> (notes [(start_ql,dur_ql,midi)], bar_starts [ql], pickup bool).
    '|' marks barlines; a leading partial bar before the first '|' is a pickup; 'r' is a rest."""
    bars = [b for b in spec.split('|')]
    t = Fr(0)
    notes, starts = [], []
    pickup = False
    nonempty = []
    for b in bars:
        if b.strip() == '' :
            continue
        nonempty.append(b)
    # detect pickup: spec starts with notes then a barline, and first bar shorter than the second
    for k, b in enumerate(nonempty):
        starts.append(t)
        for tok in b.split():
            if tok == '|':
                continue
            p, d = tok.split('/')
            d = parse_dur(d)
            if p != 'r':
                notes.append((t, d, pitch(p)))
            t += d
    if spec.strip().startswith('|') is False and len(nonempty) > 1:
        first_len = starts[1] - starts[0]
        second_len = (starts[2] - starts[1]) if len(starts) > 2 else (t - starts[1])
        pickup = first_len < second_len
    if not pickup and starts and starts[0] == 0:
        pass
    starts.append(t)
    return notes, starts, pickup


def excerpt(notes, starts, nbars_full):
    """Keep the first nbars_full full bars (plus pickup if present)."""
    if len(starts) - 1 <= nbars_full:
        return notes, starts
    cut = starts[nbars_full]
    out = [(s, min(d, cut - s), p) for s, d, p in notes if s < cut]
    return out, starts[:nbars_full + 1]


def seed_tune(seed_id):
    seed = libfile.parse(open(os.path.join(STUDY, "catalog", "tunes-library-v1.stlb"), "rb").read())
    e = seed["entries"][seed_id]
    ops = R.decode_ops_bytes(e["ops_bytes"])
    ev = R.expand_events(ops)
    notes = [(Fr(t, 4), Fr(d, 4), p) for t, p, d, *_ in ev]
    bars = [Fr(b, 4) for b in e["bar_ticks"]]
    end = max([s + d for s, d, _ in notes] + bars[-1:])
    if bars[-1] < end:
        bars.append(end)
    return dict(notes=notes, starts=bars, pickup=e["pickup"], tempo=e["tempo"], program=e["program"],
                ops_bytes=e["ops_bytes"], entry=e)


def nmd_tune(key):
    import melodysrc
    r = melodysrc.nmd_tune(key)
    notes = [(Fr(s), Fr(d), p) for s, d, p in r["notes"] if p is not None]
    starts = [Fr(b) for b in r["bar_starts"]]
    end = max([s + d for s, d, _ in notes] + starts[-1:])
    if starts[-1] < end:
        starts.append(end)
    pickup = len(starts) > 2 and (starts[1] - starts[0]) < (starts[2] - starts[1])
    return dict(notes=notes, starts=starts, pickup=pickup, key=r.get("key"))
