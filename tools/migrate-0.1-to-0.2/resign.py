#!/usr/bin/env python3
# One-time, archived, unsupported SCRIBE 0.1 to 0.2 owner re-sign hook.
import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from migrate import run
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def main():
    parser = argparse.ArgumentParser(description="Verify ownership and re-sign converted cards locally.")
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        data = args.key.read_bytes()
        if len(data) == 32:
            key = Ed25519PrivateKey.from_private_bytes(data)
        else:
            key = serialization.load_pem_private_key(data, password=None)
        if not isinstance(key, Ed25519PrivateKey):
            raise ValueError()
    except (ValueError, OSError, TypeError):
        parser.exit(1, "Could not load an Ed25519 private key.\n")
    del data
    try:
        if any(p.resolve() == args.key.resolve() for p in args.paths):
            raise ValueError("private key cannot be used as a card")
        result = run(args.paths, out=args.out, key=key, protected=(args.key.resolve(),))
        return int(result["counts"]["pass"] != len(result["cards"]))
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    sys.exit(main())
