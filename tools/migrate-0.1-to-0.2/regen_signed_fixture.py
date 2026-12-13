#!/usr/bin/env python3
"""Regenerate web/smoke/fixtures/W1QTH-signed-mesh.sbrd as a 0.2 card signed with the public demo key.

The alpha fixture was signed with a throwaway test key that nobody holds, so it cannot be re-signed by an
owner. Matthew has no personal signing key and will not make one before the final v1 library. This script
re-signs the alpha card with the demo key (same signer name, same full-key form, same signed prefix) and
runs it through migrate.py, whose normal path converts it, re-signs it with the demo key and verifies it.
Run it from the repository root on the alpha fixture. It rewrites the fixture and its .sha256 file.
"""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
sys.path.insert(0, str(HERE))

from scribe import format as F, records  # noqa: E402
from migrate import DEMO, frames  # noqa: E402

FIXTURE = ROOT / "web/smoke/fixtures/W1QTH-signed-mesh.sbrd"


def main():
    raw = FIXTURE.read_bytes()
    alpha = F.decode(raw)
    if getattr(alpha, "grammar", None) == 2:
        sys.exit("the fixture is already converted")
    stream = F.as_stream(raw)
    resigned = None
    for c, (_, start, _) in zip(alpha, frames(raw), strict=True):
        for j, op in enumerate(c.ops if c.type == "r" else []):
            if op[0] == "SIG":
                c.ops[j] = records.sign_stream(stream[:start], DEMO, op[2], full_key=len(op[3]) == 32)
                resigned = (c, op[2])
    if resigned is None:
        sys.exit("no signature in the fixture")
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp) / "src", Path(tmp) / "out"
        src.mkdir()
        # The alpha stream before the signature chunk is unchanged, so the new signature verifies over it.
        sig_start = next(start for c, (_, start, _) in zip(alpha, frames(raw), strict=True) if c is resigned[0])
        (src / FIXTURE.name).write_bytes(raw[:len(F.FILE_MAGIC)] + stream[:sig_start] + F.frame_chunk(resigned[0]))
        run = subprocess.run([sys.executable, str(HERE / "migrate.py"), str(src), "--out", str(out)],
                             capture_output=True, text=True, cwd=ROOT)
        if run.returncode or not run.stdout.startswith("pass 1,"):
            sys.exit(run.stdout + run.stderr)
        wire = (out / FIXTURE.name).read_bytes()
    result = records.verify_stream(F.as_stream(wire), {})
    assert getattr(F.decode(wire), "grammar", None) == 2 and result and all(ok for _, ok in result), result
    FIXTURE.write_bytes(wire)
    FIXTURE.with_name(FIXTURE.name + ".sha256").write_text(f"{hashlib.sha256(wire).hexdigest()}  {FIXTURE.name}\n")
    print(f"{FIXTURE.relative_to(ROOT)}: {len(raw)} -> {len(wire)} bytes, signer {resigned[1]}, demo key")


if __name__ == "__main__":
    main()
