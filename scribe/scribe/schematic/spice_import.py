"""SPICE netlist importer for SCRIBE schematics (library 9).

Parses SPICE3/ngspice/LTspice-style .cir/.net/.sp text and builds a
``scribe.schematic.schem.Schematic`` (netlist-only: parts + nets; the receiver
autoroutes the wires, SPEC 16.3).

Usage
-----
    python scribe.py spice2sbrd in.cir out.sbrd [--png out.png]
    python -m scribe.schematic.spice_import in.cir -o out.sbrd [--png out.png]

``parse(text) -> Schematic`` is the library entry point. The returned
Schematic also carries ``.title`` (str), ``.warnings`` (list[str]) and
``.notes`` (list[str], the ``*`` comment lines) attributes.

Scope notes
-----------------------------------------
* Element coverage: R C L D Q M J V I S W K X E F G H; anything else becomes
  a labelled box with its node tokens.
* X subcircuits become library-9 ``ic`` boxes (parametric pin count, pin names
  from the .subckt header when present).
* K couplings are note-only: a 0-pin labelled box carrying the coupling text.
* Node names are case-insensitive (SPICE semantics); net names are sanitized
  to SPICE identifiers so the receiver's SPICE export stays valid.
* Layout: columns by BFS distance from the sources (V/I parts, else parts on
  rails), supplies above, ground below, 2-terminal parts oriented along their
  net direction (shunt -> vertical, series -> horizontal).
"""
from __future__ import annotations

import argparse
import math
import re
import sys

from .schem import Schematic, Part
from . import values as V
from .symlib import BY_NAME

# ---------------------------------------------------------------- value parsing

SI_MULT = {  # SPICE/LTspice suffixes. NB: M = mega (LTspice and the repo's
    "f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "\u00b5": 1e-6, "m": 1e-3,
    "k": 1e3, "K": 1e3, "meg": 1e6, "M": 1e6, "g": 1e9, "G": 1e9,
    "t": 1e12, "T": 1e12,
}
_RKM = re.compile(r"^([+-]?\d*\.?\d+)(meg|[kKmMgGtTfFnNuUpP\u00b5]|R|r)(\d*)$")
_NUM = re.compile(r"^[+-]?\d+(\.\d+)?([eE][+-]?\d+)?$")
_UNIT_STRIP = ("Hz", "ohm", "Ohm", "OHM", "\u03a9", "F", "H", "V", "A")


def parse_spice_value(tok):
    """'4k7' '2R2' '100n' '1meg' '7.030M' '47' '1.5e3' -> float, else None."""
    if tok is None:
        return None
    s = str(tok).strip().replace("\u03a9", "")
    if not s:
        return None
    if _NUM.match(s):
        return float(s)
    m = _RKM.match(s)
    if m:
        mant, unit, trail = m.group(1), m.group(2), m.group(3)
        if unit in ("R", "r"):
            umult = 1.0
        else:
            umult = SI_MULT.get(unit)
            if umult is None:
                return None
        num = mant + ("." + trail if trail else "")
        try:
            v = float(num) * umult
        except ValueError:
            return None
        # normalise multiplication artefacts: 100 * 1e-9 must be 1e-07,
        # not 1.0000000000000001e-07 (renders as a runaway zero string)
        return float("%.15g" % v)
    for u in _UNIT_STRIP:
        if s.endswith(u) and len(s) > len(u):
            return parse_spice_value(s[: -len(u)])
    return None


# ---------------------------------------------------------------- rail / name helpers

RAIL_POS = {"VCC", "VDD", "VBB", "VBAT"}
RAIL_NEG = {"VEE"}
_RAIL_VOLT = re.compile(r"^[+-]?\d+(\.\d+)?[MV]$")          # +12V, 5V, -12V ...


def is_rail(node):
    return node.upper() in RAIL_POS or bool(_RAIL_VOLT.match(node.upper()))


def is_neg_rail(node):
    return node.upper() in RAIL_NEG or node.upper().startswith("-")


def sanitize_net_name(n):
    """SPICE-safe node name: keeps '+', '-', '.' so '+12V' round-trips through
    the receiver's SPICE export; '_' prefix when it would otherwise start with
    a digit or shadow the receiver's internal prefixes."""
    s = "".join(c if (c.isalnum() or c in "_.+-") else "_" for c in n)
    if not s or s[0].isdigit():
        s = "_" + s
    if s.lower().startswith("__scribe_"):
        s = "_" + s
    return s


_REF_RE = re.compile(r"^([A-Za-z]{1,4})(\d+)$")
_PURENUM = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$")


def _elem_like(line):
    """True when a leading line looks like an element line (R1 ..., XJ2 ...)."""
    return bool(re.match(r"^[A-Za-z]{1,2}[0-9]", line.lstrip()))


# ---------------------------------------------------------------- IR

class Elem:
    __slots__ = ("name", "kind", "nodes", "model", "value_toks", "extra", "lineno")

    def __init__(self, name, kind, nodes, model=None, value_toks=(), extra=(), lineno=0):
        self.name, self.kind = name, kind
        self.nodes = list(nodes)
        self.model = model
        self.value_toks = list(value_toks)
        self.extra = list(extra)
        self.lineno = lineno


class _IR:
    def __init__(self):
        self.elems = []
        self.subckts = {}        # lower(name) -> [pin names]
        self.models = {}         # lower(name) -> type (upper)
        self.params = {}         # lower(name) -> literal value text
        self.warnings = []
        self.notes = []
        self.title = ""
        self.end_seen = False
        self.in_subckt = False

    def warn(self, msg):
        if msg not in self.warnings:
            self.warnings.append(msg)


def _preprocess(text):
    """Comment strip (*, ;), '+' continuation join. Returns logical lines."""
    out = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if ";" in line:
            line = line.split(";", 1)[0]
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("*"):
            continue                                # whole-line comment
        if stripped.startswith("+"):
            if out:
                out[-1] = out[-1] + " " + stripped[1:].strip()
            continue
        out.append(stripped)
    return out


def _collect_comments(text):
    notes = []
    for raw in text.splitlines():
        s = raw.strip()
        if s.startswith("*"):
            t = s.lstrip("*").strip()
            if t:
                notes.append(t)
    return notes


def _substitute_params(line, params, warn):
    out, i = [], 0
    while i < len(line):
        if line[i] == "{":
            j = line.find("}", i)
            if j < 0:
                out.append(line[i:])
                break
            name = line[i + 1:j].strip()
            val = params.get(name.lower())
            if val is None:
                warn("unknown parameter %r left as-is" % name)
                out.append(line[i:j + 1])
            else:
                out.append(val)
            i = j + 1
        else:
            out.append(line[i])
            i += 1
    return "".join(out)


def _split_nodes_and_tail(tokens, n_nodes, warn, what):
    """Split element tokens into node tokens and the tail after the nodes."""
    if n_nodes is None:
        return tokens[:-1], tokens[-1:]
    if len(tokens) < n_nodes:
        warn("%s: expected %d nodes, got %d" % (what, n_nodes, len(tokens)))
        return tokens, []
    if len(tokens) > n_nodes:
        return tokens[:n_nodes], tokens[n_nodes:]
    return tokens, []


# ---------------------------------------------------------------- directives

_IGNORED_DIRECTIVES = {
    ".tran", ".ac", ".dc", ".opt", ".options", ".temp", ".print", ".plot",
    ".save", ".lib", ".include", ".ap", ".noise", ".tf", ".four", ".meas",
    ".global", ".fun", ".align", ".ic", ".scale", ".check", ".limit",
    ".width",
}


def _parse_directive(ir, line, lineno):
    toks = line.split()
    head = toks[0].lower()
    if head == ".end":
        ir.end_seen = True
        return
    if head == ".title":
        ir.title = " ".join(toks[1:])
        return
    if head == ".subckt":
        if len(toks) < 2:
            ir.warn("line %d: .subckt without a name" % lineno)
            return
        ir.subckts[toks[1].lower()] = list(toks[2:])
        ir.in_subckt = True
        return
    if head == ".ends":
        ir.in_subckt = False
        return
    if head == ".model":
        m = re.match(r"^\.model\s+([^\s(]+)\s+([A-Za-z0-9_]+)", line, re.I)
        if m and len(toks) >= 3:
            ir.models[toks[1].lower()] = toks[2].split("(")[0].upper()
            return
        ir.warn("line %d: unparsed .model line" % lineno)
        return
    if head == ".param":
        rest = toks[1:]
        i = 0
        while i < len(rest):
            tok = rest[i]
            if "=" in tok:
                k, _, v = tok.partition("=")
                k, v = k.strip(), v.strip()
                if not v and i + 1 < len(rest):
                    v = rest[i + 1]          # "KEY = ***" spacing
                    i += 1
            elif i + 1 < len(rest) and rest[i + 1] == "=":
                k = tok                       # "KEY = ***" with '=' its own token
                v = rest[i + 2] if i + 2 < len(rest) else ""
                i += 2                        # skip the '=' and its value
            else:
                ir.warn(".param token %r: no '=' found" % tok)
                i += 1
                continue
            if not k:
                ir.warn(".param: empty parameter name")
                i += 1
                continue
            if re.match(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$", v):
                ir.params[k.lower()] = v
            else:
                ir.warn(".param %s: non-literal value %r not substituted" % (k, v))
            i += 1
        return
    if head in _IGNORED_DIRECTIVES:
        return
    ir.warn("line %d: directive %s not handled, ignored" % (lineno, head))


# ---------------------------------------------------------------- element parsing

def _parse_line(ir, line, lineno):
    """Parse one logical element line; returns Elem or None."""
    line = line.strip()
    if not line or line[0] == ".":
        return None
    m = re.match(r"^([A-Za-z][A-Za-z0-9_]*)\s+(.*)$", line)
    if not m:
        ir.warn("line %d: unparseable %r" % (lineno, line[:40]))
        return None
    name, rest = m.group(1), m.group(2)
    kind = name[0].upper()
    toks = rest.split()
    if not toks:
        ir.warn("line %d: %s has no parameters" % (lineno, name))
        return None

    if kind in ("R", "C", "L"):
        nodes, tail = _split_nodes_and_tail(toks, 2, ir.warn, name)
        if not tail:
            ir.warn("%s: no value" % name)
            return None
        val = parse_spice_value(tail[0])
        if val is None:
            ir.warn("%s: value %r not numeric, kept as text" % (name, tail[0]))
            return Elem(name, kind, nodes, value_toks=tail, lineno=lineno)
        if len(tail) > 1:
            # value + trailing text (e.g. core type): number + text pair
            return Elem(name, kind, nodes, value_toks=[tail[0], " ".join(tail[1:])],
                        lineno=lineno)
        return Elem(name, kind, nodes, value_toks=[tail[0]], lineno=lineno)

    if kind == "D":
        nodes, tail = _split_nodes_and_tail(toks, 2, ir.warn, name)
        if not tail:
            ir.warn("%s: no model name" % name)
        if len(tail) > 1:
            ir.warn("%s: extra tokens %s ignored" % (name, tail[1:]))
        return Elem(name, kind, nodes, model=tail[0] if tail else None,
                    extra=tail[1:], lineno=lineno)

    if kind in ("Q", "M", "J"):
        nodes, tail = _split_nodes_and_tail(toks, 3, ir.warn, name)
        extra = []
        if kind == "M" and len(tail) >= 2:
            extra.append(tail[0])             # bulk node stays a node (4 pins -> 3)
            nodes.append(tail[0])
            tail = tail[1:]
        model = None
        if tail:
            if len(tail) >= 2 and not _PURENUM.match(tail[-1]):
                model = tail[-1]              # model last (substrate/area before it)
                extra = extra + tail[:-1]
            else:
                for k, t in enumerate(tail):
                    if not _PURENUM.match(t):
                        model = t
                        extra = extra + tail[:k] + tail[k + 1:]
                        break
                if model is None:             # all numeric: last token wins
                    model = tail[-1]
                    extra = extra + tail[:-1]
        noisy = [t for t in extra if not _PURENUM.match(t)]
        if noisy and kind in ("Q", "M"):
            ir.warn("%s: substrate/extra token(s) %s merged into the source "
                    "(3-pin symbol)" % (name, noisy))
        return Elem(name, kind, nodes, model=model, extra=extra, lineno=lineno)

    if kind in ("V", "I"):
        nodes, tail = _split_nodes_and_tail(toks, 2, ir.warn, name)
        if not tail:
            ir.warn("%s: no source value/descriptor" % name)
        return Elem(name, kind, nodes, value_toks=tail, lineno=lineno)

    if kind in ("S", "W"):
        nodes, tail = _split_nodes_and_tail(toks, 4, ir.warn, name)
        model = tail[0] if tail else None
        if len(tail) > 1:
            ir.warn("%s: switch parameters %s ignored" % (name, tail[1:]))
        return Elem(name, kind, nodes, model=model, lineno=lineno)

    if kind == "K":
        if len(toks) < 2:
            ir.warn("%s: K needs two inductor names" % name)
            return None
        return Elem(name, kind, [toks[0], toks[1]], value_toks=toks[2:], lineno=lineno)

    if kind == "X":
        if not toks:
            ir.warn("%s: X has no subcircuit name" % name)
            return None
        # This repo's netlists (SPICE3/LTspice exports) put the subcircuit
        # name last: X1 n1 n2 ... subcktname. Name-first files exist too; a
        # token matching a .subckt defined here wins, else the last token.
        k = None
        for j, tk in enumerate(toks):
            if tk.lower() in ir.subckts:
                k = j
                break
        if k is None:
            model = toks[-1]
            nodes = toks[:-1]
            ir.warn("%s: subcircuit %r not defined here; tokens before the "
                    "last are taken as nodes" % (name, model))
        else:
            model = toks[k]
            sub = ir.subckts[model.lower()]
            n = len(sub)
            before, after = toks[:k], toks[k + 1:]
            if k == 0:
                # name-first: X1 mysub n1 n2 [params...]
                if len(after) >= n:
                    nodes, extra = after[:n], after[n:]
                else:
                    nodes, extra = after, []
                    ir.warn("%s: .subckt %s needs %d nodes, X line has %d"
                            % (name, model, n, len(after)))
            else:
                # name-last (this repo's convention): X1 n1 ... n2 mysub [params]
                nodes, extra = before, after
                if len(nodes) != n:
                    ir.warn("%s: .subckt %s has %d pins but the X line has %d "
                            "nodes" % (name, model, n, len(nodes)))
            if extra:
                ir.warn("%s: subckt parameters %s ignored" % (name, extra))
        return Elem(name, kind, nodes, model=model, lineno=lineno)

    # unknown element letter -> labelled box; nodes = all tokens but the last
    nodes, tail = _split_nodes_and_tail(toks, None, ir.warn, name)
    ir.warn("unknown element %r (%s): imported as a labelled box" % (kind, name))
    return Elem(name, kind, nodes, value_toks=tail, lineno=lineno)


def parse(text):
    """Parse SPICE text -> Schematic (parts placed + netlisted, layout applied)."""
    ir = _IR()
    ir.notes = _collect_comments(text)
    for i, line in enumerate(_preprocess(text), 1):
        if ir.end_seen:
            break
        if ir.in_subckt:
            if line.lower().startswith(".ends"):
                ir.in_subckt = False
            continue                          # subckt bodies are not top-level parts
        low = line.lower()
        if low.startswith(".end"):
            ir.end_seen = True
            continue
        # title detection: first logical line that is not a directive and does
        # not look like an element line
        if not ir.title and not ir.elems and not low.startswith("."):
            if not _elem_like(line):
                ir.title = line
                continue
        line = _substitute_params(line, ir.params, ir.warn)
        if low.startswith("."):
            _parse_directive(ir, line, i)
        else:
            e = _parse_line(ir, line, i)
            if e is not None:
                ir.elems.append(e)
    if not ir.title:
        ir.title = ir.notes[0] if ir.notes else "SPICE import"
    s = _build(ir)
    s.assign_refs()
    s.title = ir.title
    s.warnings = ir.warnings
    s.notes = ir.notes
    return s


# ---------------------------------------------------------------- symbol mapping

PNP_HINTS = {"2N3906", "2N2907", "2N4403", "BC557", "BC558", "BC559", "MPSA92",
             "2SA1216", "2SA733", "KTC3207", "MPS2907"}
MOSFET_P_HINTS = ("PMOS", "PFET", "P-CH", "PCH")
JFET_P_HINTS = ("PJF",)


def _diode_variant(model):
    """diode / led / zener / schottky / photodiode from the model name."""
    if not model:
        return "diode"
    up = model.upper()
    if up in ("RED", "GRN", "YEL", "GREEN", "YELLOW", "ORANGE", "WHITE", "BLUE", "IR"):
        return "led"
    if "LED" in up:
        return "led"
    if "ZENER" in up or re.match(r"^(BZX|BZT|1N47\d\d|1N52[0-2]\d)", up):
        return "zener"
    if "SCHOTTKY" in up or re.match(r"^(1N58\d\d|BAT\d+|HSCH)", up):
        return "schottky"
    if "PHOTO" in up or up in ("1N34A", "1N60"):
        return "photodiode"
    return "diode"


def _bjt_variant(model, models):
    """NPN/PNP: .model type when present, else name heuristics (approximate)."""
    if model:
        t = models.get(model.lower())
        if t in ("NPN", "PNP"):
            return "npn" if t == "NPN" else "pnp"
        up = model.upper()
        if up in PNP_HINTS or "PNP" in up:
            return "pnp"
    return "npn"


def _mos_variant(model, models):
    if model:
        t = models.get(model.lower())
        if t in ("NMOS", "PMOS"):
            return "nmos" if t == "NMOS" else "pmos"
        up = model.upper()
        if any(h in up for h in MOSFET_P_HINTS):
            return "pmos"
    return "nmos"


def _jfet_variant(model, models):
    if model:
        t = models.get(model.lower())
        if t in ("NJF", "PJF"):
            return "njfet" if t == "NJF" else "pjfet"
        if any(h in model.upper() for h in JFET_P_HINTS):
            return "pjfet"
    return "njfet"


# Two-terminal symbols that are horizontal by default (orientation is chosen).
_HORIZ_2T = {"resistor", "capacitor", "capacitor_pol", "inductor", "diode", "led",
             "zener", "schottky", "photodiode", "battery", "switch", "crystal",
             "fuse", "varcap", "inductor_var", "resistor_var", "trimpot",
             "thermistor", "ldr", "cap_trim", "ferrite_bead", "inductor_toroid",
             "inductor_ferrite", "lamp", "inductor_iron"}
# Symbols whose pins are vertical by construction (source circles): rot stays 0.
_FIXED_ROT = {"vsrc_dc", "vsrc_ac", "vsrc_pulse", "isrc", "ground", "ground_signal",
              "ground_chassis", "rail_up", "rail_down", "net_label", "antenna"}

# ---------------------------------------------------------------- boxes (E/F/G/H/S/W/K, unknown)

_BOX_NAMES = {"E": "VCVS", "F": "CCCS", "G": "VCCS", "H": "CCVS",
              "S": "SW", "W": "SW", "K": "K"}


def _box_pins(npins):
    """Pin list + box for a CustomSym labelled box (symbol units).
    Left column gets the first ceil(n/2) pins, right column the rest."""
    if npins == 0:
        return [], (-24, -16, 24, 16)
    nl = (npins + 1) // 2
    nr = npins - nl
    rows = max(nl, 1)
    H = rows * 16
    y0 = -H // 2
    x0, x1 = -40, 40
    pins = []
    for k in range(nl):
        y = y0 + 8 + 16 * k
        pins.append((str(k + 1), x0 - 16, y, "L"))
    for k in range(nr):
        y = y0 + 8 + 16 * k
        pins.append((str(k + 1 + nl), x1 + 16, y, "R"))
    return pins, (x0, y0, x1, y0 + H)


def _box_value_text(elem):
    if elem.kind == "K":
        ktxt = (" k=" + elem.value_toks[0]) if elem.value_toks else ""
        return "%s %s%s" % (elem.nodes[0], elem.nodes[1], ktxt)
    if elem.kind in ("S", "W"):
        return elem.model or "SWITCH"
    if elem.kind in ("E", "F", "G", "H"):
        return " ".join(elem.value_toks) if elem.value_toks else "1"
    return None


# ---------------------------------------------------------------- layout helpers

MARGIN_X = 8          # first column centre x (grid steps)
COL_GAP = 5           # min gap between column ink bands
ROW_GAP = 3           # min gap between ink boxes within a column
Y0 = 6                # first part top (grid steps)
RAIL_ABOVE = 6        # clearance between a rail symbol and the part pins below it
GROUND_BELOW = 2      # ground centre below the grounded pin (pin-touch convention)
GROUND_SIDE = 2       # ground centre beside a box side pin (rot so the body
                      # points away from the box; the pin still touches)
RAIL_ZONE = 8         # vertical space reserved above a column that carries rails


def _sym_pins_grid(sym_name, param, rot):
    """Library symbol pin offsets in grid units, rotated."""
    sym = BY_NAME[sym_name]
    pins = sym.pins(param)
    out = []
    for name, px, py, d in pins:
        tx, ty = _tf(px, py, rot)
        out.append((name, round(tx / 8), round(ty / 8), d))
    return out


def _tf(px, py, rot):
    for _ in range(rot):
        px, py = -py, px
    return px, py


def _body_box_grid(sym_name, param, rot):
    """Symbol body bbox in grid units around the part centre."""
    sym = BY_NAME[sym_name]
    x0, y0, x1, y1 = sym.build("ieee", param).bbox()
    corners = [_tf(x0, y0, rot), _tf(x1, y1, rot), _tf(x0, y1, rot), _tf(x1, y0, rot)]
    xs = [c[0] / 8 for c in corners]
    ys = [c[1] / 8 for c in corners]
    return min(xs), min(ys), max(xs), max(ys)


def _ink_box(rec):
    """(x0, y0, x1, y1) ink box (body + pins, margins) relative to part centre."""
    if rec["sym_name"] is None:                     # CustomSym box
        pins, box = rec["box_pins"], rec["box"]
        xs = [box[0] / 8, box[2] / 8]
        ys = [box[1] / 8, box[3] / 8]
        for _, px, py, _d in pins:
            xs += [px / 8 - 0.5, px / 8 + 0.5]
            ys += [py / 8 - 0.5, py / 8 + 0.5]
        return min(xs) - 0.5, min(ys) - 0.5, max(xs) + 0.5, max(ys) + 0.5
    if rec["sym_name"] in ("rail_up", "rail_down"):
        # Rail glyph = bar/stem + value label on the label side. Beyond the
        # pin is wire channel, not ink, so no margin there.
        bx0, by0, bx1, by1 = _body_box_grid(rec["sym_name"], rec["param"], rec["rot"])
        pins = _sym_pins_grid(rec["sym_name"], rec["param"], rec["rot"])
        xs = [bx0, bx1]
        ys = [by0, by1]
        for _, px, py, _d in pins:
            xs += [px, px]
            ys += [py, py]
        if rec["sym_name"] == "rail_up":            # label="n"
            return min(xs) - 0.5, min(ys) - 2.5, max(xs) + 0.5, max(ys)
        return min(xs) - 0.5, min(ys), max(xs) + 0.5, max(ys) + 2.5  # label="s"
    rot = rec["rot"]
    bx0, by0, bx1, by1 = _body_box_grid(rec["sym_name"], rec["param"], rot)
    pins = _sym_pins_grid(rec["sym_name"], rec["param"], rot)
    xs = [bx0, bx1]
    ys = [by0, by1]
    for _, px, py, _d in pins:
        xs += [px - 0.5, px + 0.5]
        ys += [py - 0.5, py + 0.5]
    return min(xs) - 0.5, min(ys) - 2.0, max(xs) + 0.5, max(ys) + 2.0


def _levels(recs, ir):
    """Column level per record: BFS distance from the sources.
    Sources = V/I parts; without any, parts on rail nodes; else the most
    connected part (warned). Node 0 is not a levelling edge (it would make
    every graph cyclic)."""
    n = len(recs)
    adj = [[] for _ in range(n)]
    node_parts = {}
    for i, r in enumerate(recs):
        for nd in r["pin_nodes"]:
            node_parts.setdefault(nd, []).append(i)
    for nd, ps in node_parts.items():
        if nd == "0":
            continue                          # ground is not a levelling edge
        for a in ps:
            for b in ps:
                if a != b:
                    adj[a].append(b)
    src = [i for i, r in enumerate(recs) if r["kind"] in ("V", "I")]
    if not src:
        src = [i for i, r in enumerate(recs)
               if any(is_rail(nd) for nd in r["pin_nodes"])]
        if src:
            ir.warn("no V/I source found; levelling from parts on power rails")
    if not src:
        # disconnected or source-less netlist: start from the most connected part
        best, bn = 0, -1
        for i in range(n):
            if len(adj[i]) > bn:
                best, bn = i, len(adj[i])
        src = [best]
        ir.warn("no source or rail found; levelling from the most-connected part")
    level = [-1] * n
    from collections import deque
    q = deque(src)
    for i in src:
        level[i] = 0
    while q:
        u = q.popleft()
        for v in adj[u]:
            if level[v] < 0:
                level[v] = level[u] + 1
                q.append(v)
    # disconnected netlist: BFS from each unreached part
    for i in range(n):
        if level[i] < 0:
            level[i] = 0
            q = deque([i])
            while q:
                u = q.popleft()
                for v in adj[u]:
                    if level[v] < 0:
                        level[v] = level[u] + 1
                        q.append(v)
    return level, adj, node_parts


def _orient(recs, level, node_parts):
    """Choose rot per record: shunt -> vertical (signal up), rail -> rail up,
    series -> horizontal with the upstream pin on the left."""
    def node_score(nd, self_i):
        best = None
        for j in node_parts.get(nd, ()):
            if j == self_i:
                continue
            lv = level[j]
            if best is None or lv < best:
                best = lv
        return best if best is not None else 0

    for i, r in enumerate(recs):
        sym = r["sym_name"]
        r["rot"] = 0
        if sym is None or sym in _FIXED_ROT or len(r["pin_nodes"]) != 2:
            continue
        if sym not in _HORIZ_2T:
            continue
        n1, n2 = r["pin_nodes"]
        if n1 == n2:
            continue
        g1 = n1 == "0"
        g2 = n2 == "0"
        r1 = is_rail(n1) and not is_neg_rail(n1)
        r2 = is_rail(n2) and not is_neg_rail(n2)
        nr1 = is_neg_rail(n1)
        nr2 = is_neg_rail(n2)
        # pin1 sits at -32 (left): rot1 = pin1 up / pin2 down,
        # rot3 = pin1 down / pin2 up, rot2 = left/right swap.
        if g1 and not g2:                      # shunt: ground pin down, signal up
            r["rot"] = 3
        elif g2 and not g1:
            r["rot"] = 1
        elif r1 and not r2:                    # pull-up: rail pin up
            r["rot"] = 1
        elif r2 and not r1:
            r["rot"] = 3
        elif nr1 and not nr2:                  # negative rail: its pin down
            r["rot"] = 3
        elif nr2 and not nr1:
            r["rot"] = 1
        elif r1 and nr2:                       # both rails: + up, - down
            r["rot"] = 1
        elif nr1 and r2:
            r["rot"] = 3
        else:                                  # series: upstream pin left
            s1 = node_score(n1, i)
            s2 = node_score(n2, i)
            r["rot"] = 0 if s1 <= s2 else 2
    return


def _place(recs, level, adj):
    """Assign x (column centres) and y (stacked, barycenter-ordered)."""
    cols = {}
    for i, r in enumerate(recs):
        cols.setdefault(level[i], []).append(i)
    # column bands: width = widest ink box in the column
    col_x = {}
    x = MARGIN_X
    for lv in sorted(cols):
        wmax = 0
        for i in cols[lv]:
            ib = _ink_box(recs[i])
            wmax = max(wmax, ib[2] - ib[0])
        col_x[lv] = x + wmax / 2
        x += wmax + COL_GAP
    # initial order: netlist order; y from stacking
    y = {}
    order = {lv: list(cols[lv]) for lv in cols}
    for sweep in range(3):
        for lv in sorted(cols):
            if sweep and lv > min(cols):
                # barycenter by neighbours already placed (any earlier column)
                def bc(i):
                    pts = [y[j] for j in adj[i] if j in y and level[j] < lv]
                    if not pts:
                        pts = [y[j] for j in adj[i] if j in y]
                    return sum(pts) / len(pts) if pts else y.get(i, 1e9)
                order[lv].sort(key=lambda i: (bc(i), i))
            cursor = Y0 + (RAIL_ZONE if _col_has_rail(recs, cols[lv]) else 0)
            for i in order[lv]:
                r = recs[i]
                ib = _ink_box(r)
                r["_ink"] = ib
                h = ib[3] - ib[1]
                r["x"] = col_x[lv]
                r["y"] = cursor - ib[1]          # ink top at cursor
                r["_ground_extra"] = 0
                # ground zone when a pin points down onto node 0
                if _has_down_ground_pin(r):
                    r["_ground_extra"] = 4
                cursor += h + ROW_GAP + r["_ground_extra"]
                y[i] = r["y"]
    return col_x


def _col_has_rail(recs, idxs):
    for i in idxs:
        for nd in recs[i]["pin_nodes"]:
            if is_rail(nd):
                return True
    return False


def _has_down_ground_pin(r):
    if r["sym_name"] is None:
        return any(nd == "0" for nd in r["pin_nodes"]) and r["pin_nodes"]
    rot = r["rot"]
    pins = _sym_pins_grid(r["sym_name"], r["param"], rot)
    names = [p[0] for p in BY_NAME[r["sym_name"]].pins(r["param"])]
    for k, nd in enumerate(r["pin_nodes"]):
        if nd == "0" and pins[k][2] > 0:        # pin below centre -> ground below
            return True
    return False


# ---------------------------------------------------------------- build

def _build(ir):
    s = Schematic(origin=(10, 34), step=6)
    # ---- pass 1: records
    recs = []
    node_order = []
    seen = set()
    for e in ir.elems:
        rec = {"elem": e, "kind": e.kind, "name": e.name, "sym_name": None,
               "param": None, "pinnames": None, "value": None, "ref": None,
               "prefix": None, "box_key": None, "box_pins": None, "box": None,
               "pin_nodes": [], "x": 0, "y": 0, "rot": 0}
        k = e.kind
        if k == "R":
            rec["sym_name"] = "resistor"
            rec["pin_nodes"] = [_up(n, ir) for n in e.nodes]
            rec["value"] = _rc_value(e)
        elif k == "C":
            rec["sym_name"] = "capacitor"
            rec["pin_nodes"] = [_up(n, ir) for n in e.nodes]
            rec["value"] = _rc_value(e)
        elif k == "L":
            rec["sym_name"] = "inductor"
            rec["pin_nodes"] = [_up(n, ir) for n in e.nodes]
            rec["value"] = _rc_value(e)
        elif k == "D":
            rec["sym_name"] = _diode_variant(e.model)
            rec["pin_nodes"] = [_up(n, ir) for n in e.nodes]
            rec["value"] = e.model
        elif k == "Q":
            rec["sym_name"] = _bjt_variant(e.model, ir.models)
            # SPICE Q order C B E -> library pin definition order B C E
            rec["pin_nodes"] = [_up(e.nodes[1], ir), _up(e.nodes[0], ir), _up(e.nodes[2], ir)]
            rec["value"] = e.model
        elif k == "M":
            rec["sym_name"] = _mos_variant(e.model, ir.models)
            # SPICE M order D G S [B] -> library pins D S G; bulk merged into source
            pn = [_up(e.nodes[0], ir), _up(e.nodes[2], ir), _up(e.nodes[1], ir)]
            if len(e.nodes) > 3 and _up(e.nodes[3], ir) != _up(e.nodes[2], ir):
                ir.warn("%s: MOSFET bulk %r differs from source; merged into the "
                        "source net (3-pin symbol)" % (e.name, e.nodes[3]))
            rec["pin_nodes"] = pn
            rec["value"] = e.model
        elif k == "J":
            rec["sym_name"] = _jfet_variant(e.model, ir.models)
            # SPICE J order D G S -> library pins D S G
            rec["pin_nodes"] = [_up(e.nodes[0], ir), _up(e.nodes[2], ir), _up(e.nodes[1], ir)]
            rec["value"] = e.model
        elif k == "V":
            toks = e.value_toks
            first = toks[0].upper() if toks else ""
            if first == "AC":
                rec["sym_name"] = "vsrc_ac"
                rec["value"] = " ".join(toks)
            elif first.startswith(("SIN", "PULSE", "PWLL", "EXP")):
                rec["sym_name"] = "vsrc_pulse"
                rec["value"] = " ".join(toks)
            else:
                rec["sym_name"] = "vsrc_dc"
                if len(toks) == 1:
                    v = parse_spice_value(toks[0])
                    rec["value"] = v if v is not None else toks[0]
                elif toks:
                    rec["value"] = " ".join(toks)
            rec["pin_nodes"] = [_up(n, ir) for n in e.nodes]
        elif k == "I":
            rec["sym_name"] = "isrc"
            toks = e.value_toks
            if len(toks) == 1:
                v = parse_spice_value(toks[0])
                rec["value"] = v if v is not None else (toks[0] if toks else None)
            elif toks:
                rec["value"] = " ".join(toks)
            rec["pin_nodes"] = [_up(n, ir) for n in e.nodes]
        elif k in ("S", "W"):
            rec["prefix"] = _alpha_prefix(e.name) or k
            rec["box_key"] = (rec["prefix"], len(e.nodes), _BOX_NAMES[k])
            rec["box_pins"], rec["box"] = _box_pins(len(e.nodes))
            rec["pin_nodes"] = [_up(n, ir) for n in e.nodes]
            rec["value"] = _box_value_text(e)
        elif k == "K":
            rec["prefix"] = _alpha_prefix(e.name) or "K"
            rec["box_key"] = (rec["prefix"], 0, _BOX_NAMES["K"])
            rec["box_pins"], rec["box"] = _box_pins(0)
            rec["pin_nodes"] = []
            rec["value"] = _box_value_text(e)
        elif k == "X":
            nodes = list(e.nodes)
            n = len(nodes)
            if n == 0:
                ir.warn("%s: X with no nodes; skipped" % e.name)
                continue
            if n > 62:
                ir.warn("%s: %d pins exceed the 62-pin ic box limit; truncated"
                        % (e.name, n))
                nodes = nodes[:62]
                n = 62
            nl = (n + 1) // 2
            nr = n - nl
            sub = ir.subckts.get((e.model or "").lower())
            if sub is not None:
                if len(sub) != n:
                    ir.warn("%s: .subckt %s has %d pins but the X line has %d "
                            "nodes" % (e.name, e.model, len(sub), n))
                names = (list(sub) + [str(i + 1) for i in range(n)])[:n]
            else:
                if e.model:
                    ir.warn("%s: subcircuit %r not defined here; box pins numbered"
                            % (e.name, e.model))
                names = [str(i + 1) for i in range(n)]
            rec["sym_name"] = "ic"
            rec["param"] = nl | (nr << 5) | (6 << 18)     # symlib.ic_param(nl, nr)
            rec["pinnames"] = names
            rec["pin_nodes"] = [_up(x, ir) for x in nodes]
            rec["value"] = e.model
        elif k in ("E", "F", "G", "H"):
            rec["prefix"] = _alpha_prefix(e.name) or k
            rec["box_key"] = (rec["prefix"], 4, _BOX_NAMES[k])
            rec["box_pins"], rec["box"] = _box_pins(4)
            rec["pin_nodes"] = [_up(n, ir) for n in e.nodes]
            rec["value"] = _box_value_text(e)
        else:
            rec["prefix"] = _alpha_prefix(e.name) or k
            rec["box_key"] = (rec["prefix"], len(e.nodes), k.upper()[:6])
            rec["box_pins"], rec["box"] = _box_pins(len(e.nodes))
            rec["pin_nodes"] = [_up(n, ir) for n in e.nodes]
            rec["value"] = " ".join(e.value_toks) or k
        # refdes plan
        rec["ref"] = _refdes_for(rec, e, ir)
        recs.append(rec)
        for nd in rec["pin_nodes"]:
            if nd not in seen:
                seen.add(nd)
                node_order.append(nd)

    # ---- pass 2: layout
    level, adj, node_parts = _levels(recs, ir)
    _orient(recs, level, node_parts)
    _place(recs, level, adj)

    # ---- pass 3: CustomSym definitions + parts
    box_names = {}
    for r in recs:
        if r["box_key"] is None:
            continue
        prefix, npins, boxname = r["box_key"]
        key = r["box_key"]
        if key not in box_names:
            name = boxname
            used = {v[0]: v[1] for v in box_names.values()}    # name -> prefix
            if used.get(name, prefix) != prefix:
                name = (boxname + prefix)[:8]
                k = 2
                while name in used:
                    name = (boxname + prefix + str(k))[:8]
                    k += 1
            name = s.define(name, r["box_pins"], box=r["box"],
                            prefix=prefix, label="n")
            box_names[key] = (name, prefix)
        r["box_sym_name"] = box_names[key][0]

    for r in recs:
        name = r["sym_name"] if r["sym_name"] else r.get("box_sym_name")
        if name is None:
            continue
        kw = {}
        if r["value"] is not None:
            kw["value"] = r["value"]
        if r["ref"] is not None:
            kw["ref"] = r["ref"]
        if r["param"] is not None:
            kw["param"] = r["param"]
        if r["pinnames"] is not None:
            kw["pinnames"] = r["pinnames"]
        s.add(name, round(r["x"]), round(r["y"]), key=r["name"], rot=r["rot"], **kw)

    # ---- pass 4: ground and rail symbols
    _add_grounds(s, recs)
    _add_rails(s, recs, level)

    # ---- pass 5: nets
    _add_nets(s, recs, node_order, ir)

    # ---- pass 6: validation
    _validate(s, recs, ir)
    return s


def _up(node, ir=None):
    """Uppercase node key; GND is an alias for node 0 (warn once)."""
    if node.upper() == "GND":
        if ir is not None:
            ir.warn("node 'GND' treated as node 0 (ground)")
        return "0"
    return node.upper()


def _alpha_prefix(name):
    m = _REF_RE.match(name)
    return m.group(1) if m else re.sub(r"\d+$", "", name)


def _rc_value(e):
    """R/C/L value: float, (float, text) pair, or raw text."""
    toks = e.value_toks
    if len(toks) == 2:
        v = parse_spice_value(toks[0])
        if v is not None:
            return (v, toks[1])
        return " ".join(toks)
    v = parse_spice_value(toks[0]) if toks else None
    if v is not None:
        return v
    return " ".join(toks) if toks else None


def _refdes_for(rec, e, ir):
    """Explicit refdes number when the original name maps cleanly onto the
    library prefix; None -> auto-numbering."""
    m = _REF_RE.match(e.name)
    if rec["sym_name"] == "ic":
        mm = re.match(r"^X(U)?(\d+)$", e.name, re.I)
        return int(mm.group(2)) if mm else None
    if rec["sym_name"] is None:                  # box: prefix carries the letters
        return int(m.group(2)) if m else None
    if m and m.group(1).upper() == BY_NAME[rec["sym_name"]].prefix:
        return int(m.group(2))
    return None


# ---------------------------------------------------------------- grounds / rails

def _pin_point(s, part_idx, pin_idx):
    p = s.parts[part_idx]
    return p.pin_grid(pin_idx)


def _add_grounds(s, recs):
    """One ground symbol per distinct node-0 pin point (pins touch: SPEC 16.2)."""
    covered = set()
    jobs = []
    # map rec -> part index (parts were added in rec order, minus skipped)
    idx = 0
    for r in recs:
        if r["sym_name"] is None and r.get("box_sym_name") is None:
            continue
        part = s.parts[idx]
        idx += 1
        r["part_idx"] = idx - 1
        boxish = (r["sym_name"] == "ic" or r["sym_name"] is None
                  or r.get("box_sym_name") is not None)
        for j, nd in enumerate(r["pin_nodes"]):
            if nd != "0":
                continue
            pt = part.pin_grid(j)
            if pt in covered:
                continue
            covered.add(pt)
            gx, gy, rot = pt[0], pt[1] + GROUND_BELOW, 0
            if boxish and abs(pt[0] - part.x) > 1:
                # side pin of a box: ground beside it, body pointing away,
                # so the glyph never covers the neighbouring pin below
                if pt[0] < part.x:
                    gx, gy, rot = pt[0] - GROUND_SIDE, pt[1], 1
                else:
                    gx, gy, rot = pt[0] + GROUND_SIDE, pt[1], 3
            jobs.append((gx, gy, rot, r["name"]))
    for gx, gy, rot, nm in jobs:
        s.add("ground", gx, gy, key=None, rot=rot)


def _add_rails(s, recs, level):
    """One rail symbol per (rail node, column band), above (rail_up) or below
    (rail_down) the parts it feeds."""
    rail_nodes = {}
    for r in recs:
        for nd in set(r["pin_nodes"]):
            if is_rail(nd):
                rail_nodes.setdefault(nd, []).append(r)
    placed = set()
    for nd, rs in rail_nodes.items():
        neg = is_neg_rail(nd)
        # group by column band
        bycol = {}
        for r in rs:
            bycol.setdefault(round(r["x"]), []).append(r)
        for cb, group in bycol.items():
            pts = []
            for r in group:
                pi = r.get("part_idx")
                if pi is None:
                    continue
                part = s.parts[pi]
                for j, nd2 in enumerate(r["pin_nodes"]):
                    if nd2 == nd:
                        pts.append(part.pin_grid(j))
            if not pts:
                continue
            x = sum(p[0] for p in pts) / len(pts)
            x = round(x)
            ykey = (x, nd)
            if ykey in placed:
                continue
            placed.add(ykey)
            sym = "rail_down" if neg else "rail_up"
            if neg:
                y = max(p[1] for p in pts) + RAIL_ABOVE + 2
            else:
                y = min(p[1] for p in pts) - RAIL_ABOVE - 2
            # push clear of any part ink the rail glyph would collide with
            rib = _ink_box({"sym_name": sym, "param": None, "rot": 0})
            for _ in range(8):
                rx0, ry0 = x + rib[0], y + rib[1]
                rx1, ry1 = x + rib[2], y + rib[3]
                pushed = False
                for r2 in recs:
                    pi = r2.get("part_idx")
                    if pi is None or not r2.get("_ink"):
                        continue
                    p2 = s.parts[pi]
                    px0, py0 = p2.x + r2["_ink"][0], p2.y + r2["_ink"][1]
                    px1, py1 = p2.x + r2["_ink"][2], p2.y + r2["_ink"][3]
                    if (rx0 < px1 - 0.25 and px0 < rx1 - 0.25
                            and ry0 < py1 - 0.25 and py0 < ry1 - 0.25):
                        if neg:
                            y = round(py1 + 0.75 - rib[1])
                        else:
                            y = round(py0 - 0.75 - rib[3])
                        pushed = True
                if not pushed:
                    break
            s.add(sym, x, y, key=None, value=nd)


# ---------------------------------------------------------------- nets

def _add_nets(s, recs, node_order, ir):
    node_pins = {}
    # part index map (recs that became parts, in order)
    idx = 0
    part_of = {}
    for r in recs:
        if r["sym_name"] is None and r.get("box_sym_name") is None:
            continue
        part_of[id(r)] = idx
        idx += 1
    for r in recs:
        pi = part_of.get(id(r))
        if pi is None:
            continue
        for j, nd in enumerate(r["pin_nodes"]):
            node_pins.setdefault(nd, []).append((pi, j))
    # ground/rail/box annotation pins belong to their node too
    names = {}
    nets = []
    order = ["0"] + [n for n in node_order if n != "0"]
    for nd in order:
        if nd == "0":
            pins = node_pins.get("0", [])
            # ground symbols themselves are on node 0 (by construction)
            for pi, p in enumerate(s.parts):
                if p.sym.name.startswith("ground") and pi not in [q for q, _ in pins]:
                    pins.append((pi, 0))
            name = "0"
        else:
            pins = node_pins.get(nd, [])
            if not pins:
                continue
            base = sanitize_net_name(nd)
            nm = base
            k = 2
            while nm in names:
                nm = "%s_%d" % (base, k)
                k += 1
                ir.warn("net name collision for node %r; using %s" % (nd, nm))
            names[nm] = nd
            name = nm
        if pins:
            nets.append((name, sorted(set(pins))))
    s.nets = nets


# ---------------------------------------------------------------- validation

def _validate(s, recs, ir):
    """Pin-touch and body-overlap audit. Warnings only; the receiver still
    decodes, but a clean layout is the point of the exercise."""
    # pin points vs node identity
    pin_node = {}
    idx = 0
    rec_by_part = {}
    for r in recs:
        if r["sym_name"] is None and r.get("box_sym_name") is None:
            continue
        rec_by_part[idx] = r
        idx += 1
    for pi, p in enumerate(s.parts):
        r = rec_by_part.get(pi)
        if p.sym.name.startswith("ground"):
            for j in range(len(p.pins())):
                pin_node.setdefault(p.pin_grid(j), set()).add("0")
        elif r is not None:
            for j, nd in enumerate(r["pin_nodes"]):
                pin_node.setdefault(p.pin_grid(j), set()).add(nd)
        else:
            for j in range(len(p.pins())):
                pin_node.setdefault(p.pin_grid(j), set()).add("__rail__")
    for pt, nodes in pin_node.items():
        if len(nodes) > 1:
            ir.warn("pins touching at %s on different nets %s" % (pt, sorted(nodes)))
    # body overlap between parts (ink boxes, inflated)
    boxes = []
    for pi, p in enumerate(s.parts):
        r = rec_by_part.get(pi)
        if r is not None and r.get("_ink"):
            ib = r["_ink"]
        else:
            ib = _ink_box({"sym_name": p.sym.name, "param": p.param, "rot": p.rot,
                           "pin_nodes": r["pin_nodes"] if r else [], "box_pins": None})
        boxes.append((pi, p.x + ib[0], p.y + ib[1], p.x + ib[2], p.y + ib[3]))
    for a in range(len(boxes)):
        for b in range(a + 1, len(boxes)):
            if s.parts[boxes[a][0]].sym.name.startswith("ground") or \
               s.parts[boxes[b][0]].sym.name.startswith("ground"):
                continue                      # grounds touch their pin by design
            _, ax0, ay0, ax1, ay1 = boxes[a]
            _, bx0, by0, bx1, by1 = boxes[b]
            if ax0 < bx1 - 0.25 and bx0 < ax1 - 0.25 and ay0 < by1 - 0.25 and by0 < ay1 - 0.25:
                ir.warn("parts %d and %d ink boxes overlap at (%d,%d)"
                        % (boxes[a][0], boxes[b][0], ax0, ay0))


# ---------------------------------------------------------------- CLI / rendering

def _canvas_size(s, title=None):
    ew, eh = s.extent(False)
    ox, oy = s.origin
    w = int(ox + ew * s.step + 28)
    h = int(oy + eh * s.step + 28)
    return w, h


def schematic_stream(s, title=None):
    """SCRIBE document carrying the schematic as a netlist-only SCHEM op
    (SPEC 16.3: the receiver draws the wires), with the title above it."""
    from scribe.builder import Builder
    title = title if title is not None else getattr(s, "title", None)
    w, h = _canvas_size(s)
    b = Builder(w, h, bg="white")
    if title:
        b.cur.ops += [("TALIGN", 0), ("TSIZE", 10), ("WIDTH", 2), ("TEXT", (10, 20), title)]
    from scribe.schematic import schem_op
    b.cur.ops.append(schem_op(s, nets=True, wires=False))
    return b.build()


def render_png_file(s, path, title=None, scale=2.0):
    """Render through the repo's reference renderer + autorouter
    (schematic.out.render_schem -> expand -> router). Returns the expander;
    its .warn list carries router warnings, if any."""
    from scribe.schematic.out import render_schem
    title = title if title is not None else getattr(s, "title", None)
    extra = []
    if title:
        extra = [("TALIGN", 0), ("TSIZE", 10), ("WIDTH", 2), ("TEXT", (10, 18), title)]
    ew, eh = s.extent(False)
    w = int(10 + ew * s.step + 40)
    h = int(34 + eh * s.step + 40)
    return render_schem(s, w, h, path, scale=scale, extra_ops=extra)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="spice_import",
        description="Import a SPICE netlist (.cir/.net/.sp) into a SCRIBE schematic.")
    ap.add_argument("input", help="SPICE netlist file")
    ap.add_argument("-o", "--out", required=True, help="output .sbrd (SCRIBE file)")
    ap.add_argument("--png", help="also render a PNG of the schematic")
    ap.add_argument("--scale", type=float, default=2.0, help="PNG scale (default 2)")
    ap.add_argument("--title", default=None, help="override the netlist title")
    args = ap.parse_args(argv)

    with open(args.input, encoding="utf-8", errors="replace") as f:
        text = f.read()
    s = parse(text)
    if args.title:
        s.title = args.title
    for wmsg in s.warnings:
        print("warning:", wmsg, file=sys.stderr)

    from scribe.schematic import schem as SC
    from scribe import format as F
    payload = SC.encode(s, nets=True, wires=False)
    doc = schematic_stream(s)
    raw = F.as_file(F.encode(doc))
    with open(args.out, "wb") as f:
        f.write(raw)
    if args.png:
        e = render_png_file(s, args.png, scale=args.scale)
        for wmsg in getattr(e, "warn", None) or []:
            print("router warning:", wmsg, file=sys.stderr)
    ew, eh = s.extent(False)
    print("parts: %d  nets: %d  extent: %dx%d grid" % (len(s.parts), len(s.nets), ew, eh))
    print("payload: %d bytes   stream file: %d bytes -> %s" % (len(payload), len(raw), args.out))
    if args.png:
        print("png: %s" % args.png)
    return 0


if __name__ == "__main__":
    sys.exit(main())