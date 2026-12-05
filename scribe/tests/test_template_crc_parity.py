import json
from pathlib import Path

import pytest

from scribe import format as F
from scribe.render import Interpreter
from scribe.svgio import SvgBackend


SUITE = Path(__file__).resolve().parents[2] / "conformance/security/template-crc-parity.json"
VECTORS = json.loads(SUITE.read_text())["vectors"]
MISMATCH = "Form template is missing or does not match; this form is not drawn."


@pytest.mark.parametrize("vector", VECTORS, ids=lambda row: row["name"])
def test_received_template_crc_and_fill_binding(vector, monkeypatch):
    doc = F.decode(bytes.fromhex(vector["hex"]))
    template = next(c for c in doc if c.type == "T")
    assert template.received_tcrc == vector["received_tcrc"]

    def must_not_reencode(*args, **kwargs):
        pytest.fail("received template was re-encoded for CRC")

    monkeypatch.setattr(F, "template_crc", must_not_reencode)
    view = Interpreter(SvgBackend())
    view.run(doc)
    links = {entry[3] for entry in view.links}
    assert "https://example.invalid/Sibling" in links
    assert ("https://example.invalid/Template-label" in links) == vector["match"]
    assert "https://example.invalid/Obsolete-label" not in links
    assert (MISMATCH in view.incomplete) != vector["match"]


def test_form_values_do_not_escape_their_template_call():
    wires = json.loads(SUITE.with_name("form-field-scope.json").read_text())
    views = []
    for wire in wires:
        svg = SvgBackend()
        view = Interpreter(svg)
        view.run(F.decode(bytes.fromhex(wire)))
        assert any("Form field outside a matched template" in n for n in view.incomplete)
        assert {link[3] for link in view.links} == {"https://example.invalid/Sibling"}
        views.append(svg.svg())
    # Moving only the two out-of-scope objects must change no pixels.
    assert views[0] == views[1]
