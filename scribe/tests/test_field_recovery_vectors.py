"""The receiver-independent ADR 0052 known answers also run in the normal test suite."""
import runpy
from pathlib import Path

import pytest

CHECK = runpy.run_path(str(Path(__file__).resolve().parents[2] / "conformance/freeze/check_field_recovery.py"))


@pytest.mark.parametrize("case", CHECK["FIXTURES"]["cases"], ids=lambda c: c["name"])
def test_field_recovery_vector(case):
    assert CHECK["projection"](case) == case["expected"]


def test_comparison_rejects_a_moved_indicator():
    from copy import deepcopy

    case = next(c for c in CHECK["FIXTURES"]["cases"] if c["name"] == "out_of_range_middle")
    expected = {case["name"]: case["expected"]}
    moved = deepcopy(expected)
    moved[case["name"]]["rendered"][1]["ordinal"] = 0
    with pytest.raises(ValueError, match="out_of_range_middle"):
        CHECK["check_results"](expected, moved, "receiver")
