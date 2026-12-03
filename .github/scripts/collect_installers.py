"""Collect installable CI outputs and their SHA-256 digests for a pre-alpha build."""
import hashlib
import shutil
import sys
from pathlib import Path

root, output = map(Path, sys.argv[1:3])
extensions = set(sys.argv[3:])
# Tauri's Linux staging directory also contains the linuxdeploy build tools.
files = sorted(
    p for p in root.rglob("*")
    if p.is_file() and p.suffix in extensions and p.name.lower().startswith(("scribe_", "scribe-"))
)
if not files:
    raise SystemExit(f"No installers found under {root}")
output.mkdir(exist_ok=True, parents=True)
lines = []
for package in files:
    dest = output / package.name
    if dest.exists():
        raise SystemExit(f"Duplicate package name: {package.name}")
    shutil.copy2(package, dest)
    with dest.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    lines.append(f"{digest}  {dest.name}\n")
(output / "SHA256SUMS").write_text("".join(lines), encoding="ascii")
