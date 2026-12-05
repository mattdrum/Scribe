import pytest

from scribe import format as F
from scribe import refs as R
from scribe import threadview as T
from scribe.builder import Builder


def _messages():
    store = R.Store()
    card = Builder(40, 24, bg="white")
    card.text(4, 14, "NET")
    parent = F.encode(card.build())
    root = store.add(parent, origin="N0SIM")
    for order, name in enumerate(("ACK", "QSL"), 1):
        child = Builder(40, 24, bg="white")
        child.text(4, 14, name)
        doc = R.with_refs(child.build(), [R.make_ref(parent, "reply")])
        store.add(F.encode(doc), origin="N1SIM", arrived=order)
    return store, root


def test_thread_card_is_admitted_before_rendering_source(monkeypatch):
    pytest.importorskip("cairo")
    store, root = _messages()
    real = T.render_png
    calls = []

    def counted(doc, **kwargs):
        calls.append(kwargs["size"])
        return real(doc, **kwargs)

    monkeypatch.setattr(T, "render_png", counted)
    monkeypatch.setattr(T, "MAX_THREAD_SOURCE_PIXELS", 40 * 24)
    image = T.render_thread(store, root, width=56)
    assert calls == [(40, 24)]  # the next row must not allocate a source
    assert image.width >= 56
    assert image.height == 2 * 14 + 24 + 22 + 16 + 16  # one card and a truncation footer


def test_thread_card_pixel_limit_includes_banner(monkeypatch):
    pytest.importorskip("cairo")
    store, root = _messages()
    _, reply = T.thread_messages(store, root)[1]
    monkeypatch.setattr(T, "MAX_CARD_PIXELS", 1500)
    view = T.render_message(store, reply)
    assert view.status == "reply" and view.banner
    assert view.image.width < 40
    assert view.image.width * view.image.height <= T.MAX_CARD_PIXELS
    assert T.CARD_NOTE in view.notices


def test_partial_context_does_not_claim_parent_is_missing_or_resolve_it(monkeypatch):
    pytest.importorskip("cairo")
    store, root = _messages()
    _, reply = T.thread_messages(store, root)[1]
    monkeypatch.setattr(T, "MAX_CONTEXT_MESSAGES", 1)
    view = T.render_message(store, reply)
    assert view.status == "orphan" and not view.missing
    assert "UNAVAILABLE IN PREVIEW" in view.banner[1]
    assert T.CUT_NOTE in view.notices


def test_thread_final_surface_budget_is_checked_before_child_thumbnail(monkeypatch):
    pytest.importorskip("cairo")
    store, root = _messages()
    real = T.render_png
    calls = []

    def counted(doc, **kwargs):
        calls.append(kwargs["size"])
        return real(doc, **kwargs)

    monkeypatch.setattr(T, "render_png", counted)
    monkeypatch.setattr(T, "MAX_THREAD_PIXELS", 110 * 85)
    result = T.render_thread(store, root, width=56)
    assert calls == []  # root row and reserved footer do not fit this test budget
    assert result.width * result.height <= T.MAX_THREAD_PIXELS
