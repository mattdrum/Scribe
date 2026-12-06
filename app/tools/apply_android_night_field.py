#!/usr/bin/env python3
"""Copy Night Field launcher icons and the splash theme into a generated Android project.

`cargo tauri android init` writes the CLI template mipmaps. Run this after init
and before the Gradle build. It edits resource XML and the manifest theme
attributes only. It does not read or write Gradle, versionCode, or signing.

    python3 app/tools/apply_android_night_field.py
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
GEN = APP / "src-tauri/gen/android/app/src/main"
RES = GEN / "res"
ICONS = APP / "src-tauri/icons/android"
OVERLAY = APP / "src-tauri/android/res"

SPLASH_ITEMS = (
    '<item name="android:windowBackground">@drawable/splash_legacy</item>',
    '<item name="android:windowSplashScreenBackground">@color/ic_launcher_background</item>',
    '<item name="android:windowSplashScreenAnimatedIcon">@mipmap/ic_launcher_foreground</item>',
    '<item name="android:windowSplashScreenIconBackgroundColor">@color/ic_launcher_background</item>',
)


def copy_tree(source: Path, dest: Path) -> None:
    for path in source.rglob("*"):
        if not path.is_file():
            continue
        target = dest / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)


def patch_theme(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "</style>" not in text:
        raise SystemExit(f"{path} has no theme style to extend")
    missing = [item for item in SPLASH_ITEMS if item not in text]
    if not missing:
        return
    insertion = "\n".join(f"        {item}" for item in missing)
    text, count = re.subn(r"\n[ \t]*</style>", "\n" + insertion + "\n    </style>", text, count=1)
    if count != 1:
        raise SystemExit(f"{path} has no style close tag")
    path.write_text(text, encoding="utf-8")


def patch_manifest(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "android:roundIcon=" not in text:
        needle = 'android:icon="@mipmap/ic_launcher"'
        if needle not in text:
            raise SystemExit(f"{path} has no launcher icon attribute")
        text = text.replace(needle, needle + '\n        android:roundIcon="@mipmap/ic_launcher_round"', 1)
    path.write_text(text, encoding="utf-8")


def main() -> None:
    if not RES.is_dir():
        raise SystemExit(f"No generated Android project at {RES}. Run cargo tauri android init first.")
    if not ICONS.is_dir():
        raise SystemExit(f"Missing {ICONS}. Run render_night_field_icons.py first.")
    copy_tree(ICONS, RES)
    copy_tree(OVERLAY, RES)
    for name in ("values/themes.xml", "values-night/themes.xml"):
        theme = RES / name
        if theme.is_file():
            patch_theme(theme)
    manifest = GEN / "AndroidManifest.xml"
    patch_manifest(manifest)
    print(f"Applied Night Field icons and splash theme in {RES}")


if __name__ == "__main__":
    main()
