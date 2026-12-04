"""Fail CI on any per-template or same-input alpha size regression. Counts complete TPLREF payloads."""
import json

from alpha_slot_budget import ROOT, payload_budget
from inventory_tplref import inventory
from scribe import slots, templates, tplref


def check():
    budgets = json.loads((ROOT / "spec/library/alpha-slot-budgets.json").read_text())
    if set(budgets) != set(templates.TEMPLATES):
        raise ValueError("every template must have an independently reviewed alpha budget")
    failures = []
    checked = 0

    def measure(name, ref, ceiling=None):
        nonlocal checked
        baseline = payload_budget(ref)
        if baseline is None:
            raise ValueError(f"{name}: missing alpha comparator")
        if ceiling is not None:
            baseline = min(ceiling, baseline)
        actual = len(tplref.encode(ref))
        checked += 1
        if actual > baseline:
            failures.append(f"{name}: {actual} B exceeds {baseline} B by {actual-baseline} B")

    _, messages = inventory()
    canonical = {f"samples/starter/templates/{name}/{name}.ref.sbrd": name for name in budgets}
    if canonical.keys() - messages.keys():
        raise ValueError("missing shipped reference for an alpha budget")
    for path, payloads in messages.items():
        for raw in payloads:
            ref = tplref.decode(raw)
            if ref.unknown_slots or tplref.encode(ref) != raw:
                raise ValueError(f"{path}: cannot verify the original field values and exact bytes")
            measure(path, ref, budgets.get(canonical.get(path)))
    starter_vectors = json.loads((ROOT / "spec/starter/vectors.json").read_text())
    for v in starter_vectors["tplref"]:
        raw = bytes.fromhex(v["payload_hex"])
        ref = tplref.decode(raw)
        if tplref.encode(ref) != raw:
            raise ValueError(f"{v['name']}: reference vector and writer disagree")
        measure(v["name"], ref)
    for name, template in templates.TEMPLATES.items():
        for _, (slot, typ, _label, example) in slots.SLOTS.items():
            value = templates.EX_QSOS[:1] if typ == "qsos" else example
            measure(f"{name}/{slot}", tplref.TplRef(template["id"], slots={slot: value}))

    for label, values in (
        ("pass_utc midnight", {"pass_utc": "0000"}),
        ("compressed text", {"message": "Riverbend radio club"}),
        ("custom mode", {"mode": "Field test"}),
        ("mixed text", {"message": "Renée", "greeting": "Riverbend radio club"}),
    ):
        measure(label, tplref.TplRef(5, slots=values))
    return checked, failures


if __name__ == "__main__":
    checked, failures = check()
    print(f"{checked - len(failures)}/{checked} template and input budgets passed.")
    if failures:
        raise SystemExit("\n".join(failures))
