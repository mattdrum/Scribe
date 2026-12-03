#!/usr/bin/env python3
"""Render-parity check: Python reference renderer vs the Rust core, pixel by pixel.

    cargo build --release --example render_cli --manifest-path app/core/Cargo.toml
    python app/tools/parity.py [--csv out.csv] [dir ...]

For every .sbrd under the given directories (default: samples/ and scribe/samples/), renders it
with the Python renderer (Cairo) and with the Rust core (SVG, rasterised with CairoSVG at the same
size) and compares the two. SVG rasterisation is not Cairo, so antialiasing differs along every
edge. The numbers that matter are the mean absolute error (0..255) and the share of pixels that
differ by more than 64 in any channel. A blank or wrong picture shows up as a large value.
"""
import argparse
import csv
import io
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scribe"))

import cairosvg  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from scribe.format import decode  # noqa: E402
from scribe.render import render_png, surface_to_pil  # noqa: E402

CLI = ROOT / "app/core/target/release/examples/render_cli"


def rust_render(path, tmp):
    svg = tmp / "r.svg"
    out = subprocess.run([str(CLI), str(path), str(svg)], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        return None, None, [f"rust failed: {out.stderr.strip()[:200]}"]
    lines = out.stdout.splitlines()
    w, h = (int(x) for x in lines[0].split("x"))
    notices = [l[8:] for l in lines[1:] if l.startswith("notice: ")]
    png = cairosvg.svg2png(url=str(svg), output_width=w, output_height=h, background_color="white")
    return Image.open(io.BytesIO(png)).convert("RGB"), (w, h), notices


def py_render(path, size):
    doc = decode(path.read_bytes(), policy="best-effort")
    surf = render_png(doc, size=size)
    return surface_to_pil(surf)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="*")
    ap.add_argument("--csv")
    ap.add_argument("--save", help="directory for side-by-side PNGs of the worst cases")
    ap.add_argument("--worst", type=int, default=10)
    a = ap.parse_args()
    dirs = [Path(d) for d in a.dirs] or [ROOT / "samples", ROOT / "scribe" / "samples"]
    files = sorted(p for d in dirs for p in d.rglob("*.sbrd"))
    rows = []
    tmp = Path(tempfile.mkdtemp())
    for p in files:
        rel = p.relative_to(ROOT)
        try:
            rimg, size, notices = rust_render(p, tmp)
        except Exception as e:  # noqa: BLE001
            rows.append((str(rel), "rust-error", f"{type(e).__name__}: {e}"[:80], "", "", ""))
            continue
        if rimg is None:
            rows.append((str(rel), "rust-error", notices[0], "", "", ""))
            continue
        try:
            pimg = py_render(p, size)
        except Exception as e:  # noqa: BLE001
            rows.append((str(rel), "py-skip", f"{type(e).__name__}: {e}"[:80], "", "", ""))
            continue
        if pimg.size != rimg.size:
            rows.append((str(rel), "size-mismatch", f"{pimg.size} vs {rimg.size}", "", "", ""))
            continue
        x = np.asarray(pimg, dtype=np.int16)
        y = np.asarray(rimg, dtype=np.int16)
        d = np.abs(x - y)
        mae = float(d.mean())
        frac = float((d.max(axis=2) > 64).mean() * 100)
        ink_p = float((x.min(axis=2) < 250).mean() * 100)
        ink_r = float((y.min(axis=2) < 250).mean() * 100)
        rows.append((str(rel), "ok", f"{mae:.2f}", f"{frac:.2f}", f"{ink_p:.1f}", f"{ink_r:.1f}"))
        if a.save:
            Path(a.save).mkdir(parents=True, exist_ok=True)
            both = Image.new("RGB", (pimg.width * 2 + 4, pimg.height), "red")
            both.paste(pimg, (0, 0))
            both.paste(rimg, (pimg.width + 4, 0))
            both.save(Path(a.save) / (rel.as_posix().replace("/", "_") + ".png"))
    ok = [r for r in rows if r[1] == "ok"]
    print(f"{len(files)} samples: {len(ok)} compared, {sum(r[1] == 'py-skip' for r in rows)} Python-side skips, "
          f"{sum(r[1] == 'rust-error' for r in rows)} Rust errors, {sum(r[1] == 'size-mismatch' for r in rows)} size mismatches")
    if ok:
        maes = sorted(float(r[2]) for r in ok)
        fr = sorted(float(r[3]) for r in ok)
        print(f"MAE: median {maes[len(maes)//2]:.2f}, p90 {maes[int(len(maes)*0.9)]:.2f}, max {maes[-1]:.2f}")
        print(f"pixels differing >64: median {fr[len(fr)//2]:.2f}%, p90 {fr[int(len(fr)*0.9)]:.2f}%, max {fr[-1]:.2f}%")
        print(f"\nworst {a.worst} by MAE (file, mae, % pixels >64, ink% python, ink% rust):")
        for r in sorted(ok, key=lambda r: -float(r[2]))[:a.worst]:
            print("  ", *r[:1], *r[2:])
    for r in rows:
        if r[1] != "ok":
            print(f"  {r[1]}: {r[0]} {r[2]}")
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["file", "status", "mae_or_note", "pct_gt64", "ink_pct_python", "ink_pct_rust"])
            w.writerows(rows)


if __name__ == "__main__":
    main()
