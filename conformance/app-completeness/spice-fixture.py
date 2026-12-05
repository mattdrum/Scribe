"""Recreate the assessment's fictional F02 RC circuit and one branched variant."""
import json
from scribe import encode
from scribe.builder import Builder
from scribe.schematic import schem_op
from scribe.schematic.schem import Schematic


def fixture(variant):
    circuit = Schematic(origin=(24, 24), step=8, hide_ref=variant == "branched")
    circuit.add("resistor", 8, 5, "R1", value="1k")
    circuit.add("capacitor", 16, 11, "C1", value="100n")
    circuit.add("ground", 16, 16, "G")
    circuit.net("R1.1", name="IN")
    out = ["R1.2", "C1.1"]
    if variant == "branched":
        circuit.add("resistor", 24, 11, "R2", value="2k", rot=1)
        circuit.add("capacitor", 34, 11, "C2", value="10n")
        out += ["R2.1", "C2.1"]
    circuit.net(*out, name="OUT")
    circuit.net("C1.2", "G.1", *(["R2.2"] if variant == "branched" else []))
    builder = Builder(400, 210, bg="white")
    builder.cur.ops.append(schem_op(circuit, nets=variant != "wires_only", wires=variant == "wires_only"))
    if variant == "two_schematics":
        from scribe import format as F
        doc = builder.build()
        doc.append(F.Chunk("D", pass_=1, ops=[schem_op(circuit, nets=True, wires=False)]))
        return {"name": variant, "hex": encode(doc).hex(), "rows": None}
    if variant in ("nested_symbol", "nested_repeat"):
        from scribe import format as F
        schematic = schem_op(circuit, nets=True, wires=False)
        doc = builder.build()
        draw = next(c for c in doc if c.type == "D")
        if variant == "nested_symbol":
            doc.insert(1, F.Chunk("S", ops=[("SYMDEF", 1, [schematic])]))
            draw.ops.append(("USE", 1, (168, 0), 16))
        else:
            draw.ops.extend([
                ("PUSH",), ("TRANSLATE", 168, 0),
                ("REPEAT", 1, 0, 0, 0, [schematic]), ("POP",),
            ])
        return {"name": variant, "hex": encode(doc).hex(), "rows": None,
                "rendered_paths": ["M56 64L68 64", "M224 64L236 64"]}
    rows = [["R1", "IN", "OUT", 1000], ["C1", "OUT", "0", 1e-7]]
    if variant == "branched":
        rows += [["R2", "OUT", "0", 2000], ["C2", "OUT", None, 1e-8]]
    return {"name": variant, "hex": encode(builder.build()).hex(), "rows": rows if variant != "wires_only" else None}


if __name__ == "__main__":
    print(json.dumps([fixture(v) for v in ("rc-filter", "branched", "wires_only", "two_schematics", "nested_symbol", "nested_repeat")], indent=2))
