"""Generate a small, valid receive test stream. No stress or malformed data."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scribe"))

from scribe import format as F
from scribe.builder import Builder


def make_wire():
    card = Builder(96, 64)
    card.table(2, 3, (22,), 9, (("one",),))
    with card.layer(1):
        card.table(2, 18, (22,), 9, (("two",),))
        with card.repeat(2, dx=12), card.repeat(2, dy=2):
            card.cur.add("NOP")
    return F.encode(card.build(), file=False)


if __name__ == "__main__":
    sys.stdout.buffer.write(make_wire())
