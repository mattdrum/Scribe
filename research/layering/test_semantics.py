"""Defensive synthetic IR tests, not wire conformance or device/render benchmarks."""
from dataclasses import replace
import unittest
from xml.etree import ElementTree
from semantics import F, Scene, describe, render, samples, fraction_scene, graph_scene, legacy_records


class LayerTests(unittest.TestCase):
    def test_lowering_corpus(self):
        keys = {scene.key for scene in samples()}
        self.assertEqual(keys, {"records", "maps", "charts", "forms", "math", "diagrams",
                                "telem-wx", "telem-hab", "telem-power", "metar", "taf",
                                "forecast", "weather-graphics", "station", "aprs", "triage"})
        for scene in samples():
            with self.subTest(scene=scene.key):
                orig = scene.fields
                rung, svg = render(scene, scene.requires)
                self.assertEqual(rung, 1)
                root = ElementTree.fromstring(svg)
                self.assertEqual(root.attrib["role"], "img")
                self.assertTrue(scene.ops)
                self.assertEqual(scene.fields, orig)
                self.assertEqual(render(scene, scene.requires), (rung, svg))

    def test_semantic_table_no_substitution(self):
        for scene in [s for s in samples() if s.requires]:
            for tables in ((), ["wrong-table-not-a-match"]):
                with self.subTest(scene=scene.key, tables=tables):
                    rung, svg = render(scene, tables)
                    self.assertEqual(rung, 2)
                    self.assertIn("Incomplete:", svg)
                    self.assertIn("code " if scene.key != "taf" else "FM", svg)
            self.assertEqual(render(scene, scene.requires)[0], 1)

    def test_unknown_semantics_only_typed_ordinals(self):
        for scene in samples():
            rung, svg = render(scene, known_semantics=False)
            self.assertEqual(rung, 3)
            self.assertIn(f"Unknown object {scene.key}", svg)
            self.assertIn("Field 1", svg)

    def test_source_changes_change_layout(self):
        first = fraction_scene((3,5,2), r"\frac{3+5}{2}")
        second = fraction_scene((3,5,4), r"\frac{3+5}{4}")
        self.assertIn("= 4", render(first)[1])
        self.assertIn("= 2", render(second)[1])
        self.assertNotEqual(first.ops, second.ops)
        a = graph_scene(("North","South"), (("North","South"),))
        b = graph_scene(("North","South"), ())
        self.assertGreater(len(a.ops), len(b.ops))

    def test_existing_record_type_presentation(self):
        data = legacy_records()
        self.assertEqual(len(data), 11)
        for i, scene in enumerate(data):
            self.assertEqual(render(scene, known_semantics=False)[0], 3 if i < 9 else 4)
            self.assertEqual(render(scene)[0], 1 if i < 9 else 4)

    def test_last_rungs(self):
        for scene, expected in (
            (Scene("opaque", "Audio", (), media_summary="Audio · 3.2 s · 480 B"), 4),
            (Scene("unknown", "Fallback", (), alt="Plain fallback"), 5),
            (Scene("123", "Unknown feature", ()), 6),
        ):
            rung, svg = render(scene, known_semantics=False)
            self.assertEqual(rung, expected)
            ElementTree.fromstring(svg)

    def test_gaps_not_plotted_as_zero(self):
        chart = next(scene for scene in samples() if scene.key == "charts")
        self.assertIn("NA", describe(chart.fields[1][1]))
        segments = [op[1] for op in chart.ops if op[0] == "polyline"]
        self.assertEqual([len(seg) for seg in segments], [3, 2])

    def test_escaping_and_inert_reference(self):
        test = Scene("example", "Text", (F("Label", "text", '<Rain & "wind">'),
                                        F("Ref", "reference", b"\x01\x02")))
        _, svg = render(test, known_semantics=False)
        ElementTree.fromstring(svg)
        self.assertIn("&lt;Rain &amp; &quot;wind&quot;&gt;", svg)
        self.assertIn("ref 0102", svg)
        self.assertNotIn("href=", svg)

    def test_semantics_not_reconstructed_from_layout(self):
        math = next(scene for scene in samples() if scene.key == "math")
        self.assertIn(r"\frac", describe(math.fields[0][1]))
        self.assertNotIn(r"\frac", render(math)[1])
        self.assertEqual(math.fields, replace(math, ops=()).fields)


if __name__ == "__main__":
    unittest.main()
