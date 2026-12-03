"""The conformance vectors in conformance/ pass on the Python reference, and are up to date."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "conformance"))


def test_vectors_pass():
    import run
    n, failures = run.run()
    assert n >= 50
    assert not failures, "\n".join(failures)


def test_vectors_are_current():
    r = subprocess.run([sys.executable, str(ROOT / "conformance" / "build.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
