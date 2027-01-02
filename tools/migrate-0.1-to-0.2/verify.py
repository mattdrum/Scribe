# One-time, archived, unsupported SCRIBE 0.1 to 0.2 converter.
"""Independent decoded-document, render, field and audio comparisons."""
from collections import Counter
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image
from scribe import audio, format as F, records
from scribe.render import render_png

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "app/tools"))
from export_assets import canon, chunk_json  # Shared Python -> Rust golden JSON representation.


def checker():
    core = ROOT / "app/core"
    default = Path("/tmp") / f"scribe-migrate-{os.getuid()}"
    cache = Path(os.environ.get("CARGO_TARGET_DIR", default)).resolve()
    if cache.is_relative_to(ROOT):
        cache = default
    build = subprocess.run(["cargo", "build", "--offline", "--locked", "--example", "migrate_check",
                            "--target-dir", cache], cwd=core, capture_output=True, text=True)
    if build.returncode and "no matching package" in build.stderr:
        # CI runs pytest before any cargo build, so the locked crates may not be cached yet.
        build = subprocess.run(["cargo", "build", "--locked", "--example", "migrate_check",
                                "--target-dir", cache], cwd=core, capture_output=True, text=True)
    if build.returncode:
        raise ValueError(f"Rust verifier build failed: {build.stderr[-1500:]}")
    return cache / "debug/examples/migrate_check"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def structure(doc):
    canvas = getattr(doc, "canvas", None)
    return dict(grammar=doc.grammar, form=doc.form, caps=doc.caps, libset=doc.libset,
                libs=canon(doc.libs), msg=getattr(doc, "msg", None), nocrc=doc.nocrc,
                canvas=canvas and {k: canon(canvas[k]) for k in ("w", "h", "bg", "ops")},
                chunks=[chunk_json(c) for c in doc])


def compare(expected, got, decoder):
    for name in expected.keys() - {"chunks"}:
        field = got.get(name)
        if name == "canvas" and field:
            field = {k: v for k, v in field.items() if k != "npal"}
        require(field == expected[name], f"{decoder}: {name} differs")
    require(len(got["chunks"]) == len(expected["chunks"]), f"{decoder}: chunk count differs")
    for i, (a, b) in enumerate(zip(expected["chunks"], got["chunks"])):
        require(b["cmode"] in (0, 1), f"{decoder}: non-robust compression")
        for name in a.keys() - {"cmode", "dict_version"}:
            require(a[name] == b.get(name), f"{decoder}: chunk {i} {a['type']} {name} differs")


def meta_fields(doc):
    return Counter((k, v) for c in doc if c.type == "r" for op in c.ops if op[0] == "META"
                   for k, v in op[1])


def pixels(doc, templates, time, page):
    surface = render_png(doc, templates=templates.copy(), t=time, page=page)
    if surface is None:  # A template resource alone has no visible page.
        return None
    return surface.get_width(), surface.get_height(), bytes(surface.get_data())


def svg_pixels(path):
    import cairosvg
    with Image.open(io.BytesIO(cairosvg.svg2png(bytestring=path.read_bytes()))) as image:
        return image.size, image.convert("RGBA").tobytes()


def verify(binary, alpha, raw, expected, got, wire, templates, full_signatures, owner_unsigned):
    target = structure(expected)
    compare(target, structure(got), "Python")
    fields = meta_fields(got)
    for role, name in (("from", "AUTHOR"), ("subject", "TITLE"), ("time", "CREATED")):
        if role in getattr(got, "msg", {}):
            fields[records.META[0][name], got.msg[role]] += 1
    require(fields == meta_fields(alpha), "META fields differ across the header move")
    frames = sorted({(t, page) for page in {0, *(c.page for c in alpha if c.type == "G")}
                     for t in times(alpha)})
    caches = [{}, {}]
    extras = [bytearray(), bytearray()]
    # Independently bind each fill by its receipt, including caches containing
    # several revisions of the same tid. A missing template is recorded by the caller.
    old_fields = [c for c in alpha if c.type == "F"]
    new_fields = [c for c in got if c.type == "F"]
    for a, b in zip(old_fields, new_fields, strict=True):
        require(a.values == b.values and a.tid == b.tid, "field values differ")
        pair = templates.get((a.tid, a.tcrc))
        if pair is not None:
            old, new, _, _ = pair
            require(b.tcrc == new.received_tcrc, "field receipt does not match converted template")
            require(pixels(F.Doc([a]), {a.tid: old}, 0, 0) ==
                    pixels(F.Doc([b]), {b.tid: new}, 0, 0), "filled template pixels differ")
        else:
            require(a.tcrc == b.tcrc, "unresolved field receipt changed")
    for old, new, old_frame, new_frame in templates.values():
        for i, (chunk, frame) in enumerate(((old, old_frame), (new, new_frame))):
            caches[i][chunk.tid] = chunk
            extras[i].extend(frame)
    badge_diff = False
    with tempfile.TemporaryDirectory(prefix="scribe-verify-", dir="/tmp") as tmp:
        work = Path(tmp)
        for name, data in (("alpha", raw), ("converted", wire),
                           ("old_templates", b"\x01\x00\x01" + extras[0] if extras[0] else b""),
                           ("new_templates", b"\x02\x00" + extras[1] if extras[1] else b"")):
            (work / name).write_bytes(data)
        (work / "frames").write_text(json.dumps(frames))
        args = [binary, work] + (["--owner-unsigned"] if owner_unsigned else [])
        run = subprocess.run(args, capture_output=True)
        require(run.returncode == 0, "Rust verifier failed: " + run.stderr.decode(errors="replace")[:250])
        result = json.loads(run.stdout)
        require(not result["doc"]["undecodable"], "Rust: undecodable chunks")
        compare(target, result["doc"], "Rust")
        if full_signatures:
            require(result["signed_prefixes_intact"] is True, "Rust: signature verification failed")
        for i in result["changed"]:
            after = svg_pixels(work / f"new-{i}.svg")
            if svg_pixels(work / f"old-{i}.svg") != after:
                require(owner_unsigned and svg_pixels(work / f"without-badge-{i}.svg") == after,
                        f"Rust: pixels differ at time/page {frames[i]}")
                badge_diff = True
    for t, page in frames:
        require(pixels(alpha, caches[0], t, page) == pixels(got, caches[1], t, page),
                f"Python: pixels differ at time {t}, page {page}")
    require(np.array_equal(audio.render_audio(alpha), audio.render_audio(got)), "audio samples differ")
    return len(frames), badge_diff


def times(doc):
    ops = [op for c in doc if c.type == "A" for op in c.ops]
    # The receiver uses the last TIMELINE. A track alone still animates.
    track_end = max((op[4][-1][0] for op in ops if op[0] == "TRACK" and op[4]), default=0)
    ticks = next((op[1] for op in reversed(ops) if op[0] == "TIMELINE"), track_end)
    return {0, ticks / 200, ticks / 100}
