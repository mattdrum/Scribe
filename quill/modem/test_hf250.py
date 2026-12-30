"""Replay legacy length-only HF250 DATA and ACK PCM16 stage witnesses."""

import gzip
import json
from pathlib import Path

import numpy as np
import pytest

from . import hf250
from .station import Receiver
from .lanes import Reception

VECTORS = Path(__file__).parent / "fixtures/hf250-cascade"


@pytest.mark.parametrize("v", json.loads((VECTORS / "index.json").read_text()), ids=lambda v: v["stage"])
def test_shared_pcm16(v):
    assert v["header_format"] == "legacy-length-only"
    assert v["wire"] == {"compact DATA": 124, "ACK": 15}[v["legacy_context"]]
    pcm = np.frombuffer(gzip.decompress((VECTORS / v["file"]).read_bytes()), dtype="<i2")
    iq = pcm.astype(np.float64).view(np.complex128) / 32768.0
    out = hf250.receive(iq, v["wire"], v["binding"])
    assert (out.raw.hex() if out.raw is not None else None, out.stage, out.attempts, out.onset) == (
        v["hex"],
        v["stage"],
        v["attempts"],
        v["onset"],
    )
    if out.raw is not None:
        event = Receiver().accept(Reception(out.onset * 4, 4, out.raw, 0))
        assert event["kind"] == {"compact DATA": "data", "ACK": "ack"}[v["legacy_context"]]
    if out.stage == "marker":
        assert hf250.receive(iq, v["wire"], (2, 3)).raw is None


def test_caps():
    assert hf250.receive(np.zeros(53000), 124).attempts == 0
    assert hf250.receive(np.full(8000, np.nan), 15).attempts == 0
