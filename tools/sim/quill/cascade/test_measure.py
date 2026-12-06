from pathlib import Path
import subprocess
import sys
import wave

import numpy as np
import pytest

from profiles import interpolate_curve, load_curve

HERE = Path(__file__).parent


def recording(path, offsets, stereo=False):
    t = np.arange(8000) / 8000
    with wave.open(str(path), "wb") as f:
        f.setparams((2 if stereo else 1, 2, 8000, 0, "NONE", ""))
        for hz in offsets:
            tone = np.exp(2j * np.pi * (1000 + hz) * t)
            samples = np.stack((tone.real, tone.imag), axis=1) if stereo else tone.real
            f.writeframes(np.rint(16000 * samples).astype("<i2").tobytes())


def test_reference_sign_coverage_and_fade(tmp_path):
    rig, ref = tmp_path / "a.wav", tmp_path / "b.wav"
    recording(rig, [0, -1, -2, -3])
    recording(ref, [1, 1, 1, 1], True)
    output = subprocess.check_output(
        [sys.executable, HERE / "measure.py", rig, "--reference", ref, "--min-seconds", "4"]
    )
    path = tmp_path / "curve.csv"
    path.write_bytes(output)
    trace = load_curve(path)
    np.testing.assert_allclose(interpolate_curve(trace, np.array([0.5, 1.5, 3.5])), [1, 2, 4], atol=0.01)
    with pytest.raises(ValueError):
        interpolate_curve(trace, np.array([-0.1]))
    trace[1][2] = np.nan
    with pytest.raises(ValueError):
        interpolate_curve(trace, np.array([2.0, 3.0]))
