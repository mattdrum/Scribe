#!/usr/bin/env python3
"""Fail if tracked files still contain a real station callsign, town, or grid.

The About page and the elevation-crop credit may name the public-domain SRTM
tile. This reads the tracked tree only, not git history or other git metadata.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Case-insensitive. The grid needle also matches its subsquare forms.
# Pieces are joined so this file does not itself contain the denied strings.
NEEDLES = ("k4" + "mbd", "chu" + "ckey", "em" + "86")
ALLOW = {
    "web/licenses.html",
    "scribe/layers/dem/README.md",
    # Project identity on the About page, not a sample station.
    "docs/wiki/About.md",
}


def main():
    listed = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    paths = [p.decode() for p in listed.split(b"\0") if p]
    hits = []
    for rel in paths:
        lower = rel.lower()
        if rel in ALLOW:
            continue
        for needle in NEEDLES:
            if needle in lower:
                hits.append(f"{rel} (path)")
                break
        path = ROOT / rel
        if path.is_symlink():
            data = path.readlink().as_posix().encode()
        elif path.is_file():
            data = path.read_bytes()
        else:
            continue
        folded = data.lower()
        for needle in NEEDLES:
            if needle.encode() in folded:
                hits.append(f"{rel} (contents)")
                break
    if hits:
        sys.exit("personal station data is still in the tree:\n" + "\n".join(hits))
    print(f"privacy check passed ({len(paths)} tracked files)")


if __name__ == "__main__":
    main()
