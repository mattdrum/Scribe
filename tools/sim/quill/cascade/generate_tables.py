"""Regenerate fixed receive coefficients directly from the existing Python modem."""

from pathlib import Path
import sys
import numpy as np
from scipy.signal import firwin
from quill.modem import hf250 as ref
from framing import RMAP
from quill_phy import PRE_TONES

out = Path(sys.argv[1])
out.mkdir(exist_ok=True)


def save(name, data, dtype):
    np.asarray(data, dtype=dtype).tofile(out / name)


for name, data in [("pre", ref.pre(True)), ("post", ref.post(True))]:
    save(name, data, "<c16")
for name, arr in [
    ("mf", ref.rrc(0.5, 4, 6)),
    ("dec", firwin(41, 0.5, window=("kaiser", 9))),
    ("up", 4 * firwin(81, 0.25, window=("kaiser", 5.0))),
]:
    save(name, arr, "<f8")
e = np.arange(2, 7)
a = ref.GM.pilot
A = np.stack([a[e + 1], a[e], a[e - 1], a[e - 2]], axis=1)
save("pil", a, "i1")
save("ls", np.linalg.pinv(A), "<f8")
save("cov", np.diag(np.linalg.inv(A.T @ A)), "<f8")
save("tones", PRE_TONES, "u1")
save("rmap", RMAP, "u1")
for wire in ref.SUPPORTED:
    m = ref.modem(wire)
    print(wire, m.code.H.shape, m.code.n, m.lay[3])
    save(f"perm{wire}", m.perm, "<u2")
    save(f"checks{wire}", np.where(m.code.H < 0, 65535, m.code.H), "<u2")
    save(f"hdr{wire}", ref.header_symbols(wire, True), "i1")
