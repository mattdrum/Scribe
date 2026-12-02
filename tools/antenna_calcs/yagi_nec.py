"""NEC2 (PyNEC / necpp) check of the DK7ZB 3-element 50-ohm 2 m Yagi: 6 mm elements 1034/988/884 mm at
0/350/600 mm (DK7ZB, http://dk7zb.darc.de/2m_veryshort/3ele_28.htm). Free space, elements insulated from the
boom (boom ignored). Elements lie along x, the boom along y, forward = +y.
Run: python yagi_nec.py   (needs `pip install PyNEC numpy`; not needed by the test-suite)"""
import numpy as np
from PyNEC import nec_context

LENS = (1.034, 0.988, 0.884)
POS = (0.0, 0.350, 0.600)


def run(f_mhz, lens=LENS, pos=POS, rad=0.003, seg=31):
    ctx = nec_context()
    g = ctx.get_geometry()
    for i, (L, y) in enumerate(zip(lens, pos)):
        g.wire(i + 1, seg, -L / 2, y, 0, L / 2, y, 0, rad, 1, 1)
    ctx.geometry_complete(0)
    ctx.gn_card(-1, 0, 0, 0, 0, 0, 0, 0)
    ctx.ex_card(0, 2, (seg + 1) // 2, 0, 1.0, 0, 0, 0, 0, 0)     # source on the middle segment of the radiator
    ctx.fr_card(0, 1, f_mhz, 0)
    ctx.rp_card(0, 181, 360, 0, 0, 0, 0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0)   # theta0 phi0 dtheta dphi
    G = np.array(ctx.get_radiation_pattern(0).get_gain())               # [theta 0..180][phi 0..359], dBi
    z = complex(ctx.get_impedance_real(0), ctx.get_impedance_imag(0))
    fwd, back = G[90, 90], G[90, 270]
    def bw(vals, c):
        up = 0
        while up < 180 and vals[(c + up + 1) % len(vals)] > vals[c] - 3:
            up += 1
        dn = 0
        while dn < 180 and vals[(c - dn - 1) % len(vals)] > vals[c] - 3:
            dn += 1
        return up + dn + 1
    e_bw = bw(G[90, :], 90)                       # horizontal plane = E-plane (elements horizontal along x)
    h_bw = bw(np.concatenate([G[:, 90], G[::-1, 270][1:-1]]), 90)   # vertical plane through the boom
    return dict(f=f_mhz, z=z, gain_dbi=float(fwd), gain_dbd=float(fwd) - 2.15, fb=float(fwd - back),
                peak=float(G.max()), e_bw=e_bw, h_bw=h_bw)


def swr(z, z0=50):
    g = abs((z - z0) / (z + z0))
    return (1 + g) / (1 - g)


if __name__ == "__main__":
    for f in (144.0, 144.3, 145.0, 146.0):
        r = run(f)
        print(f"{f:6.1f} MHz  Z={r['z'].real:5.1f}{r['z'].imag:+5.1f}j  SWR50={swr(r['z']):.2f}  "
              f"G={r['gain_dbi']:.2f} dBi ({r['gain_dbd']:.2f} dBd, peak {r['peak']:.2f})  "
              f"F/B={r['fb']:.1f} dB  E-3dB={r['e_bw']}  H-3dB={r['h_bw']}")
