from scribe import format as F
from scribe.render import Interpreter
from scribe.svgio import SvgBackend


def test_failed_drawing_object_does_not_discard_later_objects():
    class OneLocalFailure(SvgBackend):
        def __init__(self):
            super().__init__()
            self.failed = False

        def draw(self, *args, **kwargs):
            if (kwargs.get("kind") or (None,))[0] == "circle" and not self.failed:
                self.failed = True
                raise ValueError("local rendering failed")
            return super().draw(*args, **kwargs)

    doc = F.Doc()
    doc.extend([F.Chunk("H", w=80, h=70), F.Chunk("D", ops=[
        ("STROKE", 1), ("CIRCLE", (6, 8), 2), ("RECT", (40, 45), 10, 8),
    ])])
    be = OneLocalFailure()
    it = Interpreter(be)
    it.run(doc)
    assert be.failed
    assert any("CIRCLE" in notice for notice in it.incomplete)
    assert '<rect x="40" y="45"' in be.svg()
