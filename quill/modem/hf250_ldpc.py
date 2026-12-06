"""Reproducible layered sum-product LDPC on the existing HF250 check graph."""

import numpy as np
from numba import njit

SCALE = 2048
# At 16 natural-log units the rounded correction and every subsequent one is zero.
CORRECTION = np.rint(SCALE * np.log1p(np.exp(-np.arange(16 * SCALE + 1) / SCALE))).astype(np.int32)


@njit(cache=True)
def combine(a, b):
    signed = min(abs(a), abs(b))
    if (a < 0) != (b < 0):
        signed = -signed
    return signed + CORRECTION[min(abs(a + b), 16 * SCALE)] - CORRECTION[min(abs(a - b), 16 * SCALE)]


@njit(cache=True)
def information(checks, soft, iterations=60):
    likelihood = np.rint(np.clip(soft, -30.0, 30.0) * SCALE).astype(np.int32)
    messages = np.zeros(checks.shape, np.int32)
    q = np.empty(checks.shape[1], np.int32)
    fw = q.copy()
    bw = q.copy()
    for _ in range(iterations):
        for i in range(checks.shape[0]):
            length = 0
            for j, v in enumerate(checks[i]):
                if v < 0:
                    break
                q[j] = likelihood[v] - messages[i, j]
                length += 1
            last = length - 1
            fw[0] = q[0]
            bw[last] = q[last]
            for j in range(1, length):
                fw[j] = combine(fw[j - 1], q[j])
                bw[last - j] = combine(bw[last - j + 1], q[last - j])
            for j in range(length):
                update = bw[1] if j == 0 else fw[j - 1] if j == last else combine(fw[j - 1], bw[j + 1])
                update = min(25 * SCALE, max(-25 * SCALE, update))
                messages[i, j] = update
                likelihood[checks[i, j]] = q[j] + update
        ok = True
        for row in checks:
            parity = False
            for v in row:
                if v < 0:
                    break
                parity ^= likelihood[v] < 0
            if parity:
                ok = False
                break
        if ok:
            return (likelihood < 0).astype(np.uint8), True
    return (likelihood < 0).astype(np.uint8), False
