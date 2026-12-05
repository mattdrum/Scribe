from pathlib import Path
import unittest

from scribe import asm, format as F, render, svgio


class CompletenessPages(unittest.TestCase):
    def test_report_f04_page_content_and_links(self):
        root = Path(__file__).resolve().parents[2] / "conformance/completeness"
        data = (root / "f04-multipage.sbrd").read_bytes()
        self.assertEqual(asm.assemble((root / "f04-multipage.asm").read_text()), data)
        doc = F.decode(data)
        self.assertEqual(len(doc), 7)
        self.assertEqual([(c.page, c.title) for c in doc if c.type == "G"], [(9, "Chart"), (4, "Notes")])
        draw = [c.ops for c in doc if c.type == "D"]
        self.assertIn(["Paper lamps", "7"], next(op[2][3] for op in draw[0] if op[0] == "TABLE"))
        self.assertEqual(next(op for op in draw[2] if op[0] == "QR")[-1], "https://example.invalid/aurora")
        record = next(op for c in doc if c.type == "r" for op in c.ops if op[0] == "DATASET")
        self.assertEqual(record[-1], [("lamps", [7, 8, 12])])
        labels = {0: "Depot inventory", 9: "Supply counts", 4: "Dépôt de l’Aurore"}
        for page, link_dest in ((0, "9"), (9, "4"), (4, "0")):
            backend = svgio.SvgBackend()
            viewer = render.Interpreter(backend, page=page)
            viewer.run(doc)
            svg = backend.svg()
            for other, label in labels.items():
                if page == other:
                    self.assertIn(label, svg)
                else:
                    self.assertNotIn(label, svg)
            self.assertEqual([(action, dest) for _, _, action, dest in viewer.links], [(1, link_dest)])
