#!/usr/bin/env python3
"""Rasterize the Night Field SCRIBE mark into the app icon sets.

The icon input is docs/media/night-field/identity/scribe-icon/design.svg from
the Night Field pack at 36bf942. DESIGN-NOTES.txt does not name a separate
crop, hinted small size, or startup-art variant, so every icon is that tile
scaled. Startup screens, the lockup, and the social card are byte copies of
the exported PNGs. Nothing in the mark is redrawn.

Requires rsvg-convert (librsvg) and Pillow:

    python3 app/tools/render_night_field_icons.py

Android adaptive foreground, monochrome (themed) icon, and maskable icons
place the same tile inside the platform safe zone on #19262B, because the
unscaled pen crosses that circle. Square, round, iOS, Windows, and macOS
icons use the full tile. Tauri bundle PNGs are opaque RGBA. iOS PNGs are
opaque RGB with no alpha channel.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ICON_DIR = ROOT / "docs/media/night-field/identity/scribe-icon"
DESIGN = ICON_DIR / "design.svg"
REFERENCE_512 = ICON_DIR / "icon-512.png"
# Size-hinted exports. Tiny icons use these files instead of a downscale.
HINTED = {16: ICON_DIR / "icon-16.png", 24: ICON_DIR / "icon-24.png"}
ICONS = ROOT / "app/src-tauri/icons"
WEB = ROOT / "app/web"
PAGES = ROOT / "web"
TILE = (0x19, 0x26, 0x2B, 255)
TILE_RGB = TILE[:3]
# Pixels this close to the tile are the background, including pen-stroke gaps.
TILE_TOLERANCE = 18
ADAPTIVE_SAFE = 66 / 108  # diameter, in units of the canvas half-width
MASKABLE_SAFE = 0.80
MASTER = 1024
# Media-pack commit whose design.svg, startup PNGs, lockup, and social card
# these outputs are built from. check_night_field_icons.py pins the same hashes.
MASTERS_COMMIT = "613a28e9d8b214a24d3efda7694671be6888eecc"
MASTER_PATHS = [
    "docs/media/night-field/identity/scribe-icon/design.svg",
    "docs/media/night-field/identity/scribe-icon/design-small.svg",
    "docs/media/night-field/identity/scribe-icon/icon-16.png",
    "docs/media/night-field/identity/scribe-icon/icon-24.png",
    "docs/media/night-field/splash/scribe-startup-desktop/scribe-startup-desktop.png",
    "docs/media/night-field/splash/scribe-startup-phone/scribe-startup-phone.png",
    "docs/media/night-field/splash/quill-startup-desktop/quill-startup-desktop.png",
    "docs/media/night-field/splash/quill-startup-phone/quill-startup-phone.png",
    "docs/media/night-field/identity/scribe-quill-lockup/scribe-quill-lockup.png",
    "docs/media/night-field/showcase/scribe-social-wide.png",
]
WRITTEN: list[Path] = []

IOS = [
    ("AppIcon-20x20@1x.png", 20),
    ("AppIcon-20x20@2x.png", 40),
    ("AppIcon-20x20@2x-1.png", 40),
    ("AppIcon-20x20@3x.png", 60),
    ("AppIcon-29x29@1x.png", 29),
    ("AppIcon-29x29@2x.png", 58),
    ("AppIcon-29x29@2x-1.png", 58),
    ("AppIcon-29x29@3x.png", 87),
    ("AppIcon-40x40@1x.png", 40),
    ("AppIcon-40x40@2x.png", 80),
    ("AppIcon-40x40@2x-1.png", 80),
    ("AppIcon-40x40@3x.png", 120),
    ("AppIcon-60x60@2x.png", 120),
    ("AppIcon-60x60@3x.png", 180),
    ("AppIcon-76x76@1x.png", 76),
    ("AppIcon-76x76@2x.png", 152),
    ("AppIcon-83.5x83.5@2x.png", 167),
    ("AppIcon-512@2x.png", 1024),
]

ANDROID = [
    ("mipmap-mdpi", 48, 108),
    ("mipmap-hdpi", 72, 162),
    ("mipmap-xhdpi", 96, 216),
    ("mipmap-xxhdpi", 144, 324),
    ("mipmap-xxxhdpi", 192, 432),
]

# PNG-backed icns types read by macOS 10.7 and later. Tauri also writes the
# older is32/il32 packbits icons; those are omitted here.
ICNS = [
    (b"icp4", 16),
    (b"icp5", 32),
    (b"ic11", 32),
    (b"icp6", 64),
    (b"ic12", 64),
    (b"ic07", 128),
    (b"ic08", 256),
    (b"ic13", 256),
    (b"ic09", 512),
    (b"ic14", 512),
    (b"ic10", 1024),
]


def render_svg(size: int) -> Image.Image:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "icon.png"
        subprocess.run(
            ["rsvg-convert", "-w", str(size), "-h", str(size), str(DESIGN), "-o", str(out)],
            check=True,
        )
        return Image.open(out).convert("RGBA")


def is_tile(pixel) -> bool:
    r, g, b, a = pixel
    return a >= 250 and all(abs(channel - expected) <= TILE_TOLERANCE for channel, expected in zip((r, g, b), TILE_RGB))


def ink_stats(image: Image.Image) -> dict:
    width, height = image.size
    pixels = image.load()
    cx = (width - 1) / 2
    cy = (height - 1) / 2
    count = 0
    radius = 0.0
    outside = {"adaptive": 0, "round": 0, "maskable": 0, "ios_squircle": 0}
    for y in range(height):
        for x in range(width):
            if is_tile(pixels[x, y]):
                continue
            count += 1
            nx = (x - cx) / (width / 2)
            ny = (y - cy) / (height / 2)
            rad = math.hypot(nx, ny)
            radius = max(radius, rad)
            if rad > ADAPTIVE_SAFE:
                outside["adaptive"] += 1
            if rad > 1:
                outside["round"] += 1
            if rad > MASKABLE_SAFE:
                outside["maskable"] += 1
            if abs(nx) ** 5 + abs(ny) ** 5 > 1:
                outside["ios_squircle"] += 1
    return {"pixels": count, "radius_nx": radius, "outside": outside}


def fit_tile(master: Image.Image, size: int, scale: float) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), TILE)
    side = min(size, max(1, int(round(size * scale))))
    resized = master.resize((side, side), Image.Resampling.LANCZOS)
    offset = (size - side) // 2
    canvas.paste(resized, (offset, offset))
    return canvas


def within_safe(master: Image.Image, size: int, safe_nx: float) -> tuple[Image.Image, float]:
    radius = ink_stats(master)["radius_nx"]
    scale = 1.0 if radius <= safe_nx else safe_nx / radius
    image = fit_tile(master, size, scale)
    for _ in range(8):
        actual = ink_stats(image)["radius_nx"]
        if actual <= safe_nx:
            return image, scale
        scale *= safe_nx / actual * 0.995
        image = fit_tile(master, size, scale)
    return image, scale


def hinted_png(size: int) -> bytes | None:
    path = HINTED.get(size)
    if path is not None and path.is_file():
        return path.read_bytes()
    return None


def downscale(master: Image.Image, size: int) -> Image.Image:
    raw = hinted_png(size)
    if raw is not None:
        return Image.open(io.BytesIO(raw)).convert("RGBA")
    if master.size == (size, size):
        return master.copy()
    return master.resize((size, size), Image.Resampling.LANCZOS)


def flatten(image: Image.Image) -> Image.Image:
    base = Image.new("RGB", image.size, TILE_RGB)
    base.paste(image, mask=image.getchannel("A"))
    return base


def circle_mask(image: Image.Image) -> Image.Image:
    width, height = image.size
    out = image.copy()
    pixels = out.load()
    cx = (width - 1) / 2
    cy = (height - 1) / 2
    radius = min(width, height) / 2
    for y in range(height):
        for x in range(width):
            distance = math.hypot(x - cx, y - cy)
            if distance <= radius - 0.6:
                continue
            if distance >= radius + 0.6:
                pixels[x, y] = (0, 0, 0, 0)
                continue
            alpha = int(pixels[x, y][3] * (radius + 0.6 - distance))
            r, g, b, _ = pixels[x, y]
            pixels[x, y] = (r, g, b, max(0, min(255, alpha)))
    return out


def save_png(image: Image.Image, path: Path, opaque: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    target = flatten(image) if opaque else image
    target.save(path, "PNG", optimize=True)


def save_rgba(image: Image.Image, path: Path) -> None:
    """Opaque RGBA. Tauri's context macro rejects PNGs that are not RGBA."""
    path.parent.mkdir(parents=True, exist_ok=True)
    flatten(image).convert("RGBA").save(path, "PNG", optimize=True)


def store_png(image: Image.Image, path: Path, mode: str) -> None:
    """Write a PNG and record it. mode is rgba (opaque), rgb (no alpha), or mask."""
    if mode == "rgba":
        save_rgba(image, path)
    elif mode == "rgb":
        save_png(image, path, opaque=True)
    elif mode == "mask":
        save_png(image, path, opaque=False)
    else:
        raise ValueError(mode)
    WRITTEN.append(path)


def to_monochrome(image: Image.Image) -> Image.Image:
    """White ink on transparency for the Android 13+ themed-icon layer."""
    source = image.convert("RGBA")
    out = Image.new("RGBA", source.size, (0, 0, 0, 0))
    src_px = source.load()
    dst_px = out.load()
    width, height = source.size
    for y in range(height):
        for x in range(width):
            pixel = src_px[x, y]
            if pixel[3] < 16 or is_tile(pixel):
                continue
            dst_px[x, y] = (255, 255, 255, 255)
    return out


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_ico(master: Image.Image, path: Path) -> None:
    # PNG frames inside an ICO. Width byte 0 means 256.
    sizes = [16, 24, 32, 48, 64, 256]
    blobs = []
    for size in sizes:
        hinted = hinted_png(size)
        if hinted is not None:
            blobs.append(hinted)
            continue
        handle, name = tempfile.mkstemp(suffix=".png")
        os.close(handle)
        buffer = Path(name)
        try:
            save_png(downscale(master, size), buffer, opaque=True)
            blobs.append(buffer.read_bytes())
        finally:
            buffer.unlink(missing_ok=True)
    header = struct.pack("<HHH", 0, 1, len(blobs))
    entries = b""
    images = b""
    offset = 6 + 16 * len(blobs)
    for size, blob in zip(sizes, blobs):
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(blob), offset)
        images += blob
        offset += len(blob)
    path.write_bytes(header + entries + images)
    WRITTEN.append(path)


def write_icns(master: Image.Image, path: Path) -> None:
    chunks = []
    for ostype, size in ICNS:
        hinted = hinted_png(size)
        if hinted is not None:
            data = hinted
        else:
            handle, name = tempfile.mkstemp(suffix=".png")
            os.close(handle)
            buffer = Path(name)
            try:
                save_png(downscale(master, size), buffer, opaque=True)
                data = buffer.read_bytes()
            finally:
                buffer.unlink(missing_ok=True)
        chunks.append(ostype + struct.pack(">I", 8 + len(data)) + data)
    body = b"".join(chunks)
    path.write_bytes(b"icns" + struct.pack(">I", 8 + len(body)) + body)
    WRITTEN.append(path)


def write_android_xml() -> None:
    values = ICONS / "android/values"
    values.mkdir(parents=True, exist_ok=True)
    (values / "ic_launcher_background.xml").write_text(
        """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="ic_launcher_background">#19262B</color>
</resources>
""",
        encoding="utf-8",
    )
    adaptive = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background"/>
    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>
    <monochrome android:drawable="@mipmap/ic_launcher_monochrome"/>
</adaptive-icon>
"""
    folder = ICONS / "android/mipmap-anydpi-v26"
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("ic_launcher.xml", "ic_launcher_round.xml"):
        path = folder / name
        path.write_text(adaptive, encoding="utf-8")
        WRITTEN.append(path)
    background = values / "ic_launcher_background.xml"
    WRITTEN.append(background)


def reference_delta(master: Image.Image) -> dict | None:
    if not REFERENCE_512.exists():
        return None
    reference = Image.open(REFERENCE_512).convert("RGBA")
    sample = downscale(master, 512)
    if reference.size != sample.size:
        return {"size": list(reference.size), "sample": list(sample.size)}
    left, right = sample.load(), reference.load()
    total = 0
    over_40 = 0
    worst = 0
    width, height = sample.size
    for y in range(height):
        for x in range(width):
            delta = max(abs(left[x, y][channel] - right[x, y][channel]) for channel in range(3))
            total += delta
            worst = max(worst, delta)
            if delta > 40:
                over_40 += 1
    return {
        "mean_channel": round(total / (width * height), 4),
        "pixels_over_40": over_40,
        "worst_channel": worst,
    }


def copy_startup() -> None:
    pairs = [
        ("scribe-startup-desktop", "scribe-startup-desktop.png"),
        ("scribe-startup-phone", "scribe-startup-phone.png"),
        ("quill-startup-desktop", "quill-startup-desktop.png"),
        ("quill-startup-phone", "quill-startup-phone.png"),
    ]
    for folder, name in pairs:
        source = ROOT / "docs/media/night-field/splash" / folder / name
        for dest_root in (WEB, PAGES):
            dest = dest_root / "startup" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
            WRITTEN.append(dest)


def copy_pages_art() -> None:
    """Byte-copy the revised lockup and social card onto the Pages site."""
    pairs = [
        (ROOT / "docs/media/night-field/identity/scribe-quill-lockup/scribe-quill-lockup.png", PAGES / "media/scribe-quill-lockup.png"),
        (ROOT / "docs/media/night-field/showcase/scribe-social-wide.png", PAGES / "media/scribe-social-wide.png"),
    ]
    for source, dest in pairs:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        WRITTEN.append(dest)


def save_previews(master: Image.Image, foreground: Image.Image, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    square = flatten(downscale(master, 512))
    square.save(dest / "scribe-square.png")
    circle_mask(downscale(master, 512)).save(dest / "scribe-round.png")
    safe = flatten(foreground.resize((512, 512), Image.Resampling.LANCZOS))
    safe.save(dest / "scribe-adaptive-foreground.png")

    def masked(image: Image.Image, name: str, radius_nx: float) -> None:
        canvas = image.convert("RGBA")
        overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        pixels = overlay.load()
        width, height = canvas.size
        cx = (width - 1) / 2
        cy = (height - 1) / 2
        limit = radius_nx * width / 2
        for y in range(height):
            for x in range(width):
                if math.hypot(x - cx, y - cy) > limit:
                    pixels[x, y] = (0, 0, 0, 170)
        composed = Image.alpha_composite(canvas, overlay)
        flatten(composed).save(dest / name)

    masked(downscale(master, 512).convert("RGBA"), "scribe-adaptive-mask-full-bleed.png", ADAPTIVE_SAFE)
    masked(safe.convert("RGBA"), "scribe-adaptive-mask-safe.png", ADAPTIVE_SAFE)
    # iOS-style superellipse preview of the opaque tile.
    squircle = square.convert("RGBA")
    pixels = squircle.load()
    width, height = squircle.size
    cx = (width - 1) / 2
    cy = (height - 1) / 2
    for y in range(height):
        for x in range(width):
            nx = (x - cx) / (width / 2)
            ny = (y - cy) / (height / 2)
            if abs(nx) ** 5 + abs(ny) ** 5 > 1:
                pixels[x, y] = (0, 0, 0, 0)
    squircle.save(dest / "scribe-ios-squircle.png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previews", type=Path, help="Also write crop contact images to this directory")
    args = parser.parse_args()
    if not DESIGN.is_file():
        raise SystemExit(f"Missing design source: {DESIGN}")
    if shutil.which("rsvg-convert") is None:
        raise SystemExit("rsvg-convert is required (install librsvg2-bin).")

    master = render_svg(MASTER)
    stats = ink_stats(master)
    adaptive_scale = 1.0 if stats["radius_nx"] <= ADAPTIVE_SAFE else ADAPTIVE_SAFE / stats["radius_nx"]
    maskable_scale = 1.0 if stats["radius_nx"] <= MASKABLE_SAFE else MASKABLE_SAFE / stats["radius_nx"]
    # Prove the inset still clears the circle after resampling to the smallest foreground.
    foreground_108, adaptive_scale = within_safe(master, 108, ADAPTIVE_SAFE)
    maskable_192, maskable_scale = within_safe(master, 192, MASKABLE_SAFE)
    if ink_stats(foreground_108)["outside"]["adaptive"] or ink_stats(maskable_192)["outside"]["maskable"]:
        raise SystemExit("Safe-zone inset still clips the mark. The design was not altered.")

    desktop = {
        "32x32.png": 32,
        "64x64.png": 64,
        "128x128.png": 128,
        "128x128@2x.png": 256,
        "256x256.png": 256,
        "icon.png": 512,
        "Square30x30Logo.png": 30,
        "Square44x44Logo.png": 44,
        "Square71x71Logo.png": 71,
        "Square89x89Logo.png": 89,
        "Square107x107Logo.png": 107,
        "Square142x142Logo.png": 142,
        "Square150x150Logo.png": 150,
        "Square284x284Logo.png": 284,
        "Square310x310Logo.png": 310,
        "StoreLogo.png": 50,
    }
    for name, size in desktop.items():
        store_png(downscale(master, size), ICONS / name, "rgba")
    write_ico(master, ICONS / "icon.ico")
    write_icns(master, ICONS / "icon.icns")

    ios_dir = ICONS / "ios"
    for name, size in IOS:
        store_png(downscale(master, size), ios_dir / name, "rgb")

    for folder, launcher, foreground_size in ANDROID:
        base = ICONS / "android" / folder
        store_png(downscale(master, launcher), base / "ic_launcher.png", "rgb")
        store_png(circle_mask(downscale(master, launcher)), base / "ic_launcher_round.png", "mask")
        framed, _ = within_safe(master, foreground_size, ADAPTIVE_SAFE)
        store_png(framed, base / "ic_launcher_foreground.png", "rgb")
        store_png(to_monochrome(framed), base / "ic_launcher_monochrome.png", "mask")
    write_android_xml()

    for dest in (WEB / "icon.svg", PAGES / "icon.svg"):
        shutil.copyfile(DESIGN, dest)
        WRITTEN.append(dest)
    for root in (WEB, PAGES):
        icons = root / "icons"
        store_png(downscale(master, 192), icons / "icon-192.png", "rgb")
        store_png(downscale(master, 512), icons / "icon-512.png", "rgb")
        framed, _ = within_safe(master, 192, MASKABLE_SAFE)
        store_png(framed, icons / "icon-maskable-192.png", "rgb")
        framed, _ = within_safe(master, 512, MASKABLE_SAFE)
        store_png(framed, icons / "icon-maskable-512.png", "rgb")
        store_png(downscale(master, 180), root / "apple-touch-icon.png", "rgb")
        write_ico(master, root / "favicon.ico")
    copy_startup()
    copy_pages_art()

    masters = {rel: file_sha256(ROOT / rel) for rel in MASTER_PATHS}
    outputs = {path.relative_to(ROOT).as_posix(): file_sha256(path) for path in WRITTEN}
    report = {
        "source": str(DESIGN.relative_to(ROOT)),
        "masters_commit": MASTERS_COMMIT,
        "masters": masters,
        "outputs": outputs,
        "renderer": "rsvg-convert",
        "tile": "#19262B",
        "master_px": MASTER,
        "ink_pixels": stats["pixels"],
        "ink_radius_nx": round(stats["radius_nx"], 4),
        "full_bleed_ink_outside": stats["outside"],
        "adaptive_safe_diameter": "66/108",
        "adaptive_foreground_scale": round(adaptive_scale, 4),
        "maskable_safe_diameter": "80%",
        "maskable_scale": round(maskable_scale, 4),
        "reference_png_delta": reference_delta(master),
        "notes": [
            "16 and 24 px frames are the hinted icon-16.png and icon-24.png exports, not a downscale.",
            "Square, Windows, and macOS icons are otherwise the full design.svg tile.",
            "Tauri bundle PNGs are opaque RGBA (color type 6, alpha 255). iOS PNGs are opaque RGB with no alpha.",
            "The round launcher is that tile inside an inscribed circle. Ink outside that circle is counted above.",
            "Adaptive foreground, monochrome themed icon, and maskable icons scale the same tile onto #19262B until the ink fits the safe circle.",
            "The monochrome layer is white ink on transparency, from that same inset.",
            "Startup PNGs, the lockup, and the social card are byte copies of the exported masters.",
            "iOS squircle count uses a superellipse of order 5.",
        ],
    }
    (ICONS / "crop-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if args.previews:
        preview_foreground, _ = within_safe(master, 512, ADAPTIVE_SAFE)
        save_previews(master, preview_foreground, args.previews)


if __name__ == "__main__":
    main()
