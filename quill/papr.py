"""PAPR of the multicarrier QUILL-F waveforms (RRC alpha=0.25 pulse shaping, QPSK, random data)."""
import numpy as np
def rrc(alpha, sps, span):
    t = np.arange(-span * sps, span * sps + 1) / sps
    h = np.zeros_like(t)
    for i, x in enumerate(t):
        if abs(x) < 1e-9: h[i] = 1 - alpha + 4 * alpha / np.pi
        elif abs(abs(x) - 1 / (4 * alpha)) < 1e-9:
            h[i] = alpha / np.sqrt(2) * ((1 + 2 / np.pi) * np.sin(np.pi / (4 * alpha)) + (1 - 2 / np.pi) * np.cos(np.pi / (4 * alpha)))
        else:
            h[i] = (np.sin(np.pi * x * (1 - alpha)) + 4 * alpha * x * np.cos(np.pi * x * (1 + alpha))) / (np.pi * x * (1 - (4 * alpha * x) ** 2))
    return h / np.sqrt((h ** 2).sum())
rng = np.random.default_rng(0)
def papr(Nc, rs, spacing, nsym=6000, alpha=0.25, sps=16):
    fs = rs * sps; h = rrc(alpha, sps, 8); tot = None
    n = nsym * sps; t = np.arange(n + len(h) - 1) / fs
    for k in range(Nc):
        s = (rng.choice([-1, 1], nsym) + 1j * rng.choice([-1, 1], nsym)) / np.sqrt(2)
        up = np.zeros(n, complex); up[::sps] = s
        x = np.convolve(up, h) * np.exp(2j * np.pi * (k - (Nc - 1) / 2) * spacing * t)
        tot = x if tot is None else tot + x
    p = np.abs(tot[len(h):-len(h)]) ** 2; return 10 * np.log10(np.percentile(p, 99.9) / p.mean()), 10 * np.log10(p.max() / p.mean())
for name, a in (("F2 8x40Bd", (8, 40, 50)), ("F3 4x80Bd", (4, 80, 100))):
    print(name, "PAPR@99.9%% = %.1f dB, peak %.1f dB" % papr(*a))
