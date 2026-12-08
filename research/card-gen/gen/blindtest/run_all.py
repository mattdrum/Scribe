"""Run the guide section-5 verify loop (encode->decode->render(info=)->checks audit) for b1..b8."""
import importlib
import sys

sys.path.insert(0, ".")
from common import run_card, report  # noqa: E402


def main():
    results = []
    for i in range(1, 9):
        mod = importlib.import_module(f"blind_b{i}")
        try:
            res = run_card(f"b{i}", mod.build)
        except Exception as e:  # build/encode/render crash counts as a failed round
            res = {"name": f"b{i}", "bytes": 0, "incomplete": [f"EXC {e!r}"],
                   "warnings": [], "failures": [f"build raised {e!r}"],
                   "check_warnings": [], "png": None}
        results.append(res)
    report(results)


if __name__ == "__main__":
    main()
