"""F01 content parity: verify text actually submitted to the Python renderer."""
import json
from pathlib import Path

import pytest

from scribe import format as F
from scribe.render import Interpreter
from scribe.svgio import SvgBackend

CASES = json.loads((Path(__file__).resolve().parents[2] /
                    "conformance/app-completeness/typed-form.json").read_text())


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["name"])
def test_boxed_typed_form_content(case, monkeypatch, tmp_path):
    # Check only the known bundled dictionaries, independent of local installs.
    monkeypatch.setenv("SCRIBE_DICT_CACHE", str(tmp_path))
    first = bytes.fromhex(case["file_hex"])
    doc = F.decode(first)
    painted = []

    class Probe(Interpreter):
        def text_raw(self, st, x, y, text, color, **kwargs):
            if 15 < y <= 1500 and x > 12:
                painted.append((x, y, text))
            super().text_raw(st, x, y, text, color, **kwargs)

    view = Probe(SvgBackend(hershey_paths=True))
    view.run(doc)
    joined = " ".join(text for _, _, text in painted)
    for expected in case["expected"]:
        assert expected in joined
    for absent in case.get("absent", ()):
        assert absent not in joined
    if "width_notice" in case:
        assert any(case["width_notice"] in note for note in view.incomplete)
    if "notice" in case:
        assert any(case["notice"] in note for note in view.incomplete)
        assert not view.form_records
    else:
        assert view.form_records[0].values == case["values"]
        if case["name"] == "field-report":
            ys = {text: y for _, y, text in painted}
            assert next(y for _, y, t in painted if t.startswith("All mock kits")) < next(y for _, y, t in painted if t.startswith("The third yellow"))
            message_baselines = [y for x, y, _ in painted
                                 if x > 100 and next(y for _, y, t in painted if t.startswith("All mock kits")) <= y < ys["8. Approved by: Name"]]
            assert len(set(message_baselines)) >= 3  # Explicit break plus wrap.
    assert F.encode(doc) == first
