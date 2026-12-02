#!/usr/bin/env python3
"""Compatibility shim: the project was called VR1 before it became SCRIBE. Use scribe.py."""
import sys
from scribe.cli import main

if __name__ == "__main__":
    print("note: vr1.py is now scribe.py (SCRIBE); forwarding", file=sys.stderr)
    main()
