"""samples/schematic/placeholder_no_schem.png: what a receiver WITHOUT schematic support shows.
Everything else renders; a notice suggests an upgrade; a labelled box marks where the schematic goes."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from scribe import format as F
from scribe.builder import Builder
from scribe.render import render_png
from scribe.schematic import schem as SC, schem_op
from scribe.schematic.examples import CIRCUITS
from render_demos import title_ops, note_ops

s, title, (w, h), notes = CIRCUITS["regen"]()
b = Builder(w, h, bg="white")
b.cur.ops += title_ops(title) + note_ops(s, notes)
b.cur.ops.append(schem_op(SC.to_netlist(s)))
raw = F.encode(b.build())
old = F.decode(raw, supported=F.ALL_CAPS & ~F.CAPS["schematic"][0])
render_png(old, str(ROOT / "samples/schematic/placeholder_no_schem.png"), scale=2)
print(old.warnings[0])
