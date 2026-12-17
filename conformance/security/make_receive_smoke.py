"""Generate a small, valid receive test stream. No stress or malformed data."""
import json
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


def budget_outcomes(wire, policy):
    """Measure this reader's own cost, then replay the identical healthy bytes."""
    full = F.ReceiveFuel()
    F.decode(wire, policy=policy, _fuel=full)
    spent = F.MAX_RECEIVE_WORK - full.remaining
    assert spent > 1 and not full.exhausted
    rows = []
    for allowance in (spent, spent - 1):
        fuel = F.ReceiveFuel(allowance)
        doc = F.decode(wire, policy=policy, _fuel=fuel)
        assert fuel.remaining == 0 and not doc.undecodable
        rows.append({
            "denied": fuel.exhausted,
            "warnings": [F.RECEIVE_WORK_NOTE in note for note in doc.warnings],
            "chunks": [chunk.type for chunk in doc],
            "drawings": [[c.pass_, [op[0] for op in c.ops]] for c in doc if c.type == "D"],
        })
    return rows


if __name__ == "__main__":
    wire = make_wire()
    if sys.argv[1:] == ["--budget-outcomes"]:
        print(json.dumps({"wire": wire.hex(), "strict": budget_outcomes(wire, "reject"),
                          "best_effort": budget_outcomes(wire, "best-effort")}))
    else:
        sys.stdout.buffer.write(wire)
