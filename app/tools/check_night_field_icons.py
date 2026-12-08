#!/usr/bin/env python3
"""Confirm Night Field icon files match the 7213aa8 masters.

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

# SHA-256 of the artwork files at 7213aa88.
# That commit gives the SCRIBE pen the same pen art as QUILL, on top of the
# spine-in-front weave. PNG exports that commit did not redraw keep their bytes.
MASTERS_COMMIT = "7213aa8851aa9a191af4d77bbe9fb6178f56f2dd"
MASTERS = {
    "docs/media/night-field/identity/scribe-icon/design.svg": "18782bd7ff547c2c21f7ee003fa636f180e6bc88e0629180ef112be67f9c7aa0",
    "docs/media/night-field/identity/scribe-icon/design-small.svg": "b7e79f27b1f69170110e4ed13b03090374c8768eb38c41e7a0b319994db9ec64",
    "docs/media/night-field/identity/scribe-icon/icon-16.png": "90acd28d02795328e40be66be5c2ec253775b5b6309fce0af0132037fd9832f5",
    "docs/media/night-field/identity/scribe-icon/icon-24.png": "bfed954b4677ecad4658894ebbbea244c623c6744fb8f4411c0109927d7c0a67",
    "docs/media/night-field/splash/scribe-startup-desktop/scribe-startup-desktop.png": "bd2b6f2c6e68441f02201dd7eb2f14da13cac5d6dbf5531bf028da40a97b5672",
    "docs/media/night-field/splash/scribe-startup-phone/scribe-startup-phone.png": "bbd8c04ffc8c9095cc7a3a0e09a7d33c325643753e327c641938571f3f81c431",
    "docs/media/night-field/splash/quill-startup-desktop/quill-startup-desktop.png": "8984f053fdeb7ec9913a0d0bea6265c311e6a79951638d8f18434f7dfba0d252",
    "docs/media/night-field/splash/quill-startup-phone/quill-startup-phone.png": "0806b76bc433811d0a9e5c69eeca55897b5d78ef319f4c1ccafd9a6d7ba06ac9",
    "docs/media/night-field/identity/scribe-quill-lockup/scribe-quill-lockup.png": "2a5d4b84d711d5b54c411237dd06cfe19e03d69b45856323de498f39fd7542c8",
    "docs/media/night-field/showcase/scribe-social-wide.png": "41aa69eab4be50986696ee66ac0564868d30c64259a2cc450b9d9db8d5077d61",
}
COPIES = {
    "app/web/icon.svg": "docs/media/night-field/identity/scribe-icon/design.svg",
    "web/icon.svg": "docs/media/night-field/identity/scribe-icon/design.svg",
    "app/web/startup/scribe-startup-desktop.png": "docs/media/night-field/splash/scribe-startup-desktop/scribe-startup-desktop.png",
    "web/startup/scribe-startup-desktop.png": "docs/media/night-field/splash/scribe-startup-desktop/scribe-startup-desktop.png",
    "app/web/startup/scribe-startup-phone.png": "docs/media/night-field/splash/scribe-startup-phone/scribe-startup-phone.png",
    "web/startup/scribe-startup-phone.png": "docs/media/night-field/splash/scribe-startup-phone/scribe-startup-phone.png",
    "app/web/startup/quill-startup-desktop.png": "docs/media/night-field/splash/quill-startup-desktop/quill-startup-desktop.png",
    "web/startup/quill-startup-desktop.png": "docs/media/night-field/splash/quill-startup-desktop/quill-startup-desktop.png",
    "app/web/startup/quill-startup-phone.png": "docs/media/night-field/splash/quill-startup-phone/quill-startup-phone.png",
    "web/startup/quill-startup-phone.png": "docs/media/night-field/splash/quill-startup-phone/quill-startup-phone.png",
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
            "startup/quill-startup-desktop.png",
            "startup/quill-startup-phone.png",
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
        raise SystemExit(f"crop-report.json master hashes do not match the {MASTERS_COMMIT[:7]} pins")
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
    for hinted in ("icon-16.png", "icon-24.png"):
        blob = (ROOT / "docs/media/night-field/identity/scribe-icon" / hinted).read_bytes()
        if blob not in ico:
            raise SystemExit(f"icon.ico does not embed the hinted {hinted}")
        if blob not in (ICONS / "icon.icns").read_bytes() and hinted == "icon-16.png":
            raise SystemExit("icon.icns does not embed the hinted icon-16.png")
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
        for name, size in (
            ("scribe-startup-desktop.png", (1120, 660)),
            ("scribe-startup-phone.png", (460, 880)),
            ("quill-startup-desktop.png", (1120, 660)),
            ("quill-startup-phone.png", (460, 880)),
        ):
            path = root / "startup" / name
            width, height, _ = png_header(path)
            if (width, height) != size:
                raise SystemExit(f"{path.relative_to(ROOT)} is {width}x{height}, expected {size[0]}x{size[1]}")
    for root in (ROOT / "app/web", ROOT / "web"):
        if maskable_outside(root / "icons/icon-maskable-512.png"):
            raise SystemExit(f"{root.relative_to(ROOT)} maskable icon still has ink outside the 80% safe circle")
    for name, size, expect in (
        ("scribe-quill-lockup.png", (1024, 474), 6),
        ("scribe-social-wide.png", (1200, 630), 2),
    ):
        path = ROOT / "web/media" / name
        width, height, color = png_header(path)
        if (width, height) != size or color != expect:
            raise SystemExit(f"{path.relative_to(ROOT)} is {width}x{height} color {color}, expected {size[0]}x{size[1]} color {expect}")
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
