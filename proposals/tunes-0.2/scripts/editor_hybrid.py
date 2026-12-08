"""Editor prototype for the hybrid tune rule (ADR 0019, 2.3).

A placement made from the library is a STOCK placement: it is written as 0x95 TUNE (or 0x96 TUNEX when it
has tempo/transpose/instrument/volume/bar-range overrides). The moment the user edits any note (change pitch,
change length, move, delete, insert), the placement is converted to plain audio ops and written as those ops.
The conversion is silent: nothing is shown to the user. Overrides alone are not note edits.
"""
from __future__ import annotations
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tune_ref as T
from tune_resolve import load_library, resolve, decode_ops_bytes
from libenc import ops_bytes

OVERRIDES = ("tempo", "transpose", "program", "volume", "bars")


class TunePlacement:
    def __init__(self, tune_id, **overrides):
        if tune_id == 0:
            raise ValueError("tune id 0 is reserved")
        self.tune_id = tune_id
        self.overrides = {k: v for k, v in overrides.items() if v is not None}
        self.kind = "stock"           # "stock" or "notes"
        self.ops = None               # plain audio ops once converted

    # ---- library placement
    @classmethod
    def from_library(cls, tune_id, **overrides):
        return cls(tune_id, **overrides)

    def set_override(self, **kw):
        """Tempo, transpose, instrument, volume and bar range are not note edits: the id stays."""
        for k, v in kw.items():
            if k not in OVERRIDES:
                raise KeyError(k)
            if v is None:
                self.overrides.pop(k, None)
            else:
                self.overrides[k] = v

    # ---- note editing
    def _materialize(self, lib):
        if self.kind == "stock":
            ref = dict(op="TUNEX", id=self.tune_id, **self.overrides)
            ops, status = resolve(ref, lib)
            if status["played"] != "library tune":
                raise ValueError(f"cannot edit: {status.get('reason')}")
            def freeze(x):
                if isinstance(x, (list, tuple)):
                    return tuple(freeze(y) for y in x)
                return x
            self.ops = [freeze(o) for o in ops]
            # overrides already applied by resolve; they are part of the plain ops now
            self.kind = "notes"
            self.overrides = {}

    def _notes_index(self):
        for i, o in enumerate(self.ops):
            if o[0] == "NOTES":
                return i
        raise ValueError("placement has no NOTES (CW/TONE/CHIRP entries are edited as primitives)")

    def _abs_notes(self):
        i = self._notes_index()
        lst = self.ops[i][2]
        t = 0; out = []
        for dt, note, vel, dur in lst:
            t += dt
            out.append([t, note, vel, dur])
        return out

    def _store(self, notes):
        i = self._notes_index()
        lst = []; prev = 0
        for t, note, vel, dur in sorted(notes, key=lambda n: n[0]):
            lst.append((t - prev, note, vel, dur)); prev = t
        o = self.ops[i]
        self.ops[i] = (o[0], o[1], tuple(lst))

    def change_pitch(self, index, new_note, lib):
        self._materialize(lib)
        ns = self._abs_notes(); ns[index][1] = new_note; self._store(ns)

    def change_length(self, index, new_dur, lib):
        self._materialize(lib)
        ns = self._abs_notes(); ns[index][3] = new_dur; self._store(ns)

    def move_note(self, index, new_tick, lib):
        self._materialize(lib)
        ns = self._abs_notes(); ns[index][0] = new_tick; self._store(ns)

    def delete_note(self, index, lib):
        self._materialize(lib)
        ns = self._abs_notes(); del ns[index]; self._store(ns)

    def insert_note(self, tick, note, dur, lib, vel=100):
        self._materialize(lib)
        ns = self._abs_notes(); ns.append([tick, note, vel, dur]); self._store(ns)

    def edit_primitive(self, index, new_op, lib):
        """Edit a CW/TONE/CHIRP event of a signal entry: also a content edit, so it converts to plain ops."""
        self._materialize(lib)
        self.ops[index] = tuple(new_op)

    # ---- wire output
    def to_wire(self):
        if self.kind == "stock":
            if self.overrides:
                return T.encode_tunex(self.tune_id, **self.overrides)
            return T.encode_tune(self.tune_id)
        return ops_bytes(self.ops)

    def resolved_events(self, lib):
        """What the receiver plays: list of audio ops."""
        if self.kind == "stock":
            ops, _ = resolve(dict(op="TUNEX", id=self.tune_id, **self.overrides), lib)
            return ops
        return list(self.ops)
