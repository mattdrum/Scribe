#!/usr/bin/env python3
"""Bundle the recipe source entries in ascending kind order."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "spec/v02/lineart-library-17.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    entries = {}
    for path in sorted((ROOT / "spec/line-styles/recipes").glob("*.json")):
        entry = json.loads(path.read_bytes())
        kind = entry["kind"]
        if kind in entries or str(kind) != path.name.split("-")[0]:
            parser.error(f"duplicate or mismatched kind in {path.name}")
        entries[kind] = entry
    # Preserve let binding order within each entry.
    data = (json.dumps([entries[k] for k in sorted(entries)], separators=(",", ":")) + "\n").encode()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_bytes() != data:
            parser.exit(1, f"{OUTPUT.name} is stale\n")
    else:
        OUTPUT.write_bytes(data)
    print(f"{OUTPUT.name}: {len(entries)} entries")


if __name__ == "__main__":
    main()
