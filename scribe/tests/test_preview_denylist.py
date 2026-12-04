"""Keep personal preview data out of tracked paths and asset contents."""
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DENYLIST = re.compile(b"K4MBD|Chuckey|Drummonds|EM86pe", re.IGNORECASE)
COPYRIGHT = b"   Copyright 2026 Matthew Drummonds"


def test_no_personal_preview_data():
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    matches = []
    for name in tracked.split(b"\0"):
        if not name:
            continue
        path = ROOT / os.fsdecode(name)
        if path == Path(__file__).resolve():
            continue
        if DENYLIST.search(name):
            matches.append(f"{os.fsdecode(name)} (path)")
        data = os.fsencode(os.readlink(path)) if path.is_symlink() else path.read_bytes()
        if name == b"LICENSE":
            lines = data.split(b"\n")
            if COPYRIGHT in lines:
                lines.remove(COPYRIGHT)
            data = b"\n".join(lines)
        if DENYLIST.search(data):
            matches.append(f"{os.fsdecode(name)} (contents)")
    assert not matches, "\n" + "\n".join(matches)
