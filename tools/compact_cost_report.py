"""Compare alpha and ordinary keyed Git snapshots with the current shipped reference files."""
import json
import subprocess

from alpha_slot_budget import ROOT, alpha_text, payload_budget, ulen
from inventory_tplref import refs
from scribe import compact_slots, slots, tplref

ALPHA = "8baf77d288d40d54a0d05bffc50f25a5d484475b"
KEYED = "bc699676161e6e1b31bf2ffba7a5198130419739"


def archived(rev, path):
    return subprocess.check_output(["git", "show", f"{rev}:{path}"], cwd=ROOT)


def main():
    budgets = json.loads((ROOT / "spec/library/alpha-slot-budgets.json").read_text())
    print("| Card | Alpha slots / file | Keyed slots / file | Compact slots / file |")
    print("|---|---:|---:|---:|")
    breakdown = []
    for name, ceiling in budgets.items():
        path = f"samples/starter/templates/{name}/{name}.ref.sbrd"
        old, normal, current = archived(ALPHA, path), archived(KEYED, path), (ROOT / path).read_bytes()
        alpha, keyed, packed = (refs(b)[0] for b in (old, normal, current))
        a, k, p = (tplref.decode(raw) for raw in (alpha, keyed, packed))
        assert a.template == k.template == p.template and k.slots == p.slots
        assert len(alpha) == ceiling == payload_budget(a)
        assert len(packed) <= min(ceiling, payload_budget(p))
        print(f"| {name} | {len(alpha)} / {len(old)} | {len(keyed)} / {len(normal)} | {len(packed)} / {len(current)} |")
        if name not in ("holiday-l", "eyeball-l", "minimal-l"):
            continue
        fields = compact_slots.read_fields(slots.encode_slots(p.slots))
        keys = sum(ulen(f.slot_id << 2 | f.wire_class) - 1 for f in fields)
        prefixes = text = 0
        for f in fields:
            if f.wire_class == 2:
                assert slots.SLOTS[f.slot_id][1] == "str"
                prefix, size = alpha_text(f.value.decode())
                prefixes += ulen(len(f.value)) - prefix
                text += len(f.value) - size
        assert all(f.wire_class != 3 for f in fields)
        fixture = payload_budget(k) - len(alpha)
        assert len(keyed) - len(alpha) == fixture + keys + prefixes + text
        breakdown.append((name, keys, prefixes, 0, text, fixture, len(keyed)-len(alpha)))
    print("\n| Card | Keys | Length prefixes | Escapes | Text bodies | Fixture change | Total growth |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for row in breakdown:
        print("| " + " | ".join(map(str, row)) + " |")


if __name__ == "__main__":
    main()
