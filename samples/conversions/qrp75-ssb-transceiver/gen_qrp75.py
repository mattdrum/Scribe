#!/usr/bin/env python3
"""QRP 75 m SSB transceiver (WA7JHZ) as a SCRIBE schematic card.
Usage: gen_qrp75.py [REPO_ROOT]  (default: walk up from this file to the repo root).
Writes qrp75.sbrd, qrp75.asm, qrp75.png next to this file.
Only the repo's own schematic authoring path is used: Schematic.add / Schematic.wire, schem_op, Builder
(library 9 'schematic-std' symbols). No opcodes or symbols were invented."""
import sys
from pathlib import Path

def _repo_root() -> Path:
    if len(sys.argv) > 1:
        return Path(sys.argv[1])
    here = Path(__file__).resolve().parent
    for p in (here, *here.parents):
        if (p / "scribe" / "scribe" / "builder.py").is_file():
            return p
    raise SystemExit("Cannot find the SCRIBE repo root; pass it as the first argument.")


REPO = _repo_root()
sys.path.insert(0, str(REPO / "scribe"))
from scribe.builder import Builder
from scribe.format import decode, encode
from scribe.asm import disassemble
from scribe.render import render_png
from scribe.schematic import schem_op
from scribe.schematic.schem import Schematic
from scribe.schematic.symlib import ic_param

OUT = Path(__file__).resolve().parent
STEP, OX, OY = 6, 8, 40
s = Schematic(origin=(OX, OY), step=STEP, rkm=True, hops=True, hide_ref=True)
A, _W = s.add, s.wire
_n = [0]
NOTES = []          # (gx, gy, text, size)


def note(x, y, t, size=8):
    if t:
        NOTES.append((x, y, t, size))


def pt(p):
    if isinstance(p, str):
        k, _, pin = p.rpartition(".")
        i = s.names[k]
        return s.parts[i].pin_grid(s.parts[i].pin_index(pin))
    return tuple(p)


def link(*pts, v=False):
    """orthogonal wire through the points (an elbow is added where two points are not aligned)"""
    pts = [pt(p) for p in pts]
    out = [pts[0]]
    for q in pts[1:]:
        a = out[-1]
        if a == q:
            continue
        if a[0] != q[0] and a[1] != q[1]:
            out.append((a[0], q[1]) if v else (q[0], a[1]))
        out.append(q)
    if len(out) > 1:
        _W(*out)


def key():
    _n[0] += 1
    return f"k{_n[0]}"


def part(name, x, y, k=None, **kw):
    k = k or key(); A(name, x, y, k, **kw); return k


def gnd(x, y):
    """ground whose pin is at (x, y)"""
    return part("ground", x, y + 2)


def rail(x, y, val):
    """+rail whose pin is at (x, y)"""
    return part("rail_up", x, y - 2, value=val)


def shunt(kind, x, y, val, k=None, **kw):
    """vertical part from node (x, y) down to a ground symbol; returns key"""
    k = part(kind, x, y + 4, k, rot=1, value=val, **kw)
    link(f"{k}.-" if kind == "capacitor_pol" else f"{k}.2", (x, y + 8))
    gnd(x, y + 8)
    return k


def netlabel(x, y, text):
    return part("net_label", x, y, value=text)


# ================================================================ power: 9 VDC -> 7805 -> +5 -> T/R deck -> +R / +T
rail(150, 70, "9 VDC")
part("reg_fixed", 162, 74, "U4", ref=4, value="7805")
link((150, 70), (150, 74), "U4.IN")
k = part("capacitor_pol", 154, 78, rot=1, value="47u"); link((154, 74), f"{k}.+"); link(f"{k}.-", (154, 86)); gnd(154, 86)
link("U4.GND", (162, 86)); gnd(162, 86)
k = part("capacitor_pol", 172, 78, rot=1, value="47u"); link((172, 74), f"{k}.+"); link(f"{k}.-", (172, 86)); gnd(172, 86)
part("switch_spdt", 184, 74, "SW1D", ref=1, unit=4)
link("U4.OUT", (172, 74), "SW1D.C")
rail(192, 70, "+R"); link("SW1D.A", (192, 70))
part("rail_down", 192, 80, value="+T"); link("SW1D.B", (192, 78))
note(176, 66, "SW1D ?")

# ================================================================ T/R deck: three decks down the left (throws on the left)
part("switch_spdt", 56, 14, "SW1A", ref=1, unit=1, mirror=True)
part("switch_spdt", 56, 53, "SW1B", ref=1, unit=2, mirror=True)
part("switch_spdt", 56, 88, "SW1C", ref=1, unit=3, mirror=True)
note(50, 8, "SW1A"); note(57, 47, "SW1B"); note(53, 96, "SW1C")
note(41, 7, "TX"); note(41, 18, "RX")
note(43, 49, "RX"); note(43, 58, "TX")
note(49, 92, "RX")

# ---------------------------------------------------------------- microphone with diode clamp (TX audio)
rail(8, 3, "+T")
part("resistor", 8, 7, "RM", rot=1, value="1k")
part("mic", 4, 14, "MK1")
link("RM.1", (8, 3)); link("RM.2", "MK1.1")
link("MK1.2", (3, 19)); gnd(3, 19)
part("capacitor", 15, 12, "CM1", value="1u")
link((8, 12), "CM1.1")
part("diode", 21, 16, "D1", rot=1, value="1N914")
part("diode", 21, 24, "D2", rot=3, value="1N914")
link("CM1.2", "D1.A"); link("D1.K", "D2.K"); link("D2.A", (21, 29)); gnd(21, 29)
shunt("resistor", 29, 12, "10k")
link((21, 12), (29, 12))
part("capacitor", 36, 12, "CM2", value="3.3u?")
link((29, 12), "CM2.1")
link("CM2.2", (46, 12), "SW1A.A")
note(2, 24, "MIC")

# ---------------------------------------------------------------- 9.6 MHz crystal ladder filter (4 crystals)
FY = 38
xs = [14, 22, 30, 38, 46]
for i in range(4):
    part("crystal", xs[i] + 4, FY, f"XF{i+1}", value=None)
link((xs[0], FY), "XF1.1")
for i in range(3):
    link(f"XF{i+1}.2", f"XF{i+2}.1")
for i, x in enumerate(xs):
    shunt("capacitor", x, FY, "18p" if i in (0, 4) else "22p")
shunt("resistor", 10, FY, "430"); link((10, FY), (14, FY))
shunt("resistor", 53, FY, "430"); link((46, FY), (53, FY))
link((46, FY), (46, 18), "SW1A.B")                        # filter output (RX) to SW1A
link((14, FY), (14, 33), (6, 33), (6, 51), "SW1B.A")      # filter input from SW1B (RX)
note(4, 30, "9.6 MHz CRYSTAL FILTER, 4 x 9.6 MHz")

# ---------------------------------------------------------------- U1 SA602: BFO + product detector / balanced modulator
part("ic", 86, 17, "U1", ref=1, value="U1 SA602", param=ic_param(4, 4, w=6),
     pinnames=["IN", "IN", "GND", "OUT", "OUT", "OSC", "OSC", "VCC"])
part("capacitor", 70, 14, "CU1", value="47n")
link("SW1A.C", "CU1.1"); link("CU1.2", "U1.1")
link("U1.2", (74, 16)); shunt("capacitor", 74, 16, "47n")
link("U1.3", (76, 18), (76, 30)); gnd(76, 30)
link("U1.5", (97, 14), (97, 2))
part("capacitor", 104, 8, "CA1", value="100n")
link((97, 8), "CA1.1")
part("port", 97, 2, "PU1", value="U1 OUT ?", param=1)
part("crystal", 108, 16, "XB", value="9.6M")
link("U1.6", "XB.1")
part("cap_trim", 112, 20, "CB1", rot=1, value="12p")
link("XB.2", (112, 16), "CB1.1"); link("CB1.2", (112, 24)); gnd(112, 24)
part("capacitor", 101, 20, "CB2", rot=1, value="47p")
link((101, 16), "CB2.1")
link("U1.7", (97, 18), (97, 24), (101, 24), "CB2.2")
shunt("capacitor", 97, 24, "47p")
part("resistor", 104, 34, "RU1", value="47")
link("U1.8", (99, 20), (99, 34), "RU1.1")
link("RU1.2", (110, 34), (118, 34)); rail(118, 34, "+5V")
shunt("capacitor", 110, 34, "100n")
note(66, 3, "BFO / PRODUCT DETECTOR")

# ---------------------------------------------------------------- U3 LM386 audio amp, volume pot, speaker
part("potentiometer", 114, 12, "VR", rot=1, value="10k")
link("CA1.2", "VR.1")
link("VR.2", (114, 16)); gnd(114, 16)
part("resistor", 122, 12, "R22", value="22?")
link("VR.W", "R22.1")
part("ic", 140, 17, "U3", ref=3, value="U3 LM386", param=ic_param(4, 4, w=6),
     pinnames=["GAIN", "-IN", "+IN", "GND", "OUT", "VS", "BYP", "GAIN"])
link("R22.2", (126, 12), (126, 18), "U3.3")
link("U3.2", (131, 16), (131, 20), "U3.4"); gnd(131, 20)
link("U3.6", (153, 16)); rail(153, 16, "+R")
shunt("capacitor", 150, 16, "100n")
part("capacitor_pol", 140, 30, "CG", value="10u")
link("U3.8", (149, 20), (149, 30), "CG.-")
link("U3.1", (128, 14), (128, 30), "CG.+")
link("U3.5", (150, 14), (150, 8))
part("capacitor_pol", 160, 8, "CO", value="220u")
link((150, 8), "CO.+")
part("resistor", 164, 12, "RZ", rot=1, value="10")
part("capacitor", 164, 20, "CZ", rot=1, value="47n")
link("CO.-", (164, 8), "RZ.1"); link("RZ.2", "CZ.1"); link("CZ.2", (164, 24)); gnd(164, 24)
part("speaker", 180, 8, "LS1")
link((164, 8), (172, 8), (172, 7), "LS1.1")
link("LS1.2", (170, 9)); gnd(170, 9)
note(166, 3, "SPEAKER"); note(120, 3, "AUDIO AMP")

# ---------------------------------------------------------------- BS170 AGC
part("diode", 162, 38, "D3", mirror=True, value="1N914")
link((168, 8), (168, 38), "D3.A")
link((164, 8), (168, 8))
part("capacitor_pol", 156, 42, "CAG", rot=1, value="10u")
link("D3.K", (156, 38), "CAG.+"); link("CAG.-", (156, 46)); gnd(156, 46)
shunt("resistor", 152, 38, "1M"); link((156, 38), (152, 38))
part("resistor", 147, 38, "RAG", value="4.7k")
link((152, 38), "RAG.2")
shunt("resistor", 143, 38, "10k**"); link("RAG.1", (143, 38))
part("nmos", 136, 40, "Q4", mirror=True, value="BS170")
link((143, 38), (141, 38), (141, 41), "Q4.G")
link("Q4.D", (134, 34), (126, 34), (126, 18))
link("Q4.S", (134, 44)); gnd(134, 44)
note(122, 30, "AGC"); 

# ---------------------------------------------------------------- U2 SA602: RX/TX mixer
part("ic", 88, 75, "U2", ref=2, value="U2 SA602", param=ic_param(4, 4, w=6), mirror=True, rot=2,
     pinnames=["IN", "IN", "GND", "OUT", "OUT", "OSC", "OSC", "VCC"])
part("capacitor", 72, 72, "CI1", value="1n")
link("U2.4", "CI1.2"); link("CI1.1", (68, 72), (68, 53), "SW1B.C")
link("SW1C.C", (64, 88), (64, 76))
link((64, 76), "U2.2")
link("U2.1", (74, 78)); shunt("capacitor", 74, 78, "47n")
link("U2.3", (78, 74), (78, 98)); gnd(78, 98)
part("resistor", 100, 72, "RU2", value="47")
link("U2.8", "RU2.1")
link("RU2.2", (116, 72)); rail(116, 72, "+5V")
shunt("capacitor", 106, 72, "100n"); shunt("capacitor_pol", 112, 72, "47u?")
link("U2.5", (98, 78)); shunt("resistor", 98, 78, "470")
note(78, 66, "RX / TX MIXER")


# ---------------------------------------------------------------- U2 LO: VFO 5.6-5.8 MHz (2N2222 Colpitts)
BY = 108
for x, kind, val in [(50, "inductor_var", "L?"), (59, "cap_trim", "4p"), (68, "capacitor", "20p N750"), (80, "varcap", "TUNE")]:
    shunt(kind, x, BY, val)
link((50, BY), (80, BY))
part("capacitor", 84, BY, "CV1", value="20p NP0")
link((80, BY), "CV1.1")
part("npn", 92, BY, "Q1", value="Q1 2N2222")
link("CV1.2", "Q1.B")
shunt("resistor", 88, BY, "1k")
part("resistor", 88, 102, "RB", rot=1, value="470k***", flip=True)
link("RB.2", (88, BY)); link("RB.1", (88, 96), (94, 96), "Q1.C"); rail(94, 96, "+3.5V")
shunt("capacitor", 94, 112, "100n")
link("Q1.E", (98, 112)); shunt("capacitor", 98, 112, "10n")
link((98, 112), (102, 112), (102, 92))
part("capacitor", 102, 88, "CLO", rot=1, value="1n")
link("CLO.2", (102, 92)); link("CLO.1", (102, 76), "U2.6")
note(53, 123, "VFO 5.6 - 5.8 MHz")

# ---------------------------------------------------------------- TX: 3.9 MHz BPF, Q2, Q3, output BPF, antenna
link("SW1B.B", (48, 55), (48, 58), (24, 58))
shunt("inductor", 48, 58, "10u?"); shunt("cap_trim", 41, 58, "4p"); shunt("resistor", 34, 58, "400?")
part("capacitor", 24, 62, "CQ1", rot=1, value="1n")
link((24, 58), "CQ1.1")
part("npn", 28, 78, "Q2", value="Q2 2N2222")
link("CQ1.2", "Q2.B")
link("Q2.B", (20, 78)); part("resistor", 20, 74, "RQ1", rot=1, value="10k"); rail(20, 70, "+T")
link("RQ1.2", (20, 78)); shunt("resistor", 20, 78, "10k")
part("resistor", 30, 70, "RQ2", rot=1, value="1k*"); rail(30, 66, "+T")
link("RQ2.2", "Q2.C")
shunt("resistor", 30, 82, "2.2k")
part("capacitor", 34, 74, "CQ2", value="1n")
link("Q2.C", "CQ2.1")
part("npn", 122, 116, "Q3", value="Q3 2N2222")
link("CQ2.2", (38, 128), (114, 128), (114, 116), "Q3.B")
link((38, 100), (34, 100)); shunt("resistor", 34, 100, "270", flip=True)
part("resistor", 114, 112, "RQ3", rot=1, value="10k"); rail(114, 108, "+T")
link("RQ3.2", (114, 116))
shunt("resistor", 124, 120, "2.2")
part("inductor_ferrite", 124, 108, "RFC", rot=1, value="RFC")
link("RFC.2", "Q3.C")
part("resistor", 124, 100, "RQ4", rot=1, value="10")
link("RQ4.2", "RFC.1"); rail(124, 96, "+T")
link((124, 96), (128, 96)); shunt("capacitor", 128, 96, "100n")
part("capacitor", 136, 112, "CO4", value="4n")
link("Q3.C", "CO4.1")
link("CO4.2", (140, 112), (143, 112), (146, 112))
part("inductor", 150, 112, "LO1", value="10T?")
link((146, 112), "LO1.1")
shunt("capacitor", 143, 112, "0.4?")
shunt("cap_trim", 154, 112, "160p")
link("LO1.2", (154, 112), (164, 112), (164, 110))
part("antenna", 164, 106, "ANT1")
link((140, 112), (140, 134), (48, 134), (48, 90), "SW1C.B")
link("SW1C.A", (47, 86))
part("port", 47, 86, "PU2", value="U1 OUT ?", param=1, mirror=True)
note(18, 52, "3.9 MHz BPF"); note(130, 123, "16 mA")
note(2, 134, "* ** *** values selected on test"); note(166, 100, "ANT 50 ohm")



SPLITS = []


def normalize():
    """The SCHEM connectivity rule: a pin joins a wire only at a wire END (or by touching another pin).
    Where a pin lands in the middle of a wire (a tap on a bus), split that wire there."""
    pp = s.pin_points()
    inv = {v: k for k, v in s.names.items()}
    new = []
    for w in s.wires:
        pts = [tuple(p) for p in w]
        cur = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            dx, dy = (b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1])
            p = a
            while p != b:
                p = (p[0] + dx, p[1] + dy)
                cur.append(p) if p == b else None
                if p != b and p in pp:
                    cur.append(p); new.append(cur); cur = [p]
                    SPLITS.append((p, [f"{inv.get(i, '#%d' % i)}.{s.parts[i].pins()[j][0]}" for i, j in pp[p]]))
            if b in pp and b != pts[-1]:
                new.append(cur); cur = [b]
                SPLITS.append((b, [f"{inv.get(i, '#%d' % i)}.{s.parts[i].pins()[j][0]}" for i, j in pp[b]]))
        new.append(cur)
    s.wires[:] = [[q for q in c] for c in new if len(c) > 1]


def build(W=1240, H=890):
    b = Builder(W, H, bg="#fffdf8")
    b.rect(0, 0, W, H, fill="#fffdf8", stroke="#1d3557")
    b.rect(0, 0, W, 28, fill="#1d3557", stroke=None)
    b.text(10, 20, "QRP 75 Meter SSB Transceiver for Amateur Radio", size=13, font=1, tcolor="white", width=2)
    b.text(W - 8, 20, "by David S. Forsman, WA7JHZ", size=9, align="r", tcolor="#ffd23f", width=1)
    b.style(align="l", tcolor="#1a1a1a")
    b.cur.ops.append(schem_op(s, nets=False, wires=True))
    for x, y, t, sz in NOTES:
        b.text(OX + x * STEP, OY + y * STEP, t, size=sz, tcolor="#5c6b7a", width=1)
    b.text(W - 8, H - 8, "after qsl.net/va3iul", size=8, align="r", tcolor="#5c6b7a", width=1)
    return b


def main():
    normalize()
    raw = encode(build().build(), file=True)
    (OUT / "qrp75.sbrd").write_bytes(raw)
    (OUT / "qrp75.asm").write_text(disassemble(raw))
    render_png(decode(raw), OUT / "qrp75.png")
    print(len(s.parts), "parts", len(s.wires), "wires", s.extent(), len(raw), "bytes")


if __name__ == "__main__":
    main()
