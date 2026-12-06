"""Real SBTP boundary packs for the two independent inclusive limits in Spec #131."""
import random

import brotli
import pytest

from scribe import format as F
from scribe import tplref


def archive(body):
    return b"SBTP\x01\x01" + brotli.compress(body, quality=1)


def template(padding=b""):
    ops = [("PRIV_F0", padding)] if padding else []
    return F.encode(F.Doc([F.Chunk("T", tid=1, w=8, h=8, ops=ops)]), header=False)


def entry(theme, data):
    w = F.W()
    w.u(1)
    w.u(theme)
    w.u(len(data))
    w.raw(data)
    return bytes(w.b)


@pytest.mark.parametrize("count", [4096, 4097])
def test_entry_limit(count):
    w = F.W()
    w.u(count)
    t = template()
    for theme in range(1, count + 1):
        w.raw(entry(theme, t))
    raw = archive(bytes(w.b))
    if count == 4096:
        assert set(tplref._load_sbtp_bytes(raw)) == {(1, i) for i in range(1, count + 1)}
    else:
        with pytest.raises(ValueError, match="entry count"):
            tplref._load_sbtp_bytes(raw)


@pytest.mark.parametrize("size", [4_194_304, 4_194_305])
def test_decoded_body_limit(size):
    # Use complete, independently checksummed templates with private ancillary
    # operations. Each archive fits the input limit, isolating the decoded-body limit.
    rng = random.Random(134)
    alphabet = bytes(i & 127 for i in range(256))
    body = bytearray([64])
    for theme in range(1, 64):
        body.extend(entry(theme, template(rng.randbytes(65000).translate(alphabet))))
    remaining = size - len(body)
    # All lengths in this last entry stay in the same three-octet ULEB range.
    probe = template(rng.randbytes(65536).translate(alphabet))
    overhead = len(entry(64, probe)) - 65536
    body.extend(entry(64, template(rng.randbytes(remaining - overhead).translate(alphabet))))
    assert len(body) == size
    raw = archive(bytes(body))
    assert len(raw) < 4_194_304
    if size == 4_194_304:
        assert len(tplref._load_sbtp_bytes(raw)) == 64
    else:
        with pytest.raises(ValueError, match="oversized"):
            tplref._load_sbtp_bytes(raw)
