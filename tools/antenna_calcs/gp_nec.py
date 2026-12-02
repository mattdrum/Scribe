"""NEC2 (PyNEC / necpp) design check for the gallery's 2 m quarter-wave ground-plane vertical.

Free space, 145.0 MHz, 4 mm aluminium rods, four radials drooping 45 degrees below horizontal, radials
5 % longer than the radiator, joined to the feed point through 20 mm spokes (so the wires do not all
collide at one point). The script bisects the radiator length for X = 0, then reports the feed
impedance, SWR(50 ohm) across 144-146 MHz and the peak gain.
Run: python gp_nec.py   (needs `pip install PyNEC numpy`; the test-suite does not need it)"""
import math
import numpy as np
from PyNEC import nec_context

F_MHZ = 145.0
ROD_R = 0.002
DROOP = 45.0
RADIAL_FACTOR = 1.05
HUB = 0.02
GAP = 0.004


def run(L, f=F_MHZ, droop=DROOP, k=RADIAL_FACTOR, seg=21, pattern=False):
    c = nec_context()
    g = c.get_geometry()
    g.wire(1, seg, 0, 0, GAP, 0, 0, GAP + L, ROD_R, 1, 1)
    Lr = k * L
    dz = -math.sin(math.radians(droop)) * Lr
    dr = math.cos(math.radians(droop)) * Lr
    for i in range(4):
        a = math.pi / 2 * i
        hx, hy = HUB * math.cos(a), HUB * math.sin(a)
        g.wire(2 + i, 3, 0, 0, 0, hx, hy, 0, ROD_R, 1, 1)
        g.wire(6 + i, seg, hx, hy, 0, hx + dr * math.cos(a), hy + dr * math.sin(a), dz, ROD_R, 1, 1)
    g.wire(10, 1, 0, 0, 0, 0, 0, GAP, ROD_R, 1, 1)          # feed segment carries the source
    c.geometry_complete(0)
    c.gn_card(-1, 0, 0, 0, 0, 0, 0, 0)
    c.ex_card(0, 10, 1, 0, 1.0, 0, 0, 0, 0, 0)
    c.fr_card(0, 1, f, 0)
    c.xq_card(0)
    out = {"z": complex(c.get_impedance_real(0), c.get_impedance_imag(0))}
    if pattern:
        c.rp_card(0, 181, 1, 0, 0, 0, 0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0)
        G = np.array(c.get_radiation_pattern(0).get_gain()).ravel()
        out["peak"] = float(G.max())
        out["peak_theta"] = int(G.argmax())
    return out


def swr(z, z0=50):
    g = abs((z - z0) / (z + z0))
    return (1 + g) / (1 - g)


if __name__ == "__main__":
    lo, hi = 0.38, 0.56
    for _ in range(40):
        mid = (lo + hi) / 2
        if run(mid)["z"].imag < 0:
            lo = mid
        else:
            hi = mid
    L = (lo + hi) / 2
    lam = 299.792458 / F_MHZ
    print(f"lambda = {lam*1000:.1f} mm, lambda/4 = {lam/4*1000:.1f} mm, ARRL 234/f ft = {234/F_MHZ*304.8:.1f} mm")
    print(f"NEC resonant radiator = {L*1000:.1f} mm (velocity factor {L/(lam/4):.3f}); radials {RADIAL_FACTOR*L*1000:.1f} mm")
    Lr = round(L * 1000) / 1000
    r = run(Lr, pattern=True)
    print(f"L={Lr*1000:.0f} mm: Z = {r['z'].real:.1f}{r['z'].imag:+.1f}j, SWR50 = {swr(r['z']):.2f}, "
          f"peak gain {r['peak']:.2f} dBi at theta {r['peak_theta']} (90 = horizon)")
    for f in (144.0, 145.0, 146.0):
        print(f"  {f} MHz  SWR50 {swr(run(Lr, f=f)['z']):.2f}")
