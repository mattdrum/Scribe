"""Animated GIFs, MP3s, MIDI files and piano-roll images for the gallery.

GitHub wiki and README markdown cannot play <video> or <audio> from repo files, so the
gallery ships (a) a looping GIF of every animated sample, rendered frame by frame by the
real SCRIBE renderer, and (b) an MP3 of every audio sample plus a piano-roll / waveform PNG
that the wiki embeds as an image linking to the MP3. build.py calls these helpers.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

GIF_FPS = 25            # 40 ms per frame
GIF_MAX_SECONDS = 6.0
GIF_HOLD_MS = 1500      # pause on the last frame of a one-shot animation
GIF_BUDGET = 2_000_000  # bytes; build fails above this

CH_COLOURS = ["#38bdf8", "#f59e0b", "#a3e635", "#f472b6", "#c084fc", "#fb7185", "#2dd4bf", "#facc15"]


def _font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/dejavu/DejaVuSans.ttf",
              "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def timeline(doc):
    """-> (seconds, cyclic) from the A chunk. Cyclic when the timeline loop flag is set."""
    for c in doc:
        if c.type == "A":
            for op in c.ops:
                if op[0] == "TIMELINE":
                    return op[1] / 100.0, bool(op[3]) if len(op) > 3 else False
    return 2.0, False


def render_gif(doc, path, render_frame, fps=GIF_FPS):
    """Render the document's timeline with `render_frame(t) -> PIL RGB image` into a looping GIF.

    A looping timeline (cycle flag) is sampled at t = T*i/n so the last frame leads straight
    back into the first. A one-shot timeline runs 0..T and holds the final frame."""
    seconds, cyclic = timeline(doc)
    seconds = min(seconds, GIF_MAX_SECONDS)
    n = max(2, int(round(seconds * fps)))
    times = [seconds * i / n for i in range(n)]
    if not cyclic:
        times.append(seconds)
    frames = [render_frame(t).convert("RGB") for t in times]
    # one shared palette from a sample of all frames, so colours do not flicker
    step = max(1, len(frames) // 8)
    sample = frames[::step]
    w, h = frames[0].size
    sheet = Image.new("RGB", (w, h * len(sample)))
    for i, f in enumerate(sample):
        sheet.paste(f, (0, i * h))
    pal = sheet.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    dur = [int(round(1000 / fps / 10)) * 10] * len(q)
    if not cyclic:
        dur[-1] = GIF_HOLD_MS
    q[0].save(path, save_all=True, append_images=q[1:], duration=dur, loop=0, optimize=True, disposal=1)
    size = Path(path).stat().st_size
    if size > GIF_BUDGET:
        raise SystemExit(f"{path} is {size} bytes, over the {GIF_BUDGET} budget")
    return len(q), size


# ------------------------------------------------------------------ audio
def _have_ffmpeg():
    return shutil.which("ffmpeg") is not None


def write_mp3(wav_path, mp3_path, kbps=64):
    if not _have_ffmpeg():
        print("ffmpeg not found, skipping", mp3_path, file=sys.stderr)
        return None
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path), "-ac", "1",
                    "-codec:a", "libmp3lame", "-b:a", f"{kbps}k", str(mp3_path)], check=True)
    return Path(mp3_path).stat().st_size


def piano_roll(doc, y, sr, path, title, mp3_name):
    """PNG of the clip: a piano roll (notes by channel, drums on a lane) when there are
    notes, then the synthesized waveform. A play badge says the image links to audio."""
    from scribe.audio import clip_events
    tracks = {}
    for c in doc:
        if c.type == "A":
            for op in c.ops:
                if op[0] == "TRACK":
                    tracks.setdefault(op[1], {})[op[2]] = (op[3], op[4])
    notes, texts = [], []
    for c in doc:
        if c.type != "u":
            continue
        start, ev, _v = clip_events(c.ops, tracks)
        for kind, t, p in ev:
            if kind == "note":
                notes.append((start + t, p["dur"], p["note"], p["ch"], p["vel"]))
            elif kind == "cw":
                texts.append(f"CW {p['text']}  {p['wpm']} WPM  {p['freq']} Hz")
            elif kind == "tone":
                texts.append(f"tone {p['freq']} Hz")
            elif kind == "chirp":
                texts.append(f"chirp {p['f0']}-{p['f1']} Hz")
    total = len(y) / sr
    W, pad_l, pad_r = 640, 44, 14
    head, wave_h = 34, 70
    roll_h = 150 if notes else 0
    H = head + roll_h + wave_h + 38
    S = 2  # supersample
    im = Image.new("RGB", (W * S, H * S), "#0f172a")
    d = ImageDraw.Draw(im)
    f_big, f_small = _font(15 * S), _font(11 * S)
    x0, x1 = pad_l, W - pad_r

    def X(t):
        return (x0 + (x1 - x0) * t / total) * S

    d.text((12 * S, 9 * S), title, font=f_big, fill="#e2e8f0")
    label = "\u25b6 click to play MP3"
    d.text(((W - 12) * S - d.textlength(label, font=f_small), 12 * S), label, font=f_small, fill="#fbbf24")
    top = head
    if notes:
        pitched = [n for n in notes if n[3] != 9]
        lo = min((n[2] for n in pitched), default=48) - 1
        hi = max((n[2] for n in pitched), default=72) + 1
        has_drums = any(n[3] == 9 for n in notes)
        drum_h = 14 if has_drums else 0
        area = roll_h - 6 - drum_h
        rows = max(hi - lo + 1, 12)
        rh = area / rows
        for k in range(rows + 1):
            midi = lo + k
            yy = (top + 2 + area - (k + 1) * rh) * S
            if midi % 12 == 0:
                d.line([(x0 * S, yy + rh * S), (x1 * S, yy + rh * S)], fill="#334155", width=S)
                d.text((6 * S, yy + rh * S - 7 * S), f"C{midi // 12 - 1}", font=f_small, fill="#64748b")
        for t, dur, note, ch, vel in notes:
            col = CH_COLOURS[ch % len(CH_COLOURS)]
            if ch == 9:
                cy = (top + 2 + area + 8) * S
                d.ellipse([X(t) - 2 * S, cy - 2 * S, X(t) + 2 * S, cy + 2 * S], fill=col)
                continue
            yy = (top + 2 + area - (note - lo + 1) * rh) * S
            d.rounded_rectangle([X(t), yy, max(X(t + dur), X(t) + 3 * S), yy + max(rh, 3) * S],
                                radius=2 * S, fill=col)
        if has_drums:
            d.text((6 * S, (top + 2 + area + 2) * S), "drums", font=f_small, fill="#64748b")
        top += roll_h
    # waveform envelope
    mid = (top + wave_h / 2) * S
    n_px = int((x1 - x0) * S)
    seg = max(1, len(y) // n_px)
    for i in range(n_px):
        s = y[i * seg:(i + 1) * seg]
        if not len(s):
            break
        a = float(np.abs(s).max()) * (wave_h / 2 - 3) * S
        xx = x0 * S + i
        d.line([(xx, mid - a), (xx, mid + a)], fill="#38bdf8")
    # time axis
    ay = (top + wave_h + 4) * S
    d.line([(x0 * S, ay), (x1 * S, ay)], fill="#475569", width=S)
    step = 0.5 if total <= 4 else 1.0 if total <= 12 else 2.0
    t = 0.0
    while t <= total + 1e-9:
        d.line([(X(t), ay), (X(t), ay + 4 * S)], fill="#475569", width=S)
        d.text((X(t) - 8 * S, ay + 5 * S), f"{t:g}s", font=f_small, fill="#94a3b8")
        t += step
    foot = "; ".join(texts[:2]) if texts else f"{len(notes)} notes, synthesized at the receiver"
    d.text((12 * S, (H - 17) * S), foot, font=f_small, fill="#94a3b8")
    im = im.resize((W, H), Image.LANCZOS)
    im.save(path, optimize=True)
    return Path(path).stat().st_size
