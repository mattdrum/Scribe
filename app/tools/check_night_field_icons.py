#!/usr/bin/env python3
"""Confirm Night Field icon files match the 36bf942 masters.

Stdlib only. Checks sizes, color type, the adaptive safe zone, and that every
output hash in crop-report.json still matches the file on disk. Master hashes
are pinned to that media-pack commit, so a stale render or a swapped source
fails. Run from anywhere:

    python3 app/tools/check_night_field_icons.py
"""

from __future__ import annotations

import hashlib
import json
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ICONS = ROOT / "app/src-tauri/icons"

IOS = {
    "AppIcon-20x20@1x.png": 20,
    "AppIcon-20x20@2x.png": 40,
    "AppIcon-20x20@2x-1.png": 40,
    "AppIcon-20x20@3x.png": 60,
    "AppIcon-29x29@1x.png": 29,
    "AppIcon-29x29@2x.png": 58,
    "AppIcon-29x29@2x-1.png": 58,
    "AppIcon-29x29@3x.png": 87,
    "AppIcon-40x40@1x.png": 40,
    "AppIcon-40x40@2x.png": 80,
    "AppIcon-40x40@2x-1.png": 80,
    "AppIcon-40x40@3x.png": 120,
    "AppIcon-60x60@2x.png": 120,
    "AppIcon-60x60@3x.png": 180,
    "AppIcon-76x76@1x.png": 76,
    "AppIcon-76x76@2x.png": 152,
    "AppIcon-83.5x83.5@2x.png": 167,
    "AppIcon-512@2x.png": 1024,
}

ANDROID = {
    "mipmap-mdpi": (48, 108),
    "mipmap-hdpi": (72, 162),
    "mipmap-xhdpi": (96, 216),
    "mipmap-xxhdpi": (144, 324),
    "mipmap-xxxhdpi": (192, 432),
}

# SHA-256 of the artwork files at 36bf942ecf377ff64f1ac9b9f1b8ad861fbeefcc.
MASTERS_COMMIT = "36bf942ecf377ff64f1ac9b9f1b8ad861fbeefcc"
MASTERS = {
    "docs/media/night-field/identity/scribe-icon/design.svg": "b6485079bffe7b8b07228178dbd641ebeb19189b7e6a6d22aad56bae312a96e9",
    "docs/media/night-field/splash/scribe-startup-desktop/scribe-startup-desktop.png": "8bebfbcb83b175813d451365e96f330d6d760de30328a925e042774f6c37f043",
    "docs/media/night-field/splash/scribe-startup-phone/scribe-startup-phone.png": "29a29645da6aaea4caded6e755dbb4bec9355638d78045a35a3e219eaa99a8be",
    "docs/media/night-field/identity/scribe-quill-lockup/scribe-quill-lockup.png": "7caee6f9a0b1216bffecde0833847349013986e3244a819ceaa41f12c19a5ead",
    "docs/media/night-field/showcase/scribe-social-wide.png": "b073d12e56725ff766a8864fddddf27e0bfc7654ef2c252f420ec738e8f3e842",
}
COPIES = {
    "app/web/icon.svg": "docs/media/night-field/identity/scribe-icon/design.svg",
    "web/icon.svg": "docs/media/night-field/identity/scribe-icon/design.svg",
    "app/web/startup/scribe-startup-desktop.png": "docs/media/night-field/splash/scribe-startup-desktop/scribe-startup-desktop.png",
    "web/startup/scribe-startup-desktop.png": "docs/media/night-field/splash/scribe-startup-desktop/scribe-startup-desktop.png",
    "app/web/startup/scribe-startup-phone.png": "docs/media/night-field/splash/scribe-startup-phone/scribe-startup-phone.png",
    "web/startup/scribe-startup-phone.png": "docs/media/night-field/splash/scribe-startup-phone/scribe-startup-phone.png",
    "web/media/scribe-quill-lockup.png": "docs/media/night-field/identity/scribe-quill-lockup/scribe-quill-lockup.png",
    "web/media/scribe-social-wide.png": "docs/media/night-field/showcase/scribe-social-wide.png",
}

DESKTOP = {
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


def png_header(path: Path) -> tuple[int, int, int]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit(f"{path} is not a PNG")
    length, kind = struct.unpack(">I4s", data[8:16])
    if kind != b"IHDR" or length < 13:
        raise SystemExit(f"{path} has no IHDR")
    width, height, depth, color = struct.unpack(">IIBB", data[16:26])
    return width, height, color


def expect_png(path: Path, size: int, color_type: int) -> None:
    if not path.is_file():
        raise SystemExit(f"missing {path.relative_to(ROOT)}")
    width, height, color = png_header(path)
    if (width, height) != (size, size):
        raise SystemExit(f"{path.relative_to(ROOT)} is {width}x{height}, expected {size}x{size}")
    if color != color_type:
        raise SystemExit(f"{path.relative_to(ROOT)} has color type {color}, expected {color_type}")


def expect_opaque_rgba(path: Path, size: int) -> None:
    expect_png(path, size, 6)
    width, height, rgba = decode_rgba(path)
    if (width, height) != (size, size):
        raise SystemExit(f"{path.relative_to(ROOT)} decoded as {width}x{height}")
    for index in range(3, len(rgba), 4):
        if rgba[index] != 255:
            raise SystemExit(f"{path.relative_to(ROOT)} has a transparent pixel")


def paeth(a: int, b: int, c: int) -> int:
    estimate = a + b - c
    da, db, dc = abs(estimate - a), abs(estimate - b), abs(estimate - c)
    if da <= db and da <= dc:
        return a
    return b if db <= dc else c


def decode_rgba(path: Path) -> tuple[int, int, bytes]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit(f"{path} is not a PNG")
    pos = 8
    width = height = color = 0
    compressed = b""
    while pos + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos : pos + 8])
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height = struct.unpack(">II", chunk[:8])
            depth, color, interlace = chunk[8], chunk[9], chunk[12]
            if depth != 8 or color not in (2, 6) or interlace != 0:
                raise SystemExit(f"{path} is not an 8-bit non-interlaced RGB PNG")
        elif kind == b"IDAT":
            compressed += chunk
        elif kind == b"IEND":
            break
    channels = 4 if color == 6 else 3
    raw = zlib.decompress(compressed)
    stride = width * channels
    rows = []
    index = 0
    previous = bytearray(stride)
    for _ in range(height):
        filt = raw[index]
        index += 1
        row = bytearray(raw[index : index + stride])
        index += stride
        for i, value in enumerate(row):
            left = row[i - channels] if i >= channels else 0
            up = previous[i]
            ul = previous[i - channels] if i >= channels else 0
            if filt == 1:
                value = (value + left) & 255
            elif filt == 2:
                value = (value + up) & 255
            elif filt == 3:
                value = (value + ((left + up) // 2)) & 255
            elif filt == 4:
                value = (value + paeth(left, up, ul)) & 255
            elif filt != 0:
                raise SystemExit(f"{path} uses PNG filter {filt}")
            row[i] = value
        previous = row
        if channels == 3:
            expanded = bytearray()
            for i in range(0, stride, 3):
                expanded.extend(row[i : i + 3])
                expanded.append(255)
            row = expanded
        rows.append(row)
    return width, height, b"".join(rows)


def ink_outside_safe_circle(path: Path) -> int:
    width, height, rgba = decode_rgba(path)
    if width != height:
        raise SystemExit(f"{path} is not square")
    outside = 0
    cx = (width - 1) / 2
    cy = (height - 1) / 2
    limit = (66 / 108) * width / 2
    for y in range(height):
        for x in range(width):
            i = (y * width + x) * 4
            r, g, b, a = rgba[i : i + 4]
            if a >= 250 and abs(r - 0x19) <= 18 and abs(g - 0x26) <= 18 and abs(b - 0x2B) <= 18:
                continue
            if math_hypot(x - cx, y - cy) > limit + 0.5:
                outside += 1
    return outside


def math_hypot(dx: float, dy: float) -> float:
    return (dx * dx + dy * dy) ** 0.5


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def required_outputs() -> list[str]:
    paths = [f"app/src-tauri/icons/{name}" for name in DESKTOP]
    paths += ["app/src-tauri/icons/icon.ico", "app/src-tauri/icons/icon.icns"]
    paths += [f"app/src-tauri/icons/ios/{name}" for name in IOS]
    for folder in ANDROID:
        for name in (
            "ic_launcher.png",
            "ic_launcher_round.png",
            "ic_launcher_foreground.png",
            "ic_launcher_monochrome.png",
        ):
            paths.append(f"app/src-tauri/icons/android/{folder}/{name}")
    for name in (
        "android/mipmap-anydpi-v26/ic_launcher.xml",
        "android/mipmap-anydpi-v26/ic_launcher_round.xml",
        "android/values/ic_launcher_background.xml",
    ):
        paths.append(f"app/src-tauri/icons/{name}")
    for root in ("app/web", "web"):
        for name in (
            "icon.svg",
            "favicon.ico",
            "apple-touch-icon.png",
            "icons/icon-192.png",
            "icons/icon-512.png",
            "icons/icon-maskable-192.png",
            "icons/icon-maskable-512.png",
            "startup/scribe-startup-desktop.png",
            "startup/scribe-startup-phone.png",
        ):
            paths.append(f"{root}/{name}")
    paths += ["web/media/scribe-quill-lockup.png", "web/media/scribe-social-wide.png"]
    return paths


def check_provenance() -> None:
    for rel, digest in MASTERS.items():
        path = ROOT / rel
        if not path.is_file():
            raise SystemExit(f"missing master {rel}")
        actual = sha256(path)
        if actual != digest:
            raise SystemExit(f"{rel} is not the {MASTERS_COMMIT[:7]} master")
    report_path = ICONS / "crop-report.json"
    if not report_path.is_file():
        raise SystemExit("missing app/src-tauri/icons/crop-report.json")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("masters_commit") != MASTERS_COMMIT:
        raise SystemExit(f"crop-report.json masters_commit is {report.get('masters_commit')}, expected {MASTERS_COMMIT}")
    if report.get("masters") != MASTERS:
        raise SystemExit("crop-report.json master hashes do not match the 36bf942 pins")
    outputs = report.get("outputs")
    if not isinstance(outputs, dict) or not outputs:
        raise SystemExit("crop-report.json has no output hashes")
    for rel in required_outputs():
        if rel not in outputs:
            raise SystemExit(f"crop-report.json does not trace {rel}")
    for rel, digest in outputs.items():
        path = ROOT / rel
        if not path.is_file():
            raise SystemExit(f"missing output {rel}")
        actual = sha256(path)
        if actual != digest:
            raise SystemExit(f"{rel} is stale")
    for dest, src in COPIES.items():
        if sha256(ROOT / dest) != MASTERS[src]:
            raise SystemExit(f"{dest} is not a byte copy of {src}")


def monochrome_outside(path: Path) -> int:
    width, height, rgba = decode_rgba(path)
    outside = 0
    colored = 0
    cx = (width - 1) / 2
    cy = (height - 1) / 2
    limit = (66 / 108) * width / 2
    for y in range(height):
        for x in range(width):
            i = (y * width + x) * 4
            r, g, b, a = rgba[i : i + 4]
            if a < 16:
                continue
            if r < 250 or g < 250 or b < 250:
                colored += 1
            if math_hypot(x - cx, y - cy) > limit + 0.5:
                outside += 1
    if colored:
        raise SystemExit(f"{path.relative_to(ROOT)} monochrome layer has {colored} non-white pixels")
    return outside


def main() -> None:
    for name, size in DESKTOP.items():
        expect_opaque_rgba(ICONS / name, size)
    for name, size in IOS.items():
        expect_png(ICONS / "ios" / name, size, 2)
    for folder, (launcher, foreground) in ANDROID.items():
        base = ICONS / "android" / folder
        expect_png(base / "ic_launcher.png", launcher, 2)
        expect_png(base / "ic_launcher_round.png", launcher, 6)
        expect_png(base / "ic_launcher_foreground.png", foreground, 2)
        expect_png(base / "ic_launcher_monochrome.png", foreground, 6)
    for name, needle in (
        ("mipmap-anydpi-v26/ic_launcher.xml", "@mipmap/ic_launcher_monochrome"),
        ("mipmap-anydpi-v26/ic_launcher_round.xml", "@mipmap/ic_launcher_monochrome"),
        ("values/ic_launcher_background.xml", "#19262B"),
    ):
        path = ICONS / "android" / name
        if not path.is_file() or needle not in path.read_text(encoding="utf-8"):
            raise SystemExit(f"missing Android icon resource {name}")
    ico = (ICONS / "icon.ico").read_bytes()
    if ico[:4] != b"\x00\x00\x01\x00":
        raise SystemExit("icon.ico is not a Windows icon")
    count = struct.unpack("<H", ico[4:6])[0]
    if count < 4:
        raise SystemExit(f"icon.ico has {count} images")
    icns = (ICONS / "icon.icns").read_bytes()
    if icns[:4] != b"icns":
        raise SystemExit("icon.icns is not a macOS icon")
    for ostype in (b"ic07", b"ic08", b"ic09", b"ic10"):
        if ostype not in icns:
            raise SystemExit(f"icon.icns is missing {ostype.decode()}")
    foreground = ICONS / "android/mipmap-xxxhdpi/ic_launcher_foreground.png"
    clipped = ink_outside_safe_circle(foreground)
    if clipped:
        raise SystemExit(f"adaptive foreground still has {clipped} ink pixels outside the 66/108 circle")
    mono = ICONS / "android/mipmap-xxxhdpi/ic_launcher_monochrome.png"
    clipped = monochrome_outside(mono)
    if clipped:
        raise SystemExit(f"themed icon still has {clipped} ink pixels outside the 66/108 circle")
    for root in (ROOT / "app/web", ROOT / "web"):
        expect_png(root / "icons/icon-192.png", 192, 2)
        expect_png(root / "icons/icon-512.png", 512, 2)
        expect_png(root / "icons/icon-maskable-192.png", 192, 2)
        expect_png(root / "icons/icon-maskable-512.png", 512, 2)
        expect_png(root / "apple-touch-icon.png", 180, 2)
        if not (root / "icon.svg").is_file():
            raise SystemExit(f"missing {root.relative_to(ROOT)}/icon.svg")
        if not (root / "favicon.ico").read_bytes().startswith(b"\x00\x00\x01\x00"):
            raise SystemExit(f"{root.relative_to(ROOT)}/favicon.ico is not an ICO")
        for name, size in (("scribe-startup-desktop.png", (1120, 660)), ("scribe-startup-phone.png", (460, 880))):
            path = root / "startup" / name
            width, height, _ = png_header(path)
            if (width, height) != size:
                raise SystemExit(f"{path.relative_to(ROOT)} is {width}x{height}, expected {size[0]}x{size[1]}")
    for root in (ROOT / "app/web", ROOT / "web"):
        if maskable_outside(root / "icons/icon-maskable-512.png"):
            raise SystemExit(f"{root.relative_to(ROOT)} maskable icon still has ink outside the 80% safe circle")
    for name, size in (
        ("scribe-quill-lockup.png", (1080, 500)),
        ("scribe-social-wide.png", (1200, 630)),
    ):
        path = ROOT / "web/media" / name
        width, height, color = png_header(path)
        if (width, height) != size or color != 2:
            raise SystemExit(f"{path.relative_to(ROOT)} is {width}x{height} color {color}, expected {size[0]}x{size[1]} RGB")
    check_provenance()
    print("Night Field icon sizes ok")


def maskable_outside(path: Path) -> int:
    width, height, rgba = decode_rgba(path)
    outside = 0
    cx = (width - 1) / 2
    cy = (height - 1) / 2
    limit = 0.40 * width
    for y in range(height):
        for x in range(width):
            i = (y * width + x) * 4
            r, g, b, a = rgba[i : i + 4]
            if a >= 250 and abs(r - 0x19) <= 18 and abs(g - 0x26) <= 18 and abs(b - 0x2B) <= 18:
                continue
            if math_hypot(x - cx, y - cy) > limit + 0.5:
                outside += 1
    return outside


if __name__ == "__main__":
    main()
