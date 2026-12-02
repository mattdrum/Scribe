#!/usr/bin/env python3
"""OPTIONAL receiver-side callsign -> name hint from YOUR OWN copy of the FCC ULS amateur database. Never required,
never sent, never bundled.

    # download l_amat.zip from https://www.fcc.gov/uls/transactions/daily-weekly (Amateur Radio Service, complete)
    unzip l_amat.zip EN.dat
    python tools/uls_hint.py EN.dat ~/.scribe/uls-names.json

Privacy notes (SPEC 30.7):
  * ULS is public record, but it is personal data (names, addresses). SCRIBE ships none of it and never puts a
    looked-up name on the air: the hint is shown only on the receiver's own screen, marked as a lookup, next to the
    callsign that was actually sent.
  * Only call sign, first name and last name are kept; addresses, FRNs and the rest of the record are dropped.
  * A licensee's name in ULS can be stale or a club/trustee; show it as "per FCC ULS", never as the sender's claim.
  * Delete the output file to remove the feature. Nothing else depends on it.

EN.dat is pipe-delimited; field 4 is the call sign, 8 first name, 10 last name (FCC ULS public access file definitions).
"""
import json
import sys
from pathlib import Path

CALL, FIRST, LAST = 4, 8, 10


def parse_line(line: str):
    f = line.rstrip("\r\n").split("|")
    if len(f) <= LAST or f[0] != "EN" or not f[CALL]:
        return None
    first, last = f[FIRST].strip().title(), f[LAST].strip().title()
    if not (first or last):
        return None
    return f[CALL].strip().upper(), " ".join(x for x in (first, last) if x)


def build(path):
    out = {}
    with open(path, encoding="latin-1") as fh:
        for ln in fh:
            r = parse_line(ln)
            if r:
                out[r[0]] = r[1]
    return out


def hint(call: str, table: dict):
    """'Name (per FCC ULS)' or None. Receiver side only."""
    n = table.get(call.upper().split("/")[0])
    return f"{n} (per FCC ULS)" if n else None


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    t = build(argv[0])
    Path(argv[1]).expanduser().write_text(json.dumps(t, separators=(",", ":")))
    print(f"{len(t)} calls -> {argv[1]} (local only; do not share or commit)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
