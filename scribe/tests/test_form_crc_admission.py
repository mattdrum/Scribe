import pytest

from scribe import format as F
from scribe.render import Interpreter
from scribe.svgio import SvgBackend


def test_form_crc_is_admitted_once_per_installed_template(monkeypatch):
    a = F.Chunk("T", tid=7, w=80, h=40, ops=[("RECT", (1, 1), 8, 8)])
    b = F.Chunk("T", tid=7, w=80, h=40, ops=[("RECT", (2, 1), 8, 8)])
    a_ref = F.Chunk("F", tid=7, tcrc=F.template_crc(a))
    b_ref = F.Chunk("F", tid=7, tcrc=F.template_crc(b))
    calls = []
    real_crc = F.template_crc
    def tracked(template, *, fuel=None):
        assert fuel is not None
        before = fuel.remaining
        result = real_crc(template, fuel=fuel)
        assert fuel.remaining < before
        calls.append(id(template))
        return result
    monkeypatch.setattr(F, "template_crc", tracked)
    doc = F.Doc()
    doc.extend([a, a_ref, a_ref, b, b_ref, b_ref])
    Interpreter(SvgBackend()).run(doc)
    assert calls == [id(a), id(b)]


def test_template_crc_refuses_before_serializing_if_unfunded(monkeypatch):
    template = F.Chunk("T", tid=7, w=80, h=40)
    def must_not_serialize(_template):
        pytest.fail("serialization attempted without fuel")
    monkeypatch.setattr(F, "chunk_payload", must_not_serialize)
    with pytest.raises(F.ReceiveWorkLimit):
        F.template_crc(template, fuel=F.ReceiveFuel(1))
