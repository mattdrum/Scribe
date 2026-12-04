"""Timestamped stereo PCM16 baseband I/Q captures for the file modem."""
import json
from pathlib import Path
import tempfile
import wave

import numpy as np

from .phy import RATE


FORMAT = {"format": "quill-iq-v1", "rate_hz": RATE, "center_hz": 0, "channels": "I,Q"}
MAX_SAMPLES = 60 * RATE


def write_capture(path, first, samples):
    path = Path(path)
    if path.exists():
        raise ValueError("capture destination already exists")
    if type(first) is not int or first < 0:
        raise ValueError("invalid first sample tick")
    if samples.ndim != 1 or not 0 < len(samples) <= MAX_SAMPLES:
        raise ValueError("expected a single sample stream of up to 60 seconds")
    if not np.isfinite(samples).all():
        raise ValueError("non-finite samples")

    scale = 30000 / max(1., abs(samples).max())
    pcm = np.rint(scale * np.column_stack((samples.real, samples.imag))).astype("<i2")
    blocks = [[first + i, min(1024, len(samples) - i)] for i in range(0, len(samples), 1024)]
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp) / "capture"
        stage.mkdir()
        with wave.open(str(stage / "samples.wav"), "wb") as wav:
            wav.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            wav.writeframes(pcm.tobytes())
        meta = {**FORMAT, "blocks": blocks}
        (stage / "index.json").write_text(json.dumps(meta, indent=2) + "\n")
        stage.rename(path)


def read_capture(path):
    path = Path(path)
    meta = json.loads((path / "index.json").read_text())
    if not isinstance(meta, dict) or any(meta.get(k) != v for k, v in FORMAT.items()):
        raise ValueError("unsupported capture format")
    blocks = meta.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        raise ValueError("missing timestamped blocks")

    first = expected = None
    for block in blocks:
        if (not isinstance(block, list) or len(block) != 2
                or any(type(x) is not int for x in block)):
            raise ValueError("invalid timestamp block")
        tick, count = block
        if tick < 0 or count <= 0:
            raise ValueError("invalid timestamp or sample count")
        if first is None:
            first = tick
        elif tick != expected:
            raise ValueError(f"sample discontinuity: expected tick {expected}, got {tick}")
        expected = tick + count

    count = expected - first
    with wave.open(str(path / "samples.wav"), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (2, 2, RATE):
            raise ValueError("WAV must contain 2 kHz stereo PCM16 I/Q")
        if wav.getnframes() > MAX_SAMPLES:
            raise ValueError("M1 supports up to one 60 s grant per capture")
        if wav.getnframes() != count:
            raise ValueError("sample count mismatch between index and WAV")
        raw = wav.readframes(count)
        if len(raw) != 4 * count:
            raise ValueError("truncated WAV samples")
    iq = np.frombuffer(raw, dtype="<i2").reshape(-1, 2).astype(float) / 32768
    return first, iq[:, 0] + 1j * iq[:, 1]
