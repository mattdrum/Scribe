"""P3-RASTER-BASELINE and reference-host P3-BOUNDS screen. Fictional inputs only."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import platform
import statistics
import sys
import time
import tracemalloc

import numpy as np
from PIL import Image, ImageOps, __version__ as pillow_version
from scribe import format as F
from scribe.builder import Builder


CODECS = {"png": "PNG", "jpeg": "JPEG", "webp": "WEBP", "avif": "AVIF"}
LIMITS = {"desktop": (2048, 2_000_000), "eink": (2048, 1_000_000)}
CODEC_BY_ID = dict(enumerate(CODECS.values(), 1))


def cairo_setup():
    try:
        import cairo
    except ImportError:
        import cairocffi as cairo
        sys.modules["cairo"] = cairo
    return cairo.cairo_version_string()


def images():
    y, x = np.indices((144, 192))
    cloud = np.random.default_rng(20251204).normal(0, 5, x.shape)
    flat = Image.fromarray(np.stack(((x // 32) * 42, (y // 24) * 42, (x < 96) * 220,
                                      np.where(y < 35, 0, np.where(y < 70, 105, 255))), axis=-1)
                           .astype("uint8"))
    texture = Image.fromarray(np.stack((x + cloud, y + 40 + cloud, (x + y) / 2 + cloud), axis=-1)
                              .clip(0, 255).astype("uint8"))
    gray = Image.fromarray(((x * 255) // 191).astype("uint8"))
    return {"flat_rgba": (flat, 1), "synthetic_photo_exif6": (texture, 6),
            "gray_ramp": (gray, 1)}


def encode_image(image, codec, orientation):
    buf = BytesIO()
    # These are declared test settings, not pinned SCRIBE encoders or a perceptual match.
    kwargs = {"png": {"compress_level": 9}, "jpeg": {"quality": 85, "subsampling": 0},
              "webp": {"quality": 85, "method": 4}, "avif": {"quality": 85}}
    args = kwargs[codec].copy()
    if orientation != 1:
        exif = image.getexif()
        exif[274] = orientation
        args["exif"] = exif.tobytes()
    if codec == "jpeg":
        if image.mode == "RGBA":
            raise ValueError("JPEG cannot represent the required alpha")
        image = image.convert("RGB")
    if codec == "avif":
        image = image.convert("RGBA" if image.mode == "RGBA" else "RGB")
    image.save(buf, CODECS[codec], **args)
    return buf.getvalue()


def candidate_image(payload, codec_id, policy):
    """Research oracle only; safe admission before pixel decode and surface allocation."""
    if codec_id not in CODEC_BY_ID:
        return "unsupported", None
    try:
        with Image.open(BytesIO(payload)) as im:
            if im.format != CODEC_BY_ID[codec_id]:
                return "codec-mismatch", None
            sides, pixels = LIMITS[policy]
            w, h = im.size
            if not (0 < w <= sides and 0 < h <= sides and w*h <= pixels):
                return "over-image-limit", None
            rgba = ImageOps.exif_transpose(im).convert("RGBA")
        return "ready", rgba
    except (OSError, ValueError):
        return "invalid", None


def mk_draw(payload, codec):
    b = Builder(240, 160)
    b.image(0, 0, 192, 144, payload, codec)
    with b.layer(1):
        b.rect(209, 149, 12, 6, fill="#21EF25", stroke=None)
    return b.build()


def one_stock(wire, expected_payload):
    doc = F.decode(wire)
    ops = [c.ops for c in doc if c.type == "D"]
    assert len(ops) == 2 and any(o[0] == "RECT" for o in ops[1])
    assert next(o for o in ops[0] if o[0] == "IMAGE")[-1] == expected_payload
    return doc


def verify_stock_caps(wire):
    present = F.set_caps(wire, remove=0, add=128)
    absent = F.set_caps(wire, remove=128)
    outcomes = {}
    for name, data in [("cap_present", present), ("cap_absent", absent)]:
        for mode in ("reject", "best-effort"):
            try:
                doc = F.decode(data, policy=mode, supported=F.ALL_CAPS & ~128)
                outcomes[name + "_" + mode] = {
                    "accepted": True, "draw_chunks": sum(c.type == "D" for c in doc),
                    "notes": list(doc.warnings)}
            except F.ScribeReject:
                outcomes[name + "_" + mode] = {"accepted": False}
    assert not outcomes["cap_present_reject"]["accepted"]
    assert outcomes["cap_present_best-effort"]["draw_chunks"] == 2
    assert outcomes["cap_absent_reject"]["draw_chunks"] == 2
    return outcomes


def ns_summary(samples):
    return {"p50_ms": round(statistics.median(samples) / 1e6, 4),
            "p95_ms": round(sorted(samples)[(len(samples)*95 + 99)//100-1] / 1e6, 4),
            "max_ms": round(max(samples) / 1e6, 4)}


def timing(wire, trials):
    from scribe.render import render_png, surface_to_pil
    # Times are steady-state for this process; tracemalloc does not include native surfaces.
    times = [[], []]
    for iteration in range(trials + 1):
        a = time.perf_counter_ns()
        doc = F.decode(wire)
        b = time.perf_counter_ns()
        surface = render_png(doc)
        c = time.perf_counter_ns()
        if iteration:
            times[0].append(b-a)
            times[1].append(c-b)
    assert surface_to_pil(surface).getpixel((213, 151)) == (33, 239, 37)
    tracemalloc.start()
    rendered = render_png(F.decode(wire))
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return {"stock_decode": ns_summary(times[0]), "stock_render": ns_summary(times[1]),
            "python_alloc_peak_B": peak, "surface_lower_bound_B": rendered.get_stride()*rendered.get_height()}


def boundary_vectors():
    definitions = [
        ("desktop_exact_pixels", (2000,1000), "desktop", "ready"),
        ("desktop_one_past_pixels_safe_rectangle", (2001,1000), "desktop", "over-image-limit"),
        ("desktop_exact_side", (2048, 1), "desktop", "ready"),
        ("desktop_one_past_side", (2049, 1), "desktop", "over-image-limit"),
        ("eink_exact_pixels", (1000,1000), "eink", "ready"),
        ("eink_one_past_pixels_safe_rectangle", (1001,1000), "eink", "over-image-limit"),
    ]
    report = []
    for label, size, profile, expected in definitions:
        data = encode_image(Image.new("L", size, 90), "png", 1)
        wire = F.encode(mk_draw(data, "png"), file=True)
        actual, _ = candidate_image(data, 1, profile)
        assert actual == expected, (label, actual)
        one_stock(wire, data)
        report.append({"id": label, "size": size, "profile": profile, "expected": expected,
                       "stock_wire_bytes": len(wire), "wire_sha256": sha256(wire).hexdigest()})
    for label, data, codec_id, expected in [
        ("unknown_selector", b"", 250, "unsupported"),
        ("empty_payload", b"", 1, "invalid"),
        ("png_tag_with_jpeg_bytes", encode_image(Image.new("RGB", (10, 10)), "jpeg", 1), 1, "codec-mismatch"),
    ]:
        actual, _ = candidate_image(data, codec_id, "desktop")
        assert actual == expected
        report.append({"id": label, "expected": expected, "oracle_only": True})
    return report


def measure(trials):
    cairo = cairo_setup()
    rows = []
    caps = None
    for name, (im, orientation) in images().items():
        expected = im.transpose(Image.Transpose.ROTATE_270) if orientation == 6 else im
        for index, codec in enumerate(CODECS, 1):
            if codec == "jpeg" and im.mode == "RGBA":
                rows.append({"scene": name, "codec": codec, "incomparable": "required alpha"})
                continue
            try:
                payload = encode_image(im, codec, orientation)
            except (KeyError, OSError) as e:
                rows.append({"scene": name, "codec": codec, "unavailable": type(e).__name__})
                continue
            wire = F.encode(mk_draw(payload, codec), file=True)
            one_stock(wire, payload)
            outcome, observed = candidate_image(payload, index, "desktop")
            assert outcome == "ready"
            a = np.asarray(expected.convert("RGBA"), dtype=float)
            b = np.asarray(observed, dtype=float)
            same_dims = a.shape == b.shape
            rmse = round(float(np.sqrt(np.mean((a-b)**2))), 4) if same_dims else None
            if codec == "png":
                assert same_dims and rmse == 0
            if im.mode == "RGBA":
                assert np.array_equal(a[:,:,3], b[:,:,3])
            rows.append({"scene": name, "codec": codec, "payload_bytes": len(payload), "stock_file_bytes": len(wire),
                         "wire_sha256": sha256(wire).hexdigest(), "candidate_orientation_match": same_dims,
                         "candidate_pixel_rmse": rmse, **timing(wire, trials)})
            if caps is None:
                caps = verify_stock_caps(wire)
    return {"python": platform.python_version(), "machine": platform.machine(), "pillow": pillow_version,
            "numpy": np.__version__, "cairo": cairo, "trials": trials,
            "cases": rows, "stock_cap_vectors": caps, "candidate_limits": LIMITS,
            "candidate_boundary_vectors": boundary_vectors()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=100)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(measure(args.trials), indent=2) + "\n"
    if args.output:
        args.output.write_text(result)
    else:
        print(result, end="")
