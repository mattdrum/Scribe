"""Demo schematics, authored the way a sender would: parts placed on the grid plus
explicit wires. The netlist variant is derived from the wires (connectivity)."""
from .schem import Schematic


def qrp_tx():
    """40 m crystal-controlled 2-transistor QRP CW transmitter: Colpitts oscillator,
    class-C PA, 5-element low-pass filter."""
    s = Schematic(origin=(0, 30), step=6)
    A = s.add
    A("rail_up", 4, 4, "VCC", value="+12V")
    A("key", 12, 6, "K1")
    A("capacitor", 20, 12, "C4", rot=1, value="100n")
    A("ground", 20, 18, "G1")
    A("resistor", 30, 14, "R1", rot=1, value="47k")
    A("crystal", 26, 30, "X1", rot=1, value="7.030M", flip=True)
    A("ground", 26, 36, "G2")
    A("npn", 40, 22, "Q1", value="2N2222A")
    A("capacitor", 38, 30, "C1", value="100p", flip=True)
    A("capacitor", 42, 34, "C2", rot=1, value="470p")
    A("ground", 42, 40, "G3")
    A("resistor", 50, 32, "R2", rot=1, value="470")
    A("ground", 50, 38, "G4")
    A("inductor_ferrite", 42, 10, "L1", rot=1, value="100u", flip=True)
    A("capacitor", 56, 14, "C3", value="10n", flip=True)
    A("resistor", 60, 30, "R3", rot=1, value="220")
    A("ground", 60, 36, "G5")
    A("npn", 68, 22, "Q2", value="2N2222A")
    A("ground", 70, 28, "G6")
    A("inductor_ferrite", 70, 10, "L2", rot=1, value="22u", flip=True)
    A("capacitor", 78, 14, "C5", value="100n", flip=True)
    A("capacitor", 86, 18, "C6", rot=1, value="820p")
    A("ground", 86, 24, "G7")
    A("inductor", 93, 14, "L3", value=(1.1e-6, "T37-2"), flip=True)
    A("capacitor", 100, 18, "C7", rot=1, value="1.5n")
    A("ground", 100, 24, "G8")
    A("inductor", 107, 14, "L4", value=(1.1e-6, "T37-2"), flip=True)
    A("capacitor", 114, 18, "C8", rot=1, value="820p")
    A("ground", 114, 24, "G9")
    A("conn_bnc", 124, 14, "J1")
    A("ground", 124, 19, "G10")
    W = s.wire
    W("VCC.1", "K1.1")
    W("K1.2", "L2.1")
    W((20, 6), "C4.1"); W((30, 6), "R1.1"); W((42, 6), "L1.1")
    W("X1.1", (26, 22), "Q1.B")
    W("R1.2", (30, 22)); W("C1.1", (34, 22))
    W("Q1.E", "C1.2")
    W((42, 28), "R2.1")
    W("Q1.C", "L1.2"); W("L1.2", "C3.1")
    W("C3.2", (60, 22), "Q2.B"); W("R3.1", (60, 22))
    W("Q2.C", "L2.2"); W("L2.2", "C5.1")
    W("C5.2", "C6.1"); W("C6.1", "L3.1")
    W("L3.2", "C7.1"); W("C7.1", "L4.1")
    W("L4.2", "C8.1"); W("C8.1", "J1.C")
    title = "40 m QRP CW transmitter: Colpitts crystal oscillator, class-C PA, 5-pole LPF (about 1 W)"
    return s, title, (780, 300), []



def tuner():
    """QRP T-match antenna tuner with a resistive SWR bridge and LED null indicator
    (Emtech ZM-2 style). S1 selects TUNE (through the bridge) or OPERATE (bypass)."""
    s = Schematic(origin=(0, 30), step=6)
    A = s.add
    A("conn_so239", 6, 14, "J1", mirror=True, value="TX")
    A("ground", 6, 19, "G1")
    A("switch_spdt", 18, 14, "S1")
    A("resistor", 32, 6, "R1", value="51")
    A("resistor", 32, 14, "R2", value="51")
    A("resistor", 40, 18, "R3", rot=1, value="51")
    A("ground", 40, 24, "G2")
    A("led", 46, 10, "D1", rot=1, value="RED")
    A("varcap", 58, 6, "C1", value="365p")
    A("varcap", 70, 6, "C2", value="365p")
    A("inductor_var", 64, 12, "L1", rot=1, value="28u")
    A("ground", 64, 18, "G3")
    A("conn_so239", 82, 6, "J2", value="ANT")
    A("ground", 82, 11, "G4")
    W = s.wire
    W("J1.C", "S1.C")
    W("S1.A", (24, 12), (24, 6), "R1.1")
    W((24, 12), (26, 12), (26, 14), "R2.1")
    W("R1.2", "D1.A")
    W("R2.2", "R3.1"); W("R3.1", (46, 14), "D1.K")
    W("D1.A", "C1.1")
    W("S1.B", (22, 28), (52, 28), (52, 6))
    W("C1.2", "C2.1"); W((64, 6), "L1.1")
    W("C2.2", "J2.C")
    title = "QRP T-match tuner with resistive SWR bridge (LED dark = 1:1)"
    notes = [((23, 10), "TUNE"), ((23, 19), "OPERATE")]
    return s, title, (520, 205), notes


def regen():
    """One-tube regenerative receiver (6C4 triode, grid-leak detector, tickler feedback)."""
    s = Schematic(origin=(0, 40), step=6)
    A = s.add
    A("antenna", 6, 6, "ANT")
    A("capacitor", 6, 14, "C1", rot=1, value="10p")
    A("inductor", 16, 26, "L1", rot=1, value="16u")
    A("varcap", 24, 26, "C2", rot=1, value="365p")
    A("ground", 16, 32, "G1"); A("ground", 24, 32, "G2")
    A("resistor", 30, 14, "R1", value="2.2M", flip=True)
    A("capacitor", 30, 22, "C3", value="100p", flip=True)
    A("triode", 46, 22, "V1", value="6C4")
    A("ground", 45, 29, "G3")
    A("inductor", 46, 11, "L2", rot=1, value=(3e-6, "tickler"))
    A("varcap", 38, 9, "C4", rot=1, value="100p", flip=True)
    A("ground", 38, 15, "G4")
    A("inductor_ferrite", 54, 5, "L3", value="2.5m", flip=True)
    A("capacitor", 62, 9, "C5", rot=1, value="1n")
    A("ground", 62, 15, "G5")
    A("headphones", 70, 1, "J1", value="2k")
    A("battery", 78, 12, "BT1", rot=1, value="45V")
    A("ground", 78, 18, "G6")
    A("heater", 58, 22, "V1H", value="6.3V", ref=2)
    A("ground", 57, 31, "G7")
    A("net_label", 59, 30, "NH", value="6.3V AC")
    W = s.wire
    W("ANT.1", "C1.1")
    W("C1.2", (6, 22), "L1.1")
    W("L1.1", "C2.1"); W("C2.1", "C3.1")
    W((26, 22), (26, 14), "R1.1")
    W("R1.2", (34, 14), (34, 22))
    W("C3.2", "V1.G")
    W("V1.P", "L2.2")
    W("L2.1", (46, 5), "L3.1"); W((46, 5), (38, 5), "C4.1")
    W("L3.2", "C5.1"); W("C5.1", (69, 5), "J1.1")
    W("J1.2", (71, 5), (78, 5), "BT1.+")
    W("V1H.H1", "G7.1"); W("V1H.H2", "NH.1")
    title = "One-tube regen receiver (6C4, grid-leak detector)"
    return s, title, (560, 260), []


def opamp_filter():
    """Two-stage multiple-feedback band-pass CW audio filter, f0 = 700 Hz, Q = 5 per stage."""
    s = Schematic(origin=(30, 20), step=6)
    A = s.add
    for k, dx in enumerate((0, 46)):
        n = str(k + 1)
        if k == 0:
            A("port", 4 + dx, 20, "IN", mirror=True, value="AF IN")
        A("resistor", 12 + dx, 20, "R1" + n, value="110k")
        A("resistor", 20 + dx, 24, "R2" + n, rot=1, value="2.4k")
        A("ground", 20 + dx, 30, "GA" + n)
        A("capacitor", 26 + dx, 20, "C1" + n, value="10n", flip=True)
        A("capacitor", 30 + dx, 8, "C2" + n, value="10n", flip=True)
        A("resistor", 38 + dx, 14, "R3" + n, value="220k", flip=True)
        A("opamp", 40 + dx, 22, "U" + n, value="TL072", flip=True, ref=1, unit=k + 1)
        A("ground", 32 + dx, 26, "GB" + n)
    A("port", 96, 22, "OUT", value="AF OUT", param=1)
    W = s.wire
    for k, dx in enumerate((0, 46)):
        n = str(k + 1)
        if k == 0:
            W("IN.1", "R11.1")
        else:
            W((48, 22), (52, 22), (52, 20), "R12.1")
        W("R1" + n + ".2", "R2" + n + ".1"); W("R2" + n + ".1", "C1" + n + ".1")
        W((18 + dx, 20), (18 + dx, 8), "C2" + n + ".1")
        W("C1" + n + ".2", "U" + n + ".-")
        W((32 + dx, 20), (32 + dx, 14), "R3" + n + ".1")
        W("C2" + n + ".2", (48 + dx, 8), (48 + dx, 22))
        W("R3" + n + ".2", (48 + dx, 14))
        W("U" + n + ".OUT", (48 + dx, 22))
        W("U" + n + ".+", "GB" + n + ".1")
    W((94, 22), "OUT.1")
    title = "CW audio filter: 2 x MFB band-pass, f0 700 Hz, Q 5 per stage"
    notes = [((52, 34), "U1A, U1B: TL072, +-12 V supply")]
    return s, title, (680, 230), notes


CIRCUITS = {"qrp_tx": qrp_tx, "tuner": tuner, "regen": regen, "opamp_filter": opamp_filter}
