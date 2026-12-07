"""Byte cost of the proposed native primitive op M3_PRIM (draft encoding, core varints)."""
import sys
sys.path.insert(0, "/workspace/scribe-02/import3d")
from scribe_ops import ops_bytes
import prims as P


def u_len(v):
    n = 1
    while v >= 128:
        v >>= 7; n += 1
    return n


# kind -> list of size fields (order fixed)
FIELDS = {"sphere": ["r"], "torus": ["R", "r"], "box": ["sx", "sy", "sz"], "cylinder": ["r", "h"],
          "cone": ["rb", "rt", "h"], "capsule": ["r", "h"], "wedge": ["sx", "sy", "sz"],
          "pyramid": ["sx", "h", "sz"], "wheel": ["R", "width", "spokes"]}
KIND = {k: i for i, k in enumerate(FIELDS)}


def prim_bytes(kind, sizes, mid=1, paint=16, flags=0, length_prefixed=True):
    """b op, [u len], u id, b kind|flags, u paint, u sizes..."""
    body = u_len(mid) + 1 + u_len(paint) + sum(u_len(s) for s in sizes)
    return 1 + (u_len(body) if length_prefixed else 0) + body


if __name__ == "__main__":
    ex = {"sphere": [50], "torus": [60, 20], "box": [80, 40, 60], "cylinder": [30, 80], "cone": [40, 0, 80],
          "capsule": [20, 60], "wedge": [60, 40, 80], "pyramid": [60, 70, 60], "wheel": [50, 20, 5]}
    for k, s in ex.items():
        print(f"{k:9s} {prim_bytes(k, s)} B (length-prefixed)  {prim_bytes(k, s, length_prefixed=False)} B (plain)")
