"""Measure receiver-only layering on existing SCRIBE bytes; no new wire format."""
import argparse
import json
import sys
from pathlib import Path


def run(repo):
    sys.path[0:0] = [str(repo / "tools"), str(repo / "scribe")]
    from check_slot_budgets import check
    from scribe import format as wire, tplref
    from scribe.refs import message_id

    cases = []
    checked, failures = check(cases)
    if failures or checked != 1281 or len(cases) != checked:
        raise SystemExit(f"Official gate: {checked-len(failures)}/{checked}; {len(failures)} failures")

    def project(ref):
        # Receiver-side only; this creates a presentation, not a wire record.
        title, values, notice = tplref.fallback_lines(ref, pack=None)
        if not title or not notice or not all(isinstance(v, str) for v in values):
            raise AssertionError("Missing textual projection")
        return title, values, notice

    delta = []
    for row in cases:
        base = bytes.fromhex(row["hex"])
        same_input = tplref.decode(base)
        before = tplref.encode(same_input)
        project(same_input)
        after = tplref.encode(same_input)
        if base != before or before != after:
            raise AssertionError(f"Canonical slot mismatch in {row['name']}")
        delta.append(len(after) - len(before))

    corpus = {}
    for path in sorted((repo / "conformance" / "valid").glob("*.sbrd")):
        original = path.read_bytes()
        doc = wire.decode(original, policy="best-effort")
        canonical_before = wire.encode(doc)
        overview = tuple((chunk.type, len(chunk.ops)) for chunk in doc)
        for ref in tplref.find(doc):
            project(ref)
        canonical_after = wire.encode(doc)
        if not overview or canonical_before != canonical_after:
            raise AssertionError(f"Canonical corpus mismatch: {path.name}")
        corpus[path.name] = {"original_file_B": len(original),
                             "canonical_file_B": len(canonical_after),
                             "canonical_layer_delta_B": 0,
                             "raw_roundtrip_equal": original == canonical_after,
                             "original_id8_preserved_by_reencode": message_id(original, 8) == message_id(canonical_after, 8)}
    return {"gate_passed": checked, "slot_exact_matches": len(delta),
            "slot_max_delta_B": max(delta), "slot_sum_delta_B": sum(delta),
            "valid_corpus": corpus}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    print(json.dumps(run(parser.parse_args().repo.resolve()), indent=2))
