"""Check shared ULEB64 standalone scalar answers against the Python reader."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe.format import R   # noqa: E402


def main():
    error = {"overflow": "varint overflow", "eof": "read past end"}
    rows = [row.split("\t") for row in Path(__file__).with_name("uleb64.tsv").read_text().splitlines()
            if row and not row.startswith("#")]
    for name, data, expected in rows:
        raw = bytes.fromhex(data)
        reader = R(raw)
        if expected in error:
            try:
                reader.u()
            except ValueError as exc:
                assert str(exc) == error[expected], (name, exc)
            else:
                raise AssertionError(name)
        else:
            assert reader.u() == int(expected) and reader.p == len(raw), name
    print(f"Python ULEB64 shared scalar vectors: {len(rows)} passed.")


if __name__ == "__main__":
    main()
