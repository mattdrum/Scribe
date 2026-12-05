import random
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import samples_gen as S  # noqa: E402
from scribe import format as F  # noqa: E402
from scribe.format import encode, decode  # noqa: E402
from scribe.render import render_png, surface_to_pil  # noqa: E402
from scribe.svgio import to_svg, compile_svg  # noqa: E402
from scribe.geom import catmull_to_cubics  # noqa: E402
from scribe import Builder  # noqa: E402


def img(doc, size=(320, 256), **kw):
    return np.asarray(surface_to_pil(render_png(doc, size=size, **kw)), float)


def test_varint_zigzag():
    for v in [0, 1, -1, 63, -64, 64, -65, 8191, -8192, 10 ** 9, -10 ** 9]:
        w = F.W(); w.s(v)
        assert F.R(bytes(w.b)).s() == v
    w = F.W(); w.s(63); w.s(-64)
    assert len(w.b) == 2            # one byte each for |d| < 64


@pytest.mark.parametrize("name", list(S.SAMPLES))
def test_binary_roundtrip_canonical(name):
    doc = S.SAMPLES[name]().build()
    b = encode(doc)
    d = decode(b)
    assert d == doc or encode(d) == b
    assert encode(d) == b


@pytest.mark.parametrize("seed", range(10))
def test_binary_roundtrip_variants(seed):
    rng = random.Random(seed)
    for f in S.SAMPLES.values():
        b = encode(f(rng).build(max_chunk=120))
        assert encode(decode(b)) == b


def test_svg_compile_fixed_point():
    d1 = compile_svg(S.DIAGRAM_SVG)
    b2 = encode(compile_svg(to_svg(decode(encode(d1)))))
    b3 = encode(compile_svg(to_svg(decode(b2))))
    assert b2 == b3


@pytest.mark.parametrize("name", ["qsl", "map", "ics213"])
def test_svg_roundtrip_pixels(name):
    doc = S.SAMPLES[name]().build()
    size = (320, 400) if name == "ics213" else (320, 256)
    a = img(doc, size)
    b = img(compile_svg(to_svg(doc, scribe_attrs=True)), size)
    assert np.abs(a - b).mean() < 2.5     # table/text positions re-quantised to the integer grid
    c = img(compile_svg(to_svg(doc)), size)   # foreign-style SVG: font weight is guessed
    assert np.abs(a - c).mean() < 10.0


def test_template_equals_oneoff():
    b = S.qsl()
    full = img(b.build(include=("H", "S", "D")), (640, 512))
    cache = {}
    render_png([b.template_chunk(1)], templates=cache)
    viaF = img([b.fields_chunk(1, S.qsl_fields())], (640, 512), templates=cache)
    assert np.abs(full - viaF).mean() < 0.01


def test_stale_template_detected():
    b = S.qsl()
    t = b.template_chunk(1)
    f = b.fields_chunk(1, S.qsl_fields())
    t.ops = t.ops[:-1]                     # receiver has a different template
    info = {}
    surface = render_png([t, f], info=info)
    assert any("template is missing or does not match" in note for note in info["notices"])
    assert (surface.get_width(), surface.get_height()) == (640, 96)


def test_crc_skips_bad_chunk():
    doc = S.mapsketch().build(max_chunk=100)
    b = bytearray(encode(doc))
    b[len(b) - 5] ^= 0xFF                 # corrupt last chunk
    rep = []
    d = decode(bytes(b), report=rep)
    assert rep[-1][1] == "crc-fail"
    assert len(d) == len(doc) - 1
    render_png(d)                         # still renders


def test_split_chunks_independent():
    doc = S.qsl().build(max_chunk=100, include=("H", "S", "D"))
    full = img(doc)
    one = img(S.qsl().build(include=("H", "S", "D")))
    assert np.abs(full - one).mean() < 0.01
    # each draw chunk decodes on its own
    for c in doc:
        assert decode(F.encode([c]))[0] == c


def test_catmull_passes_through_knots():
    pts = [(0, 0), (30, 40), (70, 10), (100, 60)]
    for p0, c1, c2, p3 in catmull_to_cubics(pts):
        assert p0 in pts and p3 in pts


def test_nibble_packing_used():
    b = Builder(100, 100)
    b.polyline([(10 + i, 10 + (i % 3)) for i in range(50)])
    ops = b.build()[-1].ops
    w = F.W(); F.encode_ops(ops, w)
    assert len(w.b) < 50 + 12            # ~1 byte per point


def test_every_spline_op_roundtrips():
    b = Builder(200, 200)
    p = b.path(10, 10, stroke="red")
    p.cubic((20, 0), (40, 0), (50, 10)).scubic((70, 30), (80, 20)).quad((90, 0), (100, 20))
    p.tquad((120, 20)).cubics([((130, 30), (140, 40), (150, 30))]).scubics([((160, 10), (170, 20))])
    p.quads([((175, 40), (180, 50))]).tquads([(185, 60), (190, 70)]).catmull([(150, 120), (100, 150)])
    p.bspline([(60, 160), (30, 120), (20, 80)]).end(fill=False)
    b.path(100, 100, fill="blue").catmull([(140, 110), (130, 150), (90, 140)], closed=True).end()
    b.path(50, 150, fill="green").bspline([(70, 160), (60, 190), (40, 180)], closed=True).end()
    doc = b.build()
    bb = encode(doc)
    assert decode(bb) == doc
    render_png(doc)


# ------------------------------------------------------------------ audio
def test_audio_chunk_roundtrip_and_sync():
    from scribe.audio import clip_events, render_audio, SR
    doc = S.xmas().build()
    b = encode(doc)
    d = decode(b)
    assert encode(d) == b
    u = [c for c in d if c.type == "u"][0]
    tracks = {}
    for c in d:
        if c.type == "A":
            for op in c.ops:
                if op[0] == "TRACK":
                    tracks.setdefault(op[1], {})[op[2]] = (op[3], op[4])
    start, ev, _ = clip_events(u.ops, tracks)
    assert abs(start - 0.5) < 1e-9                      # START_KEY -> tree rotation key 0
    first = min(t for k, t, p in ev if k == "note" and p["ch"] == 0)
    assert abs(first - 4 * S.TICK) < 1e-9
    y = render_audio(d)
    seg = y[int((start + first + 0.01) * SR):int((start + first + 0.09) * SR)]
    f = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 1 << 15))
    fr = np.fft.rfftfreq(1 << 15, 1 / SR)
    m = (fr > 400) & (fr < 2000)
    assert abs(fr[m][f[m].argmax()] - 659.3) < 3        # E5 glockenspiel at the right moment


def test_midi_roundtrip():
    from scribe.midi import export_mid, import_mid
    u = [c for c in S.xmas().build() if c.type == "u"][0]
    back = import_mid(export_mid(u.ops))
    assert [o for o in back if o[0] == "NOTES"] == [o for o in u.ops if o[0] == "NOTES"]
    assert ("TEMPO", S.TEMPO) in back


def test_cw_timing():
    from scribe.audio import synth_cw, SR
    y = synth_cw("PARIS", 20, 700, 255)                 # PARIS = 50 units minus 7 trailing word gap
    assert abs(len(y) / SR - 43 * 1.2 / 20) < 0.01
