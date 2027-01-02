"""SPICE netlist export (connectivity + values; the semantic view of a SCHEM record)."""
import re

from .schem import nodes, value_text

PIN_ORDER = {"resistor": ("1", "2"), "capacitor": ("1", "2"), "capacitor_pol": ("+", "-"), "inductor": ("1", "2"),
             "diode": ("A", "K"), "led": ("A", "K"), "zener": ("A", "K"), "schottky": ("A", "K"),
             "npn": ("C", "B", "E"), "pnp": ("C", "B", "E"), "njfet": ("D", "G", "S"), "pjfet": ("D", "G", "S"),
             "nmos": ("D", "G", "S", "S"), "pmos": ("D", "G", "S", "S"), "battery": ("+", "-"),
             "vsrc_dc": ("+", "-"), "vsrc_ac": ("1", "2"), "isrc": ("+", "-")}
LETTER = {"R": "R", "C": "C", "L": "L", "D": "D", "Q": "Q", "V": "V", "BT": "V", "I": "I", "RV": "R"}


def _node_name(name):
    # Existing rail labels include +12V and 6.3V_AC.
    if not re.fullmatch(r"[+-]?[A-Za-z0-9_][A-Za-z0-9_.-]*", name) or name.lower().startswith("__scribe_"):
        raise ValueError("invalid SPICE node name")
    return name


# Source waveforms imported by spice_import use numeric arguments with engineering suffixes.
_NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?[A-Za-z]*"
_WAVEFORM = re.compile(rf"(?:SINE?|PULSE|PWL|PWLL|EXP) *\( *{_NUMBER}(?:(?: *, *| +){_NUMBER})* *\)", re.I)


def export(s, wires=None, title="SCRIBE schematic"):
    if title and not title.isprintable():
        raise ValueError("invalid SPICE title")
    s.assign_refs()
    groups = nodes(s, wires) if wires is not None or not s.nets else None
    node_of = {}
    used_names = set()
    if groups is None:
        for name, _ in s.nets:
            if name:
                node = _node_name(name).lower()
                if node != "0" and node in used_names:
                    raise ValueError("duplicate SPICE node name")
                used_names.add(node)
    rail_names = {i: _node_name(value_text(p).replace(" ", "_")) for i, p in enumerate(s.parts)
                  if p.sym.klass in ("rail", "label") and not p.sym.name.startswith("ground") and p.value is not None}
    used_names.update(name.lower() for name in rail_names.values())

    def generated_name(preferred):
        name = preferred if preferred.lower() not in used_names else f"__scribe_{len(used_names)}"
        used_names.add(name.lower())
        return name

    if groups is None:
        for k, (name, pins) in enumerate(s.nets):
            node = name or generated_name(f"N{k + 1}")
            for pr in pins:
                if tuple(pr) in node_of:
                    raise ValueError("duplicate SPICE net pin")
                node_of[tuple(pr)] = node
    else:
        for k, g in enumerate(groups):
            node = generated_name(f"N{k + 1}")
            for pr in g:
                node_of[pr] = node
    # grounds -> node 0
    gnd = {node_of.get((i, 0)) for i, p in enumerate(s.parts) if p.sym.name.startswith("ground")}
    for i, nm in rail_names.items():
        old = node_of.get((i, 0))
        for k2, v2 in list(node_of.items()):
            if v2 == old:
                node_of[k2] = nm
    refs = set()
    lines = [f"* {title}"]
    for i, p in enumerate(s.parts):
        if p.sym.klass != "part":
            continue
        names = PIN_ORDER.get(p.sym.name.split("_")[0] if p.sym.name not in PIN_ORDER else p.sym.name)
        pins = [q[0] for q in p.pins()]
        order = [pins.index(n) for n in names if n in pins] if names else list(range(len(pins)))
        ref = p.refname
        letter = LETTER.get(p.sym.prefix, "X")
        if not re.fullmatch(r"[A-Za-z0-9_]+", ref):
            raise ValueError("invalid SPICE reference")
        if letter != ref[:1]:
            ref = letter + ref
        if ref.lower() in refs:
            raise ValueError("duplicate SPICE reference")
        refs.add(ref.lower())
        nl = []
        for j in order:
            n = node_of.get((i, j))
            if n is None:
                if not re.fullmatch(r"[A-Za-z0-9_]+|V?[+-]", pins[j]):
                    raise ValueError("invalid SPICE pin name")
                n = generated_name(f"NC_{p.refname}_{pins[j]}")
                node_of[i, j] = n
            nl.append("0" if n in gnd else n)
        val = value_text(p) or p.sym.name
        if letter == "X":
            val = p.sym.name.upper()
        # Values may include a source mode or a component annotation ("1uH T37-2").
        waveform = letter in ("V", "I") and _WAVEFORM.fullmatch(val)
        if not waveform and not all(re.fullmatch(r"(?:[A-Za-z0-9_+-]|\.[0-9])[A-Za-z0-9_+.-]*", token)
                   for token in re.split(" +", val)):
            raise ValueError("invalid SPICE value")
        lines.append(f"{ref} {' '.join(nl)} {val}")
    lines.append(".end")
    return "\n".join(lines) + "\n"
