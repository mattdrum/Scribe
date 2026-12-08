#!/usr/bin/env python3
"""Fail if the Tauri apps would not embed the website's built editor.

For the main, Android and iOS Tauri configs (platform configs inherit the main
build settings), check that:
  1. build.frontendDist resolves to web/dist (the output of web/build.mjs),
  2. build.beforeBuildCommand runs tools/tauri-frontend.mjs (which runs the web build),
  3. when web/dist exists, every file Tauri embeds (relative imports from index.html,
     plus every file in the directory) is byte-identical to web/dist.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAURI = ROOT / "app" / "src-tauri"
SITE = (ROOT / "web" / "dist").resolve()
HOOK = "tools/tauri-frontend.mjs"


def load(name):
    return json.loads((TAURI / name).read_text())


def hook_script(value):
    if isinstance(value, dict):
        return value.get("script", "")
    return value or ""


def files(base):
    out = {}
    for p in sorted(base.rglob("*")):
        if p.is_file():
            out[p.relative_to(base).as_posix()] = p.read_bytes()
    return out


def main():
    errors = []
    base = load("tauri.conf.json").get("build", {})
    for name in ["tauri.conf.json", "tauri.android.conf.json", "tauri.ios.conf.json"]:
        build = dict(base)
        build.update(load(name).get("build", {}))
        dist = build.get("frontendDist")
        if not isinstance(dist, str):
            errors.append(f"{name}: frontendDist is not a directory path: {dist!r}")
            continue
        resolved = (TAURI / dist).resolve()
        if resolved != SITE:
            errors.append(f"{name}: frontendDist {dist!r} is {resolved}, not the site dist {SITE}")
        if HOOK not in hook_script(build.get("beforeBuildCommand")):
            errors.append(f"{name}: beforeBuildCommand does not run {HOOK}: {build.get('beforeBuildCommand')!r}")
        if resolved.is_dir() and SITE.is_dir() and resolved != SITE:
            a, b = files(resolved), files(SITE)
            only_tauri = sorted(set(a) - set(b))
            only_site = sorted(set(b) - set(a))
            changed = sorted(f for f in set(a) & set(b) if a[f] != b[f])
            errors.append(
                f"{name}: Tauri frontend differs from site dist: {len(only_tauri)} only in Tauri, "
                f"{len(only_site)} only in site dist, {len(changed)} different content"
            )
            for label, names in [("only in Tauri", only_tauri), ("only in site dist", only_site), ("different", changed)]:
                if names:
                    more = f" (+{len(names) - 8} more)" if len(names) > 8 else ""
                    errors.append(f"    {label}: {', '.join(names[:8])}{more}")
    if SITE.is_dir():
        index = SITE / "index.html"
        if not index.is_file():
            errors.append("web/dist has no index.html")
    if errors:
        print("Tauri frontend check FAILED:")
        for e in errors:
            print("  " + e)
        return 1
    state = "compared with web/dist" if SITE.is_dir() else "web/dist not built here; config paths checked"
    print(f"Tauri frontend check OK: main, Android and iOS embed web/dist ({state})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
