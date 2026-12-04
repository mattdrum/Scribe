"""Schematic library 9 + SCHEM op (SPEC 15)."""
import numpy as np
import pytest
from scribe import encode, decode
from scribe import format as F
from scribe.builder import Builder
from scribe.libs import LIBSETS, REGISTRY, lib_hash, check_libset
from scribe.render import render_png, surface_to_pil
from scribe.schematic import schem_op, OPCODE, CAP_SCHEMATIC
from scribe.schematic import schem as SC, values as V, spice
from scribe.schematic.symlib import REG, BY_NAME
from scribe.schematic.expand import Expander
from scribe.schematic.examples import CIRCUITS
from scribe.stdlib import SCHEM_FUNCS


def conn(s, wires=None):
    return sorted(sorted(g) for g in SC.nodes(s, wires) if len(g) > 1)


def test_library_complete_and_on_grid():
    assert len(REG) >= 140
    cats = {i.cat for i in REG}
    for c in ("passive", "magnetic", "switch", "relay", "diode", "transistor", "tube", "analog", "logic",
              "ic", "power", "source", "meter", "audio", "antenna", "connector", "rf", "annotation"):
        assert c in cats, c
    for info in REG:
        for style in ("ieee", "iec"):
            d = info.build(style)
            assert d.ops and d.ops[0] == ("FILL", 0)
            names = [p[0] for p in d.pins]
            assert len(names) == len(set(names)), info.name
            assert [p[:3] for p in d.pins] == [p[:3] for p in info.build("ieee").pins], info.name
            for _, x, y, _dir in d.pins:
                assert x % 8 == 0 and y % 8 == 0


def test_first_types_follow_lib5_order():
    lib5 = [f.__name__.replace("mic_s", "mic") for f in SCHEM_FUNCS]
    assert [i.name for i in REG[:len(lib5)]] == lib5


def test_iec_variants_differ():
    for n in ("resistor", "fuse", "opamp", "gate_and", "potentiometer"):
        assert BY_NAME[n].build("ieee").ops != BY_NAME[n].build("iec").ops
    assert sum(i.build("ieee").ops != i.build("iec").ops for i in REG) >= 40


@pytest.mark.parametrize("text,unit,out", [("4k7", "ohm", "4.7k"), ("100n", "F", "100nF"),
                                           ("7.030M", "Hz", "7.03MHz"), ("1R5", "ohm", "1.5"),
                                           ("2.2u", "F", "2.2uF"), ("470p", "F", "470pF")])
def test_values(text, unit, out):
    m, e = V.num_split(V.parse_value(text))
    w = F.W(); V.enc_me(w, m, e)
    assert V.dec_num(F.R(bytes(w.b))) == (m, e)
    assert len(w.b) <= 3
    assert V.fmt_num(m, e, unit, False) == out


def test_rkm_format():
    assert V.fmt_num(*V.num_split(V.parse_value("4.7k")), "ohm", True) == "4k7"


@pytest.mark.parametrize("name", list(CIRCUITS))
def test_schem_roundtrip_and_connectivity(name):
    s, title, (w, h), notes = CIRCUITS[name]()
    ref = conn(s)
    sw = SC.decode(SC.encode(s, nets=False, wires=True))
    assert conn(sw) == ref
    assert SC.encode(sw, nets=False, wires=True) == SC.encode(s, nets=False, wires=True)
    sn = SC.to_netlist(s)
    dn = SC.decode(SC.encode(sn, nets=True, wires=False))
    assert conn(dn) == ref
    ex = Expander(dn); ex.ops()                 # receiver autoroutes
    assert not ex.warn
    dn.nets = []
    assert conn(dn, ex.wires) == ref
    assert len(SC.encode(sn, nets=True, wires=False)) < len(SC.encode(s, nets=False, wires=True))


def test_stream_op_caps_render():
    s, title, (w, h), _ = CIRCUITS["qrp_tx"]()
    b = Builder(w, h, bg="white")
    b.cur.ops.append(schem_op(SC.to_netlist(s)))
    doc = b.build()
    raw = encode(doc)
    d = decode(raw)
    assert d.caps & CAP_SCHEMATIC
    assert encode(d) == raw
    assert F.BY_NAME["SCHEM"][0] == OPCODE == 0x6A
    assert len(raw) < 300
    img = np.asarray(surface_to_pil(render_png(d, None)).convert("L"))
    assert (img < 128).mean() > 0.004
    # a decoder without schematic support never rejects: it renders what it can, shows a notice
    # that suggests an upgrade, and draws a labelled placeholder box where the schematic goes
    assert F.CAPS["schematic"] == (CAP_SCHEMATIC, False)
    old = decode(raw, supported=F.ALL_CAPS & ~CAP_SCHEMATIC)
    assert "does not support schematic content" in old.warnings[0] and "Upgrade recommended" in old.warnings[0]
    info = {}
    img2 = np.asarray(surface_to_pil(render_png(old, None, info=info)).convert("RGB")).astype(int)
    assert any("schematic" in n for n in info["notices"])
    box = SC.decode(next(op for c in old if c.type == "D" for op in c.ops if op[0] == "SCHEM")[1]).extent()
    assert box == s.extent(False) == SC.decode(SC.encode(SC.to_netlist(s), wires=False)).extent(False)
    orange = (img2[:, :, 0] - img2[:, :, 2] > 40) & (img2[:, :, 0] > img2[:, :, 1] + 20)      # reddish, incl. antialiased edges
    ox, oy = s.origin
    orange[:oy + 8, :] = False                       # the notice banner above the picture uses the same colour
    ys, xs = np.nonzero(orange)
    assert len(xs) > 200
    assert abs(xs.min() - ox) <= 2          # (the top edge sits under the notice banner at this size)
    assert abs(xs.max() - (ox + box[0] * s.step)) <= 2 and abs(ys.max() - (oy + box[1] * s.step)) <= 2
    full = np.asarray(surface_to_pil(render_png(d, None)).convert("L"))
    dark_ph = (img2[oy + 8:].max(axis=2) < 60).sum()
    assert (full[oy + 8:] < 60).sum() > 20 * max(dark_ph, 1)           # the circuit itself is not drawn


def test_test_point_and_no_connect_cost_one_byte():
    from scribe.schematic.symlib import BY_NAME as SYMS, REG
    for n in ("test_point", "no_connect"):
        assert SYMS[n].idx < 128, n
    assert [x.name for x in REG[:24]] == [x.name for x in REG[:24]]            # library-5 mirror is tested elsewhere
    s = SC.Schematic(step=6)
    s.add("test_point", 3, 3, key="T1")
    s.add("no_connect", 6, 3, key="X1")
    payload = SC.encode(s, nets=False, wires=False)
    r = F.R(payload); r.s(); r.s(); r.u(); r.u8(); r.u(); r.u()
    assert r.u() == 2 and r.u() == SYMS["test_point"].idx and (r.p - 1) < len(payload)


def test_library_registered():
    assert REGISTRY[9][0] == "schematic-std" and LIBSETS[1][9] == 1
    assert len(lib_hash(9)) == 4
    d = Builder(10, 10).build(); d.libset = 0
    d.libs = tuple((i, v, lib_hash(i)[:2]) for i, v in LIBSETS[1].items())
    assert check_libset(decode(encode(d))) == []


def test_user_symbol_and_unknown_type():
    s = SC.Schematic(step=6)
    s.define("lna", [("IN", -32, 0, "L"), ("OUT", 32, 0, "R"), ("VCC", 0, -24, "U")], prefix="U")
    s.add("lna", 10, 10, key="A", value="PGA-103")
    s.add("resistor", 20, 10, key="R")
    s.wire("A.OUT", "R.1")
    t = SC.decode(SC.encode(s))
    assert t.parts[0].sym.name == "lna" and t.parts[0].pins() == s.parts[0].pins()
    assert conn(t) == conn(s)
    Expander(t).ops()
    # a type index the receiver does not have and no definition: decode fails cleanly,
    # the renderer notes it instead of crashing
    w = F.W(); w.s(0); w.s(0); w.u(6); w.u8(0); w.u(4); w.u(4); w.u(1); w.u(999); w.u8(0); w.s(0); w.s(0)
    with pytest.raises(ValueError, match="unknown schematic symbol"):
        SC.decode(bytes(w.b))
    b = Builder(100, 100); b.cur.ops.append(("SCHEM", bytes(w.b)))
    info = {}
    render_png(decode(encode(b.build())), None, info=info)


def test_hybrid_and_spice():
    s, *_ = CIRCUITS["tuner"]()
    hy = SC.hybrid(s, ["S1.B"])
    assert hy.wires and hy.nets
    d = SC.decode(SC.encode(hy))
    ex = Expander(d); ex.ops()
    d.nets = []
    assert conn(d, ex.wires) == conn(s)
    q, *_ = CIRCUITS["qrp_tx"]()
    cir = spice.export(q)
    assert " 0 " in cir or cir.count(" 0\n") > 0
    assert "Q1" in cir and "L3" in cir


def test_native_qrp_inspection_reference():
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    names = (root / "app/core/assets/schematic-part-names.txt").read_text().splitlines()
    assert names == list(V.PARTS)
    data = (root / "scribe/samples/schematic/qrp_tx_schem_netlist.sbrd").read_bytes()
    scene = SC.decode(next(op[1] for chunk in F.decode(data) for op in chunk.ops if op[0] == "SCHEM"))
    scene.assign_refs()
    rows = [[p.refname, p.sym.name, SC.value_text(p, scene.rkm)] for p in scene.parts]
    assert rows == json.loads((root / "app/core/tests/qrp-labels.json").read_text())
