"""Executable readings of the V1 decision vectors (policy, independent of UI/storage)."""
import hashlib
import json
from pathlib import Path

import pytest


VECTORS = json.loads((Path(__file__).resolve().parents[2] /
                      "conformance/security/quarantine-policy.json").read_bytes())
ITEMS = VECTORS["fixtures"]


def test_defaults_and_fixture_identities():
    assert VECTORS["defaults"] == {"max_bytes": 64 * 1024**2, "max_items": 1000,
                                  "retention_days": 30, "eviction": "oldest_unpinned_first"}
    for item in ITEMS.values():
        data = bytes.fromhex(item["bytes_hex"])
        assert (hashlib.sha256(data).hexdigest(), len(data)) == (item["sha256"], item["size"])
        assert item["source"]


@pytest.mark.parametrize("v", VECTORS["admission"], ids=lambda v: v["name"])
def test_admission(v):
    item = ITEMS[v["item"]]
    identity = {"hash": item["sha256"], "size": item["size"], "source": item["source"]}
    displayed = {k: identity[k] for k in v["warning"]}
    for k, val in v.get("display_values", {}).items():
        displayed[k] = ITEMS[val]["sha256"] if k == "hash" else val
    if v["trusted_match"]:
        decision = "canonical"
    elif v["action"] == v["item"] and displayed == identity:
        decision = "provisional"
    else:
        decision = "quarantine"
    assert decision == v["expected"]


@pytest.mark.parametrize("v", VECTORS["storage"], ids=lambda v: v["name"])
def test_storage(v):
    policy = VECTORS["defaults"] | v["settings"]
    kept = {s["item"] for s in v["items"]}
    evicted = []
    eligible = sorted((s for s in v["items"] if not s["pinned"]),
                      key=lambda s: s["age_days"], reverse=True)
    for entry in eligible:
        used = sum(ITEMS[item]["size"] for item in kept)
        if (entry["age_days"] <= policy["retention_days"] and used <= policy["max_bytes"]
                and len(kept) <= policy["max_items"]):
            break
        kept.remove(entry["item"])
        evicted.append(entry["item"])
    assert kept == set(v["expected_kept"])
    assert evicted == v["expected_evicted"]


@pytest.mark.parametrize("v", VECTORS["conflicts"], ids=lambda v: v["name"])
def test_conflict_requires_choice_even_with_precedence(v):
    held = {c["item"] for c in v["claims"]}
    tiers = [sorted({c["item"] for c in v["claims"] if c["trust"] == trust})
             for trust in ("user_pin", "signed", "other")]
    assert len(held) > 1 and sorted(held) == v["held_before_choice"]
    assert [tier for tier in tiers if tier] == v["expected_tiers"]
    assert (v["user_choice"] if v["user_choice"] in held else None) == v["expected_selected"]
