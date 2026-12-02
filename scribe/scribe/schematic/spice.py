"""SPICE netlist export (connectivity + values; the semantic view of a SCHEM record)."""
from .schem import nodes, value_text, simplify

PIN_ORDER = {"resistor": ("1", "2"), "capacitor": ("1", "2"), "capacitor_pol": ("+", "-"), "inductor": ("1", "2"),
             "diode": ("A", "K"), "led": ("A", "K"), "zener": ("A", "K"), "schottky": ("A", "K"),
             "npn": ("C", "B", "E"), "pnp": ("C", "B", "E"), "njfet": ("D", "G", "S"), "pjfet": ("D", "G", "S"),
             "nmos": ("D", "G", "S", "S"), "pmos": ("D", "G", "S", "S"), "battery": ("+", "-"),
             "vsrc_dc": ("+", "-"), "vsrc_ac": ("1", "2"), "isrc": ("+", "-")}
LETTER = {"R": "R", "C": "C", "L": "L", "D": "D", "Q": "Q", "V": "V", "BT": "V", "I": "I", "RV": "R"}


def export(s, wires=None, title="SCRIBE schematic"):
    s.assign_refs()
    groups = nodes(s, wires) if wires is not None or not s.nets else None
    node_of = {}
    if groups is None:
        for k, (name, pins) in enumerate(s.nets):
            for pr in pins:
                node_of[tuple(pr)] = name or f"N{k + 1}"
    else:
        for k, g in enumerate(groups):
            for pr in g:
                node_of[pr] = f"N{k + 1}"
    # grounds -> node 0
    gnd = {node_of.get((i, 0)) for i, p in enumerate(s.parts) if p.sym.name.startswith("ground")}
    for i, p in enumerate(s.parts):          # name rail nets after their label
        if p.sym.klass in ("rail", "label") and not p.sym.name.startswith("ground") and p.value is not None:
            old = node_of.get((i, 0))
            nm = value_text(p).replace(" ", "_")
            for k2, v2 in list(node_of.items()):
                if v2 == old:
                    node_of[k2] = nm
    lines = [f"* {title}"]
    for i, p in enumerate(s.parts):
        if p.sym.klass != "part":
            continue
        names = PIN_ORDER.get(p.sym.name.split("_")[0] if p.sym.name not in PIN_ORDER else p.sym.name)
        pins = [q[0] for q in p.pins()]
        order = [pins.index(n) for n in names if n in pins] if names else list(range(len(pins)))
        nl = []
        for j in order:
            n = node_of.get((i, j), f"NC_{p.refname}_{pins[j]}")
            nl.append("0" if n in gnd else n)
        ref = p.refname.replace(" ", "")
        letter = LETTER.get(p.sym.prefix, "X")
        if letter != p.refname[:1]:
            ref = letter + ref
        val = value_text(p) or p.sym.name
        if letter == "X":
            val = p.sym.name.upper()
        lines.append(f"{ref} {' '.join(nl)} {val}")
    lines.append(".end")
    return "\n".join(lines) + "\n"
