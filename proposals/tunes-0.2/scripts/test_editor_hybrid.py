"""Checks for the editor hybrid rule: unchanged stock tune -> id; any note edit -> plain ops, silently."""
import unittest
import editor_hybrid as E
from tune_resolve import load_library, decode_ops_bytes
import tune_ref as T


class Hybrid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = load_library()

    def test_stock_is_id(self):
        p = E.TunePlacement.from_library(1)
        self.assertEqual(p.to_wire().hex(), "9501")

    def test_overrides_keep_id(self):
        p = E.TunePlacement.from_library(1)
        p.set_override(tempo=90, transpose=-3)
        w = p.to_wire()
        ref, _ = T.decode_ref(w)
        self.assertEqual((ref["op"], ref["id"], p.kind), ("TUNEX", 1, "stock"))

    def test_note_edit_converts_and_keeps_sound(self):
        p = E.TunePlacement.from_library(1)
        stock = p.resolved_events(self.lib)
        p.change_pitch(0, 67, self.lib)
        self.assertEqual(p.kind, "notes")
        wire = p.to_wire()
        self.assertNotIn(wire[0], (T.TUNE, T.TUNEX))
        played = decode_ops_bytes(wire)
        # same ops as the stock tune except the first note pitch
        s_notes = [o for o in stock if o[0] == "NOTES"][0][2]
        e_notes = [o for o in played if o[0] == "NOTES"][0][2]
        self.assertEqual(len(s_notes), len(e_notes))
        self.assertEqual(e_notes[0][1], 67)
        self.assertEqual([n[1] for n in s_notes[1:]], [n[1] for n in e_notes[1:]])

    def test_overrides_baked_into_converted_ops(self):
        p = E.TunePlacement.from_library(4)
        p.set_override(tempo=70)
        p.delete_note(1, self.lib)
        self.assertIn(("TEMPO", 70), decode_ops_bytes(p.to_wire()))

    def test_signal_edit_converts(self):
        p = E.TunePlacement.from_library(12)
        self.assertEqual(p.to_wire()[0], T.TUNE)
        ops = p.resolved_events(self.lib)
        idx = [i for i, o in enumerate(ops) if o[0] == "CW"][0]
        new = list(ops[idx]); new[-1] = "CQ CQ"
        p.edit_primitive(idx, new, self.lib)
        self.assertEqual(p.kind, "notes")
        self.assertNotIn(p.to_wire()[0], (T.TUNE, T.TUNEX))


if __name__ == "__main__":
    unittest.main()
