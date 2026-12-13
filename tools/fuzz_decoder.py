#!/usr/bin/env python3
"""Mutation fuzzer for the Python decoder and renderer.

    python tools/fuzz_decoder.py SECONDS SEED OUTDIR [CORPUS_DIR ...]

Mutates every .sbrd under the corpus directories (default: samples/ and scribe/samples/).
Half the mutations are raw byte edits. The other half edit one chunk's payload and rebuild
its length and CRC, so the damage reaches the parsers instead of being dropped at the CRC check.

A decode may raise ValueError (including ScribeReject): that is the documented way to refuse a
stream. Anything else (IndexError, KeyError, TypeError, RecursionError, MemoryError, ...) is a
crash. A decode or render that runs past 10 s, or past a 2 GiB memory cap, is reported too.
Failing inputs are saved to OUTDIR, de-duplicated by exception type and source line.
"""
import os
import random
import resource
import signal
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scribe"))

from scribe.format import FILE_MAGIC, ScribeReject, crc16, decode  # noqa: E402
from scribe.transport import chunkmap  # noqa: E402
from scribe.render import render_png  # noqa: E402


class Timeout(Exception):
    pass


def _alarm(_sig, _frm):
    raise Timeout()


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


def read_varint(b, p):
    v = sh = 0
    while True:
        x = b[p]
        p += 1
        v |= (x & 0x7F) << sh
        sh += 7
        if not x & 0x80:
            return v, p


def layout(b):
    """[(start, payload_start, payload_end, end)] for each chunk, or None if the header will not parse."""
    try:
        off = len(FILE_MAGIC) if b[:1] == b"\x89" else 0
        stream = memoryview(b)[off:]
        header = chunkmap.header_len(stream)
        if header is None:
            return None
        p = off + header
        crc_width = 2 if chunkmap.has_crc(stream) else 0
        chunks = []
        while p < len(b):
            s = p
            p += 1
            n, p = read_varint(b, p)
            ps, pe = p, p + n
            if pe + crc_width > len(b):
                return chunks
            chunks.append((s, ps, pe, pe + crc_width))
            p = pe + crc_width
        return chunks
    except IndexError:
        return None


def byte_edit(rng, b, lo, hi):
    if hi <= lo or hi > len(b):
        return
    i = rng.randrange(lo, hi)
    m = rng.randrange(9)
    if m == 0:
        b[i] ^= 1 << rng.randrange(8)
    elif m == 1:
        b[i] = rng.randrange(256)
    elif m == 2:
        b[i] = rng.choice([0, 1, 0x7F, 0x80, 0xFF, 0xFE])
    elif m == 3:
        b.insert(i, rng.randrange(256))
    elif m == 4:
        del b[i]
    elif m == 5:
        n = rng.randrange(1, 10)
        b[i:i] = bytes([0xFF] * (n - 1) + [0x7F])
    elif m == 6:
        n = min(rng.randrange(1, 17), len(b) - i)
        b[i + n:i + n] = b[i:i + n]
    elif m == 7:
        n = min(rng.randrange(1, 33), len(b) - i)
        del b[i:i + n]
    else:
        b[i] = (b[i] + rng.randrange(1, 4)) & 0xFF


def mutate(rng, base, other):
    b = bytearray(base)
    lay = layout(bytes(b))
    mode = rng.randrange(10)
    n = rng.randrange(1, 5)
    if mode == 0 or not lay and mode > 3:
        for _ in range(n):
            byte_edit(rng, b, 0, len(b))
    elif mode == 1:
        del b[rng.randrange(len(b) + 1):]
    elif mode == 2 and other:
        i = rng.randrange(len(b)) if b else 0
        j = rng.randrange(len(other))
        b[i:i] = other[j:j + rng.randrange(65)]
    elif mode == 3:
        off = len(FILE_MAGIC) if b[:1] == b"\x89" else 0
        for _ in range(n):
            byte_edit(rng, b, off, min(off + 12, len(b)))
    elif mode == 4 and lay:
        s, _, _, e = rng.choice(lay)
        seg = bytes(b[s:e])
        at = len(b) if rng.randrange(2) == 0 else rng.choice(lay)[0]
        b[at:at] = seg
    elif lay:
        s, ps, pe, e = rng.choice(lay)
        payload = bytearray(b[ps:pe])
        for _ in range(n):
            byte_edit(rng, payload, 0, len(payload))
        chunk = bytearray([b[s]]) + varint(len(payload)) + payload
        if e != pe:
            chunk += crc16(bytes(chunk)).to_bytes(2, "big")
        b[s:e] = chunk
    return bytes(b)


def run_one(data, tmp_png):
    """Return None when the input is handled, else (kind, exc_text, location)."""
    signal.alarm(10)
    try:
        for policy in ("reject", "best-effort"):
            try:
                doc = decode(data, policy=policy)
            except ValueError:
                if policy == "reject":
                    continue
                return None
        try:
            render_png(doc, tmp_png, t=rng_t[0], page=rng_page[0])
        except ValueError:     # a clear refusal (no canvas, canvas too large, template CRC)
            pass
        return None
    except Timeout:
        return ("hang", "timeout over 10 s", "timeout")
    except MemoryError:
        return ("memory", "MemoryError over the 2 GiB cap", "memory")
    except RecursionError:
        tb = traceback.extract_tb(sys.exc_info()[2])[-1]
        return ("crash", "RecursionError", f"{Path(tb.filename).name}:{tb.lineno}")
    except KeyError as e:
        if "not cached" in str(e):   # documented: a field-values message needs its template cached first
            return None
        tb = traceback.extract_tb(sys.exc_info()[2])[-1]
        return ("crash", f"KeyError: {e}", f"{Path(tb.filename).name}:{tb.lineno}")
    except Exception as e:  # noqa: BLE001
        tb = traceback.extract_tb(sys.exc_info()[2])[-1]
        return ("crash", f"{type(e).__name__}: {e}", f"{Path(tb.filename).name}:{tb.lineno}")
    finally:
        signal.alarm(0)


rng_t = [0.0]
rng_page = [0]


def main():
    secs, seed, outdir = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    dirs = [Path(d) for d in sys.argv[4:]] or [ROOT / "samples", ROOT / "scribe" / "samples"]
    outdir.mkdir(parents=True, exist_ok=True)
    files = sorted(p for d in dirs for p in d.rglob("*.sbrd"))
    corpus = [p.read_bytes() for p in files]
    print(f"corpus: {len(corpus)} files", flush=True)
    resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))
    signal.signal(signal.SIGALRM, _alarm)
    rng = random.Random(seed)
    tmp_png = str(outdir / "tmp.png")
    seen = {}
    t0 = time.time()
    execs = 0
    while time.time() - t0 < secs:
        data = mutate(rng, rng.choice(corpus), rng.choice(corpus))
        rng_t[0] = rng.choice([0.0, rng.random() * 20])
        rng_page[0] = rng.randrange(3)
        execs += 1
        res = run_one(data, tmp_png)
        if res:
            kind, text, loc = res
            key = (kind, loc, text.split(":")[0])
            if key not in seen:
                path = outdir / f"{kind}-{seed}-{execs}.sbrd"
                path.write_bytes(data)
                seen[key] = [1, path, text]
                print(f"{kind.upper()} {loc} {text[:160]}\n   saved {path}", flush=True)
            else:
                seen[key][0] += 1
    print(f"execs {execs} in {time.time() - t0:.0f}s; unique failures {len(seen)}")
    for (kind, loc, _), (n, path, text) in sorted(seen.items(), key=lambda kv: -kv[1][0]):
        print(f"{n:6}x {kind} {loc}: {text[:120]}  -> {path}")


if __name__ == "__main__":
    main()
