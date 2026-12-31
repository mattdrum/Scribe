"""The conformance vectors in conformance/ pass on the Python reference, and are up to date."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def test_vectors_pass():
    from conformance import run
    n, failures = run.run()
    assert n >= 50
    assert not failures, "\n".join(failures)


def test_vectors_are_current():
    r = subprocess.run([sys.executable, str(ROOT / "conformance" / "build.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_baseline_digests():
    """BASELINE.md lists the SHA-256 of the files that define the reproducible baseline."""
    import hashlib
    import re
    text = (ROOT / "BASELINE.md").read_text()
    block = re.search(r"```digests\n(.*?)```", text, re.S).group(1)
    rows = [ln.split() for ln in block.strip().splitlines()]
    assert len(rows) >= 4
    for digest, rel in rows:
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == digest, f"{rel} changed: update BASELINE.md"
