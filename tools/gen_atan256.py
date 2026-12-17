"""Generate the CONIC first-octant table, in 1/1024 turns (nearest integer)."""
import json
import math
from pathlib import Path

if __name__ == "__main__":
    table = [math.floor(math.atan(k / 256) * 1024 / math.tau + 0.5) for k in range(256)]
    (Path(__file__).resolve().parents[1] / "spec/library/atan256.json").write_text(
        json.dumps(table) + "\n", encoding="ascii")
