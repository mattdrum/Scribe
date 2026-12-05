"""SCRIBE audio: builder for U chunks and the reference receiver-side synthesizer.

Timing model (normative, see SPEC.md section 10):
* a U chunk is one clip; TEMPO (bpm) and TPQ (ticks per quarter) are constant per clip
* one time cursor (ticks). CW/TONE/CHIRP/WAIT carry a delta that advances the cursor
  to the event start. A NOTES block starts at the cursor; its notes carry their own
  deltas, and the block does NOT move the cursor (blocks play in parallel, like MIDI tracks)
* START (10 ms ticks) or START_KEY (animation key) puts the clip on the timeline"""
from __future__ import annotations
import math
import wave
import numpy as np

SR = 22050
MAX_AUDIO_SECONDS = 60
MAX_AUDIO_SAMPLES = MAX_AUDIO_SECONDS * SR + 1
MAX_PIECE_SAMPLES = 2 * MAX_AUDIO_SAMPLES
MAX_AUDIO_EVENTS = 4096
MAX_CW_CHARS = 4096


class AudioReceiveLimit(ValueError):
    """A clip cannot be synthesized within the receive policy."""


class _AudioBudget:
    def __init__(self, remaining=None):
        from .format import MAX_RECEIVE_WORK, ReceiveFuel
        self.fuel = ReceiveFuel(MAX_RECEIVE_WORK if remaining is None else remaining)
        self.events = MAX_AUDIO_EVENTS
        self.piece_samples = MAX_PIECE_SAMPLES

    def charge(self, units):
        from .format import ReceiveWorkLimit
        try:
            self.fuel.charge(units)
        except ReceiveWorkLimit as exc:
            raise AudioReceiveLimit(str(exc)) from exc

    def reserve_events(self, count):
        if count > self.events:
            raise AudioReceiveLimit("audio event limit exceeded")
        self.charge(count)
        self.events -= count

    def reserve_samples(self, count, weight, *, piece=True):
        if not 0 <= count <= MAX_AUDIO_SAMPLES:
            raise AudioReceiveLimit("audio sample limit exceeded")
        if piece and count > self.piece_samples:
            raise AudioReceiveLimit("cumulative audio sample limit exceeded")
        self.charge(count * weight)
        if piece:
            self.piece_samples -= count


def _checked_time(seconds):
    if not 0 <= seconds <= MAX_AUDIO_SECONDS:
        raise AudioReceiveLimit("audio duration or offset exceeds receive limit")
    return seconds


def _nsamples(seconds):
    return int(_checked_time(seconds) * SR)

MORSE = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.", "G": "--.", "H": "....",
    "I": "..", "J": ".---", "K": "-.-", "L": ".-..", "M": "--", "N": "-.", "O": "---", "P": ".--.",
    "Q": "--.-", "R": ".-.", "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
    "Y": "-.--", "Z": "--..", "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
    "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.", ".": ".-.-.-", ",": "--..--",
    "?": "..--..", "/": "-..-.", "=": "-...-", "+": ".-.-.", "-": "-....-", "'": ".----.", "!": "-.-.--",
    "(": "-.--.", ")": "-.--.-", ":": "---...", "@": ".--.-.",
}


# ====================================================================== builder
class AudioBuilder:
    """Absolute-time builder; ops() emits compact delta-coded SCRIBE ops."""
    def __init__(self, tempo=120, tpq=4):
        self._tempo, self._tpq = tempo, tpq
        self.programs = {}
        self.notes = {}           # ch -> [(t, note, vel, dur)]
        self.events = []          # (t, op-name, args)
        self.start_op = None
        self.vol = None

    def tempo(self, bpm): self._tempo = bpm; return self
    def tpq(self, t): self._tpq = t; return self
    def program(self, ch, prog): self.programs[ch] = prog; return self
    def volume(self, v): self.vol = v; return self

    def note(self, ch, t, note, vel=100, dur=1):
        self.notes.setdefault(ch, []).append((t, note, vel, dur)); return self

    def cw(self, t, text, wpm=20, freq=700, vol=180):
        self.events.append((t, "CW", (wpm, freq, vol, text))); return self

    def tone(self, t, freq, dur, vol=180, wave=0):
        self.events.append((t, "TONE", (freq, dur, vol, wave))); return self

    def chirp(self, t, f0, f1, dur, vol=180):
        self.events.append((t, "CHIRP", (f0, f1, dur, vol))); return self

    def pattern(self, pid, ch, notes):
        """notes: [(t, note, vel, dur)] relative to the pattern start"""
        self.patterns = getattr(self, "patterns", {})
        self.patterns[pid] = (ch, sorted(notes)); return self

    def play(self, t, pid, count, period):
        self.events.append((t, "PLAY", (pid, count, period))); return self

    def start(self, seconds): self.start_op = ("START", round(seconds * 100)); return self
    def start_key(self, obj, prop, k):
        from .format import PROPS
        self.start_op = ("START_KEY", obj, PROPS[prop] if isinstance(prop, str) else prop, k); return self

    def ops(self):
        out = []
        if self.start_op:
            out.append(self.start_op)
        if self.vol is not None:
            out.append(("VOLUME", self.vol))
        if self._tempo != 120:
            out.append(("TEMPO", self._tempo))
        if self._tpq != 4:
            out.append(("TPQ", self._tpq))
        for ch, p in sorted(self.programs.items()):
            out.append(("PROGRAM", ch, p))
        # note blocks first (all start at cursor 0), then cursor events in time order
        for ch, ns in sorted(self.notes.items()):
            ns = sorted(ns)
            prev = 0
            lst = []
            for t, n, v, d in ns:
                lst.append((t - prev, n, v, d)); prev = t
            out.append(("NOTES", ch, lst))
        for pid, (ch, ns) in sorted(getattr(self, "patterns", {}).items()):
            prev, lst = 0, []
            for t, n, v, d in ns:
                lst.append((t - prev, n, v, d)); prev = t
            out.append(("PATDEF", pid, ch, lst))
        cur = 0
        for t, name, a in sorted(self.events, key=lambda e: e[0]):
            out.append((name, t - cur, *a)); cur = t
        return out


# ====================================================================== schedule
def clip_events(ops, tracks=None, *, _budget=None):
    """-> (start_seconds, list of events with absolute seconds)"""
    budget = _AudioBudget() if _budget is None else _budget
    budget.charge(2 * len(ops))  # setup scan and event scan
    bpm, tpq, vol = 120, 4, 255
    start = 0.0
    prog = {}
    pats = {}
    cur = 0
    ev = []
    for op in ops:
        if op[0] == "TEMPO":
            bpm = op[1]
        elif op[0] == "TPQ":
            tpq = op[1]
    if bpm <= 0 or tpq <= 0:
        raise AudioReceiveLimit("audio tempo and ticks per quarter must be positive")
    sec = 60.0 / (bpm * tpq)
    for op in ops:
        n = op[0]
        if n == "START":
            start = op[1] / 100
        elif n == "START_KEY":
            _, obj, prop, k = op
            keys = (tracks or {}).get(obj, {}).get(prop)
            if keys:
                start = keys[1][min(k, len(keys[1]) - 1)][0] / 100
        elif n == "VOLUME":
            vol = op[1]
        elif n == "PROGRAM":
            prog[op[1]] = op[2]
        elif n == "NOTES":
            ch = op[1]
            budget.reserve_events(len(op[2]))
            t = cur
            for dt, note, vel, dur in op[2]:
                t += dt
                ev.append(("note", t * sec, dict(ch=ch, prog=prog.get(ch, 0), note=note, vel=vel,
                                                  dur=max(dur, 1) * sec)))
        elif n == "WAIT":
            cur += op[1]
        elif n == "PATDEF":
            pats[op[1]] = (op[2], op[3])
        elif n == "PLAY":
            _, dt_, pid, cnt, period = op
            cur += dt_
            if pid in pats:
                ch, ns = pats[pid]
                if not ns:
                    continue
                budget.reserve_events(cnt * len(ns))
                for k in range(cnt):
                    t = cur + k * period
                    for dt2, note, vel, dur in ns:
                        t += dt2
                        ev.append(("note", t * sec, dict(ch=ch, prog=prog.get(ch, 0), note=note, vel=vel,
                                                          dur=max(dur, 1) * sec)))
        elif n == "CW":
            _, dt, wpm, f, v, text = op
            cur += dt
            budget.reserve_events(1)
            ev.append(("cw", cur * sec, dict(wpm=wpm, freq=f, vol=v, text=text)))
        elif n == "TONE":
            _, dt, f, dur, v, wv = op
            cur += dt
            budget.reserve_events(1)
            ev.append(("tone", cur * sec, dict(freq=f, dur=dur * sec, vol=v, wave=wv)))
        elif n == "CHIRP":
            _, dt, f0, f1, dur, v = op
            cur += dt
            budget.reserve_events(1)
            ev.append(("chirp", cur * sec, dict(f0=f0, f1=f1, dur=dur * sec, vol=v)))
    _checked_time(start)
    return start, ev, vol / 255


# ====================================================================== synthesis
def _env(n, a, r, sus_n, decay_tau=None):
    t = np.arange(n) / SR
    e = np.ones(n)
    an = max(1, int(a * SR))
    e[:an] = np.linspace(0, 1, an) if an < n else np.linspace(0, 1, n)[:an]
    if decay_tau:
        e *= np.exp(-t / decay_tau)
    rn = int(r * SR)
    if sus_n < n:
        rel = np.linspace(1, 0, max(1, n - sus_n))
        e[sus_n:] *= rel[: n - sus_n]
    return e


def family(prog):
    return prog // 8


def synth_note(prog, note, vel, dur, drum=False, *, _budget=None):
    budget = _AudioBudget() if _budget is None else _budget
    if not 0 <= note <= 127 or not 0 <= vel <= 127:
        raise AudioReceiveLimit("audio note or velocity is outside the MIDI range")
    _checked_time(dur)
    if drum:
        return synth_drum(note, vel, _budget=budget)
    f = 440.0 * 2 ** ((note - 69) / 12)
    fam = family(prog)
    amp = (vel / 127) ** 1.5
    if fam == 1:                                    # chromatic percussion: bells
        ring = max(dur, 1.2)
        n = _nsamples(ring)
        budget.reserve_samples(n, 8)
        t = np.arange(n) / SR
        parts = [(1, 1, 1.0), (2.0, .5, .7), (3.0, .25, .5), (4.2, .2, .35), (5.4, .12, .25)]
        y = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (tau * 1.0)) for k, a, tau in parts)
        y *= _env(n, .002, .05, n)
    else:
        if fam in (0, 3):                           # piano, guitar: plucked/struck
            harm = [1, .5, .3, .15, .08, .04]; a, r, tau = .004, .08, (0.9 if fam == 0 else 0.5)
        elif fam == 2:                              # organ
            harm = [1, 1, .5, .5, .25, .1]; a, r, tau = .01, .05, None
        elif fam == 4:                              # bass
            harm = [1, .6, .25, .1]; a, r, tau = .005, .06, 1.2
        elif fam in (5, 6):                         # strings, ensemble
            harm = [1 / k for k in range(1, 9)]; a, r, tau = .08, .15, None
        elif fam == 7:                              # brass
            harm = [1 / k ** .7 for k in range(1, 9)]; a, r, tau = .03, .08, None
        elif fam in (8, 9):                         # reed, pipe
            harm = [1, 0, .33, 0, .2] if fam == 8 else [1, .1, .05]; a, r, tau = .03, .06, None
        elif fam == 10:                             # synth lead: square
            harm = [1, 0, 1 / 3, 0, 1 / 5, 0, 1 / 7]; a, r, tau = .005, .05, None
        else:                                       # pads, fx, ethnic...
            harm = [1, .4, .2, .1]; a, r, tau = .15, .3, None
        n = _nsamples(dur + r)
        budget.reserve_samples(n, 8)
        t = np.arange(n) / SR
        vib = 1 + (0.003 * np.sin(2 * np.pi * 5.5 * t) if fam in (5, 6, 8, 9) else np.zeros(n))
        ph = 2 * np.pi * f * np.cumsum(vib) / SR
        y = sum(h * np.sin(k * ph) for k, h in enumerate(harm, 1) if h and f * k < SR / 2)
        y = y / sum(harm)
        y *= _env(n, a, r, int(dur * SR), tau)
    return amp * y


def synth_drum(note, vel, *, _budget=None):
    budget = _AudioBudget() if _budget is None else _budget
    if not 0 <= note <= 127 or not 0 <= vel <= 127:
        raise AudioReceiveLimit("audio note or velocity is outside the MIDI range")
    amp = (vel / 127) ** 1.5
    rng = np.random.default_rng(note)
    if note in (35, 36):                                     # kick
        n = _nsamples(.35); budget.reserve_samples(n, 8); t = np.arange(n) / SR
        f = 50 + 90 * np.exp(-t / .04)
        y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .12)
    elif note in (38, 40, 37, 39):                           # snare / clap
        n = _nsamples(.25); budget.reserve_samples(n, 8); t = np.arange(n) / SR
        y = (0.6 * rng.standard_normal(n) + 0.4 * np.sin(2 * np.pi * 190 * t)) * np.exp(-t / .06)
    elif note in (42, 44, 46, 54, 81, 80, 49, 57, 51, 59):   # metallic: hats, tambourine/sleigh, triangle, cymbals
        dur = {46: .3, 49: 1.2, 57: 1.2, 51: .8, 59: .8, 81: .8, 80: .15}.get(note, .09)
        n = _nsamples(dur); budget.reserve_samples(n, 8); t = np.arange(n) / SR
        noise = rng.standard_normal(n)
        hp = np.diff(np.concatenate([[0], noise]))           # crude high-pass
        if note in (54,):                                    # tambourine / sleigh-bell jingle
            jing = sum(np.sin(2 * np.pi * fr * t) for fr in (5200, 6900, 8100, 9300))
            y = (0.5 * hp + 0.4 * jing) * np.exp(-t / .07)
        elif note in (80, 81):                               # triangle
            y = np.sin(2 * np.pi * 4200 * t) * np.exp(-t / (dur / 3))
        else:
            y = hp * np.exp(-t / (dur / 3))
    else:                                                    # anything else: tom-ish
        n = _nsamples(.3); budget.reserve_samples(n, 8); t = np.arange(n) / SR
        f = 80 + 2 * note
        y = np.sin(2 * np.pi * f * t) * np.exp(-t / .1)
    return amp * y


def synth_cw(text, wpm, freq, vol, *, _budget=None):
    budget = _AudioBudget() if _budget is None else _budget
    if len(text) > MAX_CW_CHARS or wpm <= 0:
        raise AudioReceiveLimit("audio CW text or speed exceeds receive limit")
    budget.charge(16 * len(text))  # normalization, splitting, and bounded Morse staging
    dot = 1.2 / wpm
    seq = []        # (on?, units)
    for w_i, word in enumerate(text.upper().split()):
        if w_i:
            seq.append((0, 7))
        for c_i, ch in enumerate(word):
            if c_i:
                seq.append((0, 3))
            code = MORSE.get(ch, "")
            for k, sym in enumerate(code):
                if k:
                    seq.append((0, 1))
                seq.append((1, 1 if sym == "." else 3))
    total = sum(u for _, u in seq) * dot
    n = _nsamples(total) + 1
    budget.reserve_samples(n, 4)
    y = np.zeros(n)
    t0 = 0.0
    edge = int(.005 * SR)
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, edge))
    for on, u in seq:
        d = u * dot
        if on:
            i0, i1 = int(t0 * SR), int((t0 + d) * SR)
            if i1 <= i0:
                t0 += d
                continue
            t = np.arange(i1 - i0) / SR
            s = np.sin(2 * np.pi * freq * t)
            s[:edge] *= ramp[: len(s[:edge])]
            s[-edge:] *= ramp[::-1][-len(s[-edge:]):]
            y[i0:i1] += s
        t0 += d
    return (vol / 255) * y


def synth_tone(freq, dur, vol, wv, *, _budget=None):
    budget = _AudioBudget() if _budget is None else _budget
    n = _nsamples(dur)
    budget.reserve_samples(n, 8)
    t = np.arange(n) / SR
    ph = 2 * np.pi * freq * t
    f = (lambda: np.sin(ph), lambda: np.sign(np.sin(ph)),
         lambda: 2 / np.pi * np.arcsin(np.sin(ph)),
         lambda: 2 * ((freq * t) % 1) - 1,
         lambda: np.random.default_rng(0).standard_normal(n) * .5)
    y = f[min(wv, 4)]()
    return (vol / 255) * y * _env(n, .005, .01, max(0, n - int(.01 * SR)))


def synth_chirp(f0, f1, dur, vol, *, _budget=None):
    budget = _AudioBudget() if _budget is None else _budget
    n = _nsamples(dur)
    budget.reserve_samples(n, 6)
    t = np.arange(n) / SR
    if n == 0:
        return t
    ph = 2 * np.pi * (f0 * t + (f1 - f0) * t * t / (2 * dur))
    return (vol / 255) * np.sin(ph) * _env(n, .005, .01, max(0, n - int(.01 * SR)))


def render_audio(doc, length=None):
    """Synthesize bounded audio as float32 mono at SR, or raise AudioReceiveLimit."""
    budget = _AudioBudget(getattr(doc, "receive_work_left", None))
    budget.charge(2 * len(doc))
    tracks = {}
    tl = 0.0
    for c in doc:
        if c.type == "A":
            budget.charge(len(c.ops))
            for op in c.ops:
                if op[0] == "TRACK":
                    tracks.setdefault(op[1], {})[op[2]] = (op[3], op[4])
                elif op[0] == "TIMELINE":
                    tl = op[1] / 100
    end = max(_checked_time(tl), _checked_time(length or 0))
    pieces = []
    for c in doc:
        if c.type != "u":
            continue
        start, ev, mv = clip_events(c.ops, tracks, _budget=budget)
        for kind, t, p in ev:
            offset = _checked_time(start + t)
            if kind == "note":
                y = synth_note(p["prog"], p["note"], p["vel"], p["dur"], drum=p["ch"] == 9, _budget=budget)
            elif kind == "cw":
                y = synth_cw(p["text"], p["wpm"], p["freq"], p["vol"], _budget=budget)
            elif kind == "tone":
                y = synth_tone(p["freq"], p["dur"], p["vol"], p["wave"], _budget=budget)
            else:
                y = synth_chirp(p["f0"], p["f1"], p["dur"], p["vol"], _budget=budget)
            end = max(end, _checked_time(offset + len(y) / SR))
            budget.charge(len(y))  # scaling and staging the retained piece
            pieces.append((offset, y * mv))
    n = _nsamples(end) + 1
    budget.reserve_samples(n, 5, piece=False)  # mix, normalize and convert to float32
    out = np.zeros(n)
    for t, y in pieces:
        i = int(t * SR)
        out[i:i + len(y)] += y[: len(out) - i]
    out = np.tanh(out * 0.9)
    peak = np.abs(out).max() or 1
    return (out / peak * 0.89).astype(np.float32)


def write_wav(path, y, sr=SR):
    pcm = (np.clip(y, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
