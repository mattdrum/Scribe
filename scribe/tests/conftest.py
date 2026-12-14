import pytest


@pytest.fixture
def missing_recipe_art(monkeypatch):
    """Check the mismatch and isolate the artwork compared by the pre-library vectors."""
    from scribe import libs, recipes, render
    finish = render.Interpreter._finish_document
    def missing(kind):
        monkeypatch.setattr(recipes, "library", lambda: {})
        message = libs.mismatch_notice(17, 1, extra=f"Recipe {kind} unavailable. Using plain stroke.")
        def finish_without_banner(interpreter, doc):
            assert interpreter.warnings == [message]
            interpreter.warnings.remove(message)
            finish(interpreter, doc)
        monkeypatch.setattr(render.Interpreter, "_finish_document", finish_without_banner)
    return missing
