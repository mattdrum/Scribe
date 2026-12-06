#!/usr/bin/env python3
"""Set Android versionCode from the GitHub Actions run number.

0.1.0 already maps to versionCode 1000. Adding the run number keeps every
later build strictly newer without changing applicationId org.scribe.viewer.
"""
import json
import sys
from pathlib import Path

CONF = Path("app/src-tauri/tauri.conf.json")


def main():
    if len(sys.argv) != 2 or not sys.argv[1].isdigit() or int(sys.argv[1]) < 1:
        raise SystemExit("usage: android_version_code.py <github-run-number>")
    code = 1000 + int(sys.argv[1])
    if code > 2_100_000_000:
        raise SystemExit(f"versionCode {code} exceeds the Android limit")
    conf = json.loads(CONF.read_text())
    conf.setdefault("bundle", {}).setdefault("android", {})["versionCode"] = code
    CONF.write_text(json.dumps(conf, indent=2) + "\n")
    print(f"Android versionCode={code}; applicationId stays org.scribe.viewer")


if __name__ == "__main__":
    main()
