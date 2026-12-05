"""Systematic Reed-Solomon erasure code over GF(256), Cauchy construction. Pure standard library.

k data shards (index 0..k-1) of equal size s plus up to 256-k parity shards (index k..255).
Parity shard p is  XOR_i  inv(p ^ i) * data_i   (the Cauchy matrix 1/(x_p + y_i) with x = p, y = i).
Every square submatrix of a Cauchy matrix is invertible, so ANY k of the n shards rebuild the data (MDS).
Parity indices can be generated lazily and in any order, so a sender can answer a repair request with
brand-new parity instead of re-sending a specific fragment.
"""
from __future__ import annotations

from .. import reassembly as guard

_POLY = 0x11D
EXP = [0] * 512
LOG = [0] * 256
_x = 1
for _i in range(255):
    EXP[_i] = _x
    LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= _POLY
for _i in range(255, 512):
    EXP[_i] = EXP[_i - 255]


def gmul(a: int, b: int) -> int:
    return 0 if a == 0 or b == 0 else EXP[LOG[a] + LOG[b]]


def ginv(a: int) -> int:
    if a == 0:
        raise ZeroDivisionError
    return EXP[255 - LOG[a]]


_TAB: dict[int, bytes] = {}


def _mt(c: int) -> bytes:
    t = _TAB.get(c)
    if t is None:
        t = bytes(gmul(c, x) for x in range(256))
        _TAB[c] = t
    return t


def scale(v: bytes, c: int) -> bytes:
    if c == 1:
        return v
    if c == 0:
        return bytes(len(v))
    return v.translate(_mt(c))


def xor(a: bytes, b: bytes) -> bytes:
    n = len(a)
    return (int.from_bytes(a, "big") ^ int.from_bytes(b, "big")).to_bytes(n, "big")


def coeff(parity_idx: int, data_idx: int) -> int:
    return ginv(parity_idx ^ data_idx)


def parity_shard(data: list[bytes], parity_idx: int) -> bytes:
    """data: k equal-length shards. parity_idx in [k, 255]."""
    k = len(data)
    if not (k <= parity_idx <= 255):
        raise ValueError("parity index must be in [k, 255]")
    acc = int(0).to_bytes(len(data[0]), "big")
    acc_i = 0
    for i, d in enumerate(data):
        acc_i ^= int.from_bytes(scale(d, coeff(parity_idx, i)), "big")
    return acc_i.to_bytes(len(data[0]), "big")


def solve(k: int, got: dict[int, bytes]) -> list[bytes] | None:
    """Recover the k data shards from any k (or more) distinct shards in `got` ({index: shard}).
    Returns None if fewer than k are present."""
    guard.check_count(k, 255)
    if len(got) > 256:
        raise guard.ReassemblyError("too many PARTS shards")
    if not got:
        return None
    s = len(next(iter(got.values())))
    guard.reconstruction_size(k, s)
    used = 0
    for i, v in got.items():
        guard.check_index(i, 256)
        if len(v) != s:
            raise guard.ReassemblyError("FEC shard width mismatch")
        used = guard.add_bytes(used, s)
    if len(got) < k:
        return None
    have_data = {i: v for i, v in got.items() if i < k}
    missing = [i for i in range(k) if i not in have_data]
    if not missing:
        return [have_data[i] for i in range(k)]
    e = len(missing)
    pars = sorted(i for i in got if i >= k)[:e]
    if len(pars) < e:
        return None
    # right-hand side: parity minus the contribution of the data shards we have
    rhs = []
    for p in pars:
        acc = int.from_bytes(got[p], "big")
        for i, d in have_data.items():
            acc ^= int.from_bytes(scale(d, coeff(p, i)), "big")
        rhs.append(acc.to_bytes(s, "big"))
    # e x e Gauss-Jordan over GF(256): A[r][c] = coeff(pars[r], missing[c])
    A = [[coeff(p, m) for m in missing] for p in pars]
    for col in range(e):
        piv = next(r for r in range(col, e) if A[r][col])
        A[col], A[piv] = A[piv], A[col]
        rhs[col], rhs[piv] = rhs[piv], rhs[col]
        iv = ginv(A[col][col])
        A[col] = [gmul(iv, x) for x in A[col]]
        rhs[col] = scale(rhs[col], iv)
        for r in range(e):
            if r != col and A[r][col]:
                f = A[r][col]
                A[r] = [x ^ gmul(f, y) for x, y in zip(A[r], A[col])]
                rhs[r] = xor(rhs[r], scale(rhs[col], f))
    rec = dict(zip(missing, rhs))
    return [have_data[i] if i in have_data else rec[i] for i in range(k)]
