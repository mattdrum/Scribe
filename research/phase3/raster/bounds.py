"""Host-only resource measurements and safe supervisor fault simulation."""
import argparse
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

from PIL import Image

import measure as m
from scribe import format as F
from scribe.builder import Builder

RAW_CANDIDATE = 256 * 1024


def fixture(kind):
    if kind == "normal":
        b = Builder(800, 480)
        for y in range(16, 200, 15):
            for x in range(12, 224, 19):
                b.rect(x, y, 12, 7, fill="#4A7599", stroke=None)
        return F.encode(b.build(), file=True)
    if kind == "near_raw":
        # Use an ordinary uncompressed grayscale PNG, choosing a row count that
        # approaches the candidate input ceiling without adding dummy padding.
        from io import BytesIO
        picture = Image.linear_gradient("L").resize((512, 510))
        image = BytesIO()
        picture.save(image, "PNG", compress_level=0)
        wire = F.encode(m.mk_draw(image.getvalue(), "png"), file=True)
        assert RAW_CANDIDATE - 4096 <= len(wire) <= RAW_CANDIDATE
        return wire
    if kind == "near_pixel":
        cols, rows = 2000, 1000
        data = m.encode_image(Image.linear_gradient("L").resize((cols, rows)), "png", 1)
        return F.encode(m.mk_draw(data, "png"), file=True)
    raise ValueError(kind)


def child(kind, trials):
    from scribe.render import render_png
    cairo = m.cairo_setup()
    wire = fixture(kind)
    previous = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    decode_ns, render_ns = [], []
    for idx in range(trials + 1):
        t0 = time.perf_counter_ns()
        doc = F.decode(wire)
        t1 = time.perf_counter_ns()
        s = render_png(doc, size=(800, 480))
        t2 = time.perf_counter_ns()
        assert s.get_width() == 800 and s.get_height() == 480
        if idx:
            decode_ns.append(t1-t0)
            render_ns.append(t2-t1)
        del s
    after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {"file_bytes": len(wire), "decode": m.ns_summary(decode_ns),
            "render_800x480": m.ns_summary(render_ns), "warm_trials": trials,
            "peak_rss_KiB": after, "peak_increment_over_predecode_KiB": max(0, after - previous),
            "raw_ceiling_candidate_B": RAW_CANDIDATE, "cairo": cairo}


def checks(trials):
    results = {}
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    for kind in ("normal", "near_raw", "near_pixel"):
        invocation = [sys.executable, __file__, "--child", kind, "--trials", str(trials)]
        proc = subprocess.run(invocation, capture_output=True, text=True, timeout=120, check=True, env=env)
        results[kind] = json.loads(proc.stdout)
    # Explicit safe test doubles, not decoder hazards or browser qualification:
    try:
        subprocess.run([sys.executable, "-c", "import time; time.sleep(2)"], timeout=.25, check=True)
        raise AssertionError("external deadline did not stop the test child")
    except subprocess.TimeoutExpired:
        pass
    script = """
import resource, sys
limit = 64 * 1024 * 1024
resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
try: x = bytearray(96 * 1024 * 1024)
except MemoryError: sys.exit(0)
sys.exit(1)
"""
    subprocess.run([sys.executable, "-c", script], timeout=3, check=True)
    return {"workloads": results, "supervisor_test_double": {"250ms_deadline_killed_deliberately_idle_child": True,
            "Linux_64MiB_AS_limit_refused_96MiB_test_allocation": True},
            "not_measured": ["device cold measurements", "WASM linear/host memory", "production worker limits",
                             "unified deterministic work or amplification counters"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--child", choices=["normal", "near_raw", "near_pixel"])
    p.add_argument("--trials", default=100, type=int)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    result = child(args.child, args.trials) if args.child else checks(args.trials)
    output = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(output)
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
