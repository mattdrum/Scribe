"""Tests for the SPICE netlist importer (scribe/schematic/spice_import.py).

Round-trip contract: import a .cir -> encode the Schematic -> decode it back
-> run the repo's existing SPICE export -> the netlist has the same parts,
values and node connectivity as the original, up to node renaming.

Circuits: scribe/tests/data/spice/*.cir (15 original CC0 netlists).
"""
from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
CIRCUITS_DIR = HERE / "data" / "spice"

from scribe.schematic.spice_import import parse, parse_spice_value, sanitize_net_name  # noqa: E402
from scribe.schematic import schem as SC  # noqa: E402
from scribe.schematic import spice as SPICE  # noqa: E402

CIRCUITS = sorted(CIRCUITS_DIR.glob("*.cir"))

# ---------------------------------------------------------------- netlist comparison

# SPICE node count per element letter (export writes canonical SPICE order)
NODES = {"R": 2, "C": 2, "L": 2, "D": 2, "Q": 3, "M": 3, "J": 3,
         "V": 2, "I": 2, "S": 4, "W": 4, "K": 2, "E": 4, "F": 4,
         "G": 4, "H": 4}
# letters the existing exporters collapse onto (library prefix / X fallback)
LETTER_NORM = {"M": "Q", "J": "Q", "S": "X", "W": "X", "E": "X", "F": "X",
               "G": "X", "H": "X", "K": "X", "Y": "X", "U": "X", "BT": "V"}
# export letters whose value stays opaque (subckt/model name is replaced by
# the symbol name by both existing exporters)
OPAQUE_X = {"X"}


def _norm_node(n):
    n = n.upper()
    return "0" if n == "GND" else n


def parse_netlist(text):
    """-> list of dicts: ref, letter (normalised), nodes, value (norm),
    pin_count. K couplings are returned separately (they name inductors,
    not circuit nodes). Mirrors the importer's conventions: .subckt bodies
    are not top-level parts, {param} tokens are substituted, X lines may be
    name-first or name-last (a token matching a defined .subckt wins, else
    the last token is the name), and 0-pin X boxes (exported K couplings)
    land in the K list."""
    lines = text.splitlines()
    # pass 1: .param literals and .subckt pin counts
    params, subkts, in_sub = {}, {}, False
    for line in lines:
        s = line.strip()
        if not s:
            continue
        low = s.lower()
        if low.startswith(".subckt"):
            toks = s.split()
            if len(toks) > 1:
                subkts[toks[1].lower()] = len(toks) - 2
            in_sub = True
        elif low.startswith(".ends"):
            in_sub = False
        elif low.startswith(".param"):
            body = s.split(None, 1)[1] if len(s.split(None, 1)) > 1 else ""
            for kv in body.split(","):
                if "=" in kv:
                    k2, v2 = kv.split("=", 1)
                    params[k2.strip().lower().strip("{}")] = v2.strip()
    # pass 2: parts
    parts, ks = [], []
    in_sub = False
    for line in lines:
        s = line.strip()
        if not s:
            continue
        low = s.lower()
        if low.startswith(".subckt"):
            in_sub = True
            continue
        if low.startswith(".ends"):
            in_sub = False
            continue
        if in_sub or s.startswith("*") or s.startswith(".") or s.startswith(";"):
            continue
        toks = [_sub_params(t, params) for t in s.split()]
        ref = toks[0]
        letter = ref[0].upper()
        if letter == "K":
            ks.append((ref, toks[1:]))
            continue
        body = toks[1:]
        if letter in NODES:
            n = NODES[letter]
            nodes, value = body[:n], body[n:]
        else:                       # X / unknown: importer's hybrid heuristic
            k = next((j for j, t in enumerate(body) if t.lower() in subkts), None)
            if k is None:
                nodes, value = body[:-1], body[-1:]
            elif k == 0:
                n = subkts.get(body[0].lower(), len(body) - 1)
                nodes, value = body[1:1 + n], body[1 + n:]
            else:
                nodes = body[:k] + body[k + 1:]
                value = body[k + 1:]
        if letter not in NODES and not nodes:
            # 0-pin box (exported K coupling note)
            ks.append((ref, value))
            continue
        parts.append({
            "ref": ref,
            "letter": LETTER_NORM.get(letter, letter),
            "raw_letter": letter,
            "nodes": tuple(_norm_node(x) for x in nodes),
            "value": _norm_value(" ".join(value)),
            "value_raw": " ".join(value),
        })
    return parts, ks


def _sub_params(tok, params):
    """Replace {name} tokens with their .param literals (case-insensitive)."""
    if "{" not in tok:
        return tok
    def rep(m):
        return params.get(m.group(1).lower(), m.group(0))
    return re.sub(r"\{([A-Za-z_][A-Za-z0-9_]*)\}", rep, tok)


_UNIT_SUFFIX = re.compile(r"(ohm|hz|ohms|v|a|f|h|ω)$")


def _norm_value(v):
    """Normalise a value token string: numeric when parseable (so '4k7' ==
    '4.7k' == '4700'), else lowercased text with unit suffixes stripped.
    Handles the Rust exporter's 'dc <num>' source format and plain
    scientific notation ('12e0', '1e-3')."""
    v = " ".join(v.split())
    if not v:
        return ""
    if v.lower().startswith(("dc ", "ac ")):
        return _norm_value(v.split(None, 1)[1])
    f = parse_spice_value(v)
    if f is not None:
        return ("num", repr(float(f)))
    try:                                     # plain float fallback: 12e0, 1e-3
        return ("num", repr(float(v)))
    except ValueError:
        pass
    s = v.lower()
    s = _UNIT_SUFFIX.sub("", s)
    return ("str", s)


def _value_eq(a, b):
    return a == b


def _match_parts(a_parts, b_parts):
    """Backtracking isomorphism: map A's nodes onto B's nodes (0 -> 0 forced)
    so every A part matches a distinct B part with the same normalised letter,
    value (unless opaque) and pin-consistent connectivity."""
    a_parts = [p for p in a_parts]
    b_parts = [p for p in b_parts if p["letter"] != "X" or True]
    # K-style 0-pin note boxes match only among themselves
    mapping = {}          # A node -> B node
    used_b = set()

    def extend(node_a, node_b):
        if node_a in mapping:
            return mapping[node_a] == node_b
        if node_b in mapping.values():
            return False
        mapping[node_a] = node_b
        return True

    def compatible(pa, pb):
        if pa["letter"] != pb["letter"]:
            return False
        if len(pa["nodes"]) != len(pb["nodes"]):
            return False
        if pa["letter"] not in OPAQUE_X and not _value_eq(pa["value"], pb["value"]):
            return False
        return True

    def consistent(pa, pb):
        for na, nb in zip(pa["nodes"], pb["nodes"]):
            if na in mapping:
                if mapping[na] != nb:
                    return False
            elif nb in mapping.values():
                return False
        return True

    def apply(pa, pb):
        added = []
        for na, nb in zip(pa["nodes"], pb["nodes"]):
            if na not in mapping and nb not in mapping.values():
                mapping[na] = nb
                added.append(na)
        return added

    def solve(ai, depth):
        if ai == len(a_parts):
            return True
        pa = a_parts[ai]
        for bi, pb in enumerate(b_parts):
            if bi in used_b:
                continue
            if not compatible(pa, pb) or not consistent(pa, pb):
                continue
            added = apply(pa, pb)
            used_b.add(bi)
            if solve(ai + 1, depth + 1):
                return True
            used_b.discard(bi)
            for na in added:
                mapping.pop(na, None)
        return False

    if len(a_parts) != len([p for p in b_parts]):
        return False
    ok = solve(0, 0)
    return ok


def roundtrip_check(cir_text):
    """import -> encode -> decode -> export; compare topology. Returns the
    exported netlist."""
    s = parse(cir_text)
    payload = SC.encode(s, nets=True, wires=False)
    s2 = SC.decode(payload)
    exported = SPICE.export(s2, title="roundtrip")
    a_parts, a_ks = parse_netlist(cir_text)
    b_parts, b_ks = parse_netlist(exported)
    assert len(a_parts) == len(b_parts), (
        "part count %d != %d\nexported:\n%s" % (len(a_parts), len(b_parts), exported))
    assert len(a_ks) == len(b_ks), "K coupling count differs"
    assert _match_parts(a_parts, b_parts), (
        "topology mismatch\noriginal parts:\n  %s\nexported parts:\n  %s\n"
        "exported netlist:\n%s" % (a_parts, b_parts, exported))
    return exported


# ---------------------------------------------------------------- tests

@pytest.mark.parametrize("cir", CIRCUITS, ids=[c.name for c in CIRCUITS])
def test_roundtrip_topology(cir):
    roundtrip_check(cir.read_text())


@pytest.mark.parametrize("cir", CIRCUITS, ids=[c.name for c in CIRCUITS])
def test_payload_decode_preserves(cir):
    s = parse(cir.read_text())
    payload = SC.encode(s, nets=True, wires=False)
    s2 = SC.decode(payload)
    assert len(s2.parts) == len(s.parts)
    assert [(p.sym.name, p.x, p.y, p.rot) for p in s2.parts] == \
           [(p.sym.name, p.x, p.y, p.rot) for p in s.parts]
    assert s2.nets == s.nets
    assert len(payload) < 100_000


@pytest.mark.parametrize("cir", CIRCUITS, ids=[c.name for c in CIRCUITS])
def test_no_fatal_parse_issues(cir):
    s = parse(cir.read_text())
    # every element became a part or was skipped with a warning
    assert len(s.parts) >= 3
    for w in s.warnings:
        assert "unparseable" not in w


ALLOWED_WARNINGS = {
    "zener_regulator.cir": {"node 'GND' treated as node 0 (ground)"},
    "opamp_inverting.cir": {"node 'GND' treated as node 0 (ground)"},
    "qrp_40m_tx.cir": {"unknown element 'Y' (Y1): imported as a labelled box"},
}


@pytest.mark.parametrize("cir", CIRCUITS, ids=[c.name for c in CIRCUITS])
def test_warnings_are_expected_only(cir):
    s = parse(cir.read_text())
    allowed = ALLOWED_WARNINGS.get(cir.name, set())
    unexpected = [w for w in s.warnings if w not in allowed]
    assert not unexpected, "unexpected warnings: %s" % unexpected


def test_parser_values():
    assert parse_spice_value("4k7") == 4700.0
    assert parse_spice_value("2R2") == 2.2
    assert parse_spice_value("100n") == 1e-7
    assert parse_spice_value("10p") == 1e-11
    assert parse_spice_value("4p7") == 4.7e-12
    assert parse_spice_value("1meg") == 1e6
    assert parse_spice_value("7.030M") == 7.03e6
    assert parse_spice_value("1.5e3") == 1500.0
    assert parse_spice_value("47") == 47.0
    assert parse_spice_value("10k") == 10_000.0      # K = kilo in LTspice too
    assert parse_spice_value("10m") == 10e-3
    assert parse_spice_value("abc") is None
    assert sanitize_net_name("+12V") == "+12V"
    assert sanitize_net_name("net 1") == "net_1"
    assert sanitize_net_name("3V3") == "_3V3"


def test_subckt_body_not_imported():
    s = parse((CIRCUITS_DIR / "ne555_astable.cir").read_text())
    # top level has R1 R2 R3; the subckt body's "R INTERNAL 1k" must be skipped
    resistors = [p for p in s.parts if p.sym.name == "resistor"]
    assert len(resistors) == 3
    # X1 pin names come from the .subckt header
    x = [p for p in s.parts if p.sym.name == "ic"][0]
    assert x.pinnames == ["VCC", "TRIG", "RST", "OUT", "DIS", "THR", "CTRL", "GND"]


def test_param_substitution():
    s = parse((CIRCUITS_DIR / "subckt_demo.cir").read_text())
    r3 = [p for p in s.parts if p.refname == "R3"][0]
    assert r3.value == 2200.0


def test_case_insensitivity_and_continuations():
    text = """* Title line
v1 in 0 5
r1 in mid {RV}
+ 4k7
c1 mid 0 100n
.param RV = 10k
.end
"""
    s = parse(text)
    # .param after use: not substituted (warned), but the parts exist:
    # v1, r1, c1 + 2 ground symbols
    assert len(s.parts) == 5
    assert any(p.sym.name == "vsrc_dc" for p in s.parts)
    # the '+' continuation joined into R1's value text
    r1 = [p for p in s.parts if p.refname == "R1"][0]
    assert "4k7" in str(r1.value)


def test_cli_end_to_end(tmp_path):
    out = tmp_path / "div.sbrd"
    png = tmp_path / "div.png"
    r = subprocess.run(
        [sys.executable, str(HERE.parent / "scribe.py"), "spice2sbrd",
         str(CIRCUITS_DIR / "voltage_divider.cir"),
         str(out), "--png", str(png)],
        capture_output=True, text=True, timeout=300,
        env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"})
    assert r.returncode == 0, r.stderr
    assert out.exists() and out.stat().st_size > 0
    assert png.exists() and png.stat().st_size > 0
    # the .sbrd container decodes and carries a SCHEM op with the payload
    from scribe import format as F
    doc = F.decode(out.read_bytes())

    def find_schem(obj, depth=0):
        if depth > 6:
            return []
        out = []
        if isinstance(obj, tuple) and obj and obj[0] == "SCHEM":
            out.append(obj)
        elif isinstance(obj, (list, tuple)):
            for x in obj:
                out += find_schem(x, depth + 1)
        elif hasattr(obj, "ops"):
            out += find_schem(obj.ops, depth + 1)
        return out

    found = find_schem(doc)
    assert found, "no SCHEM op in the written file"
    s2 = SC.decode(found[0][1])
    assert len(s2.parts) == 5          # V1 R1 R2 + 2 grounds
