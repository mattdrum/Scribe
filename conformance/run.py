#!/usr/bin/env python3
"""Run the conformance vectors against the Python reference decoder and renderer.

    python conformance/run.py           # exit status 0 when every vector passes

For each NAME.sbrd the decoded summary must equal NAME.json; each expected PNG must match the
rendered one (mean absolute error under 1.0 on 0-255, which absorbs anti-aliasing differences
between cairo builds). The Rust core runs the same vectors from
`app/core/tests/conformance_vectors.rs`. A third implementation needs only `summarize()` in build.py
as its specification of the summary.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as B  # noqa: E402


def png_mae(a: bytes, b: bytes) -> float:
    from PIL import Image, ImageChops
    ia, ib = Image.open(io.BytesIO(a)).convert("RGBA"), Image.open(io.BytesIO(b)).convert("RGBA")
    if ia.size != ib.size:
        return 255.0
    diff = ImageChops.difference(ia, ib).convert("L")
    return sum(i * c for i, c in enumerate(diff.histogram())) / (diff.size[0] * diff.size[1])


def run():
    failures, n = [], 0
    for group in ("valid", "invalid", "truncated"):
        for p in sorted((HERE / group).glob("*.sbrd")):
            n += 1
            label = f"{group}/{p.stem}"
            data = p.read_bytes()
            meta = json.loads(p.with_suffix(".json").read_text())
            got = B.summarize(data)
            for key in ("strict", "best_effort"):
                if got[key] != meta[key]:
                    failures.append(f"{label}: {key} decode gave {got[key]}, expected {meta[key]}")
            if "render" in meta and B.render_limited(data) != meta["render"]["limit_notice"]:
                failures.append(f"{label}: render limit notice expected {meta['render']['limit_notice']}")
            if "png" in meta:
                try:
                    mae = png_mae(B.render_png_bytes(data), (p.parent / meta["png"]).read_bytes())
                except Exception as e:  # noqa: BLE001
                    failures.append(f"{label}: render failed: {e}")
                else:
                    if mae >= 1.0:
                        failures.append(f"{label}: render differs from the expected PNG (MAE {mae:.2f})")
    return n, failures


if __name__ == "__main__":
    n, failures = run()
    for f in failures:
        print("FAIL", f)
    print(f"{n} vectors, {len(failures)} failures")
    sys.exit(1 if failures else 0)
