"""A REPEAT whose whole expansion cannot fit in the step budget is refused before it runs.

Implementation-only: the wire format is unchanged. The two cards are Steward's, kept in
conformance/invalid (the Rust core has the same test in app/core/tests/repeat_budget.rs)."""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "conformance"))

import build as B  # noqa: E402
from scribe import render  # noqa: E402


def _timed(name):
    data = (ROOT / "conformance" / "invalid" / name).read_bytes()
    start = time.perf_counter()
    limited = B.render_limited(data)
    return limited, time.perf_counter() - start


def test_four_nested_repeats_are_refused_up_front():
    limited, took = _timed("render_repeat_budget_56b.sbrd")
    assert limited, "the refusal must say so"
    assert took < 1.0, f"refused in {took:.2f}s"  # 0.1 s on a laptop; CI gets slack


def test_two_nested_repeats_stop_at_the_drawing_limit():
    # 10^6 rectangles fit the step budget, so this one draws until the 100 000-command limit and
    # then stops turning. The drawing itself is the cost, so only the notice and a loose bound are checked.
    limited, took = _timed("render_repeat_budget_42b.sbrd")
    assert limited, "stopping must say so"
    assert took < 30, f"stopped in {took:.1f}s"


def test_repeat_cost_counts_nested_turns():
    rect = ["RECT", (0, 0), 1, 1]
    inner = ["REPEAT", 10, 0, 0, 0, [rect]]
    outer = ["REPEAT", 100, 0, 0, 0, [inner]]
    assert render._repeat_cost([rect], 10**9) == 1
    assert render._repeat_cost([inner], 10**9) == 1 + 10 * 2
    assert render._repeat_cost([outer], 10**9) == 1 + 100 * (1 + 21)
    assert render._repeat_cost([outer], 50) > 50  # stops adding once past the cap
