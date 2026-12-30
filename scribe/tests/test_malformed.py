"""Damaged and hostile input: the decoder and the reference renderer must refuse or degrade, not crash.

`tools/fuzz_decoder.py` is the long-running version of this; the cases here are inputs it found, a
decompression bomb, and a small fixed-seed mutation pass.
"""
import io
import random
import sys
import time
from pathlib import Path

import pytest
import zstandard as zstd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scribe import format as F  # noqa: E402
from scribe.format import FILE_MAGIC, crc16, decode  # noqa: E402
from scribe.render import render_png  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def varint(v):
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        if v:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def chunk(t, payload, compressed=False):
    c = bytes([ord(t) | (0x80 if compressed else 0)]) + varint(len(payload)) + payload
    return c + crc16(c).to_bytes(2, "big")


def stream(*chunks):
    return FILE_MAGIC + bytes([1]) + varint(0) + varint(1) + b"".join(chunks)


# --------------------------------------------------------------- decompression bomb (SPEC 21)
def test_zstd_bomb_is_refused_without_expanding_it():
    frame = zstd.ZstdCompressor(level=3).compress(bytes(64 << 20))      # 64 MiB of zeros, about 2 KB
    assert len(frame) < 4096
    data = stream(chunk("D", bytes([1]) + frame, compressed=True))
    if sys.platform != "win32":
        import resource
        before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    t0 = time.time()
    doc = decode(data, policy="best-effort")
    assert time.time() - t0 < 2
    if sys.platform != "win32":  # Windows has no resource module.
        assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - before < 200_000
    assert doc.undecodable and "expands past" in doc.undecodable[0][1]


def test_ordinary_compressed_chunks_still_open():
    payload = bytes(range(256)) * 40                                     # 10 KB, compresses well
    frame = zstd.ZstdCompressor(level=19).compress(payload)
    assert F._zstd_decomp(frame) == payload


# --------------------------------------------------------------- renderer refusals
def _h(w, h):
    return chunk("H", varint(w) + varint(h) + bytes([1]) + varint(0))


def test_absurd_canvas_is_refused():
    data = stream(_h(1_000_000, 1_000_000))
    doc = decode(data, policy="best-effort")
    with pytest.raises(ValueError, match="larger than this renderer"):
        render_png(doc)


def test_document_without_a_canvas_is_refused_clearly(tmp_path):
    data = stream(chunk("D", varint(0) + b""))      # a drawing chunk and nothing to draw on
    doc = decode(data, policy="best-effort")
    with pytest.raises(ValueError, match="canvas"):
        render_png(doc, str(tmp_path / "x.png"))


def test_pop_without_push_and_nul_in_text_do_not_crash():
    from scribe import Builder
    b = Builder(120, 80)
    b.text(4, 20, "hello")
    d = b.build()
    drawing = [c for c in d if c.type == "D"][0]
    drawing.ops.insert(0, ("POP",))                  # an unbalanced POP
    drawing.ops.append(("TEXT", (4, 40), "a\x00b"))   # a NUL inside a text run
    render_png(d)


def test_unknown_dimension_param_key_reads_as_text():
    from scribe import dims
    label, text = dims.param_text(62, 5)
    assert text == "5" and "62" in label


# --------------------------------------------------------------- fixed-seed mutation pass
def _samples():
    files = sorted((ROOT / "scribe" / "samples").rglob("*.sbrd"))
    return [f.read_bytes() for f in files if f.stat().st_size < 40_000]


def test_mutated_samples_never_raise_anything_but_valueerror_from_decode():
    rng = random.Random(0x5CB1)
    corpus = _samples()
    assert len(corpus) > 20
    for data in corpus:
        for _ in range(4):
            m = bytearray(data)
            for _ in range(rng.randrange(1, 5)):
                i = rng.randrange(len(m))
                m[i] = rng.choice([0, 0xFF, 0x7F, 0x80, m[i] ^ (1 << rng.randrange(8)), rng.randrange(256)])
            if rng.randrange(3) == 0:
                del m[rng.randrange(len(m)):]
            for policy in ("reject", "best-effort"):
                try:
                    decode(bytes(m), policy=policy)
                except ValueError:
                    pass
