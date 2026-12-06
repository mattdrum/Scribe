"""Check manifest bookkeeping. Does not run or qualify a decoder."""
from collections import Counter
import csv
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = "https://github.com/mattdrum/Scribe/blob/8f76abfec1c27b409e74d3259644c4fde3b1384c/spec/appendix-opcodes.md#L"


def main():
    appendix = (ROOT / "spec/appendix-opcodes.md").read_text().splitlines()
    expected = {}
    for line_num, line in enumerate(appendix, 1):
        match = re.fullmatch(r"\| `0x([\dA-F]{2})` \| `([^\x60]+)` \| `([^\x60]*)` \|", line)
        if match and int(match[1], 16) <= 0xDF:
            expected[match[1]] = (match[2], "" if match[3] == "—" else match[3], line_num)
    listings = {}
    for name in ("vectors.json", "alpha-scopes.json"):
        for row in json.loads((ROOT / "spec/vectors" / name).read_text()):
            for op in set(re.findall(r"^\s*([A-Z][A-Z0-9_]*)\b", row.get("asm", ""), re.M)):
                listings.setdefault(op, set()).add(f"{name}#{row['name']}")
    with (HERE / "native-opcodes.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 133 and {r["opcode"] for r in rows} == set(expected)
    assert Counter(r["audit_class"] for r in rows) == {"unattested": 54, "summary_only": 54, "explicit": 25}
    ids = []
    for row in rows:
        code = row["opcode"]
        name, fields, line_num = expected[code]
        assert (row["name"], row["fields_as_listed"], row["source"]) == (name, fields, PIN + str(line_num)), row
        known = sorted(listings.get(name, ()))
        assert row["existing_spec_listings"] == ";".join(known)
        assert (row["audit_class"] == "explicit") == bool(known)
        assert row["phase4_status"] == ("oracle_review" if known else "planned")
        assert row["positive_case"] == f"OP-{code}-POSITIVE"
        assert row["edge_case"] == f"OP-{code}-EDGE"
        ids.extend((row["positive_case"], row["edge_case"]))
    assert len(set(ids)) == 266
    manifest = (HERE / "P4-VECTORS.md").read_text()
    families = re.findall(r"^\| ([A-Z]+-\d{2}) \|", manifest, re.M)
    assert len(families) == len(set(families))
    assert {"FMT-07", "FMT-08", "ID-01", "REG-01", "BND-07", "QA-02", "Q-02", "Q-05"} <= set(families)
    assert (HERE / "reply-binding/README.md").is_file()
    print(f"Manifest: {len(families)} unique rule families and 133 native rows (54 unattested, 54 summary-only, 25 listed).")


if __name__ == "__main__":
    main()
