#!/usr/bin/env bash
# Exercise the installed Tauri APK's own System WebView through its debug socket.
set -euo pipefail
apk=$(find app/src-tauri/gen/android/app/build/outputs/apk -type f -iname '*debug*.apk' -path '*x86_64*' -print -quit)
if [[ -z "$apk" ]]; then
  # Tauri's universalDebug variant also accepts a single selected architecture.
  for candidate in $(find app/src-tauri/gen/android/app/build/outputs/apk -iname '*debug*.apk'); do
    if unzip -Z1 "$candidate" 'lib/x86_64/*.so' >/dev/null; then apk=$candidate; break; fi
  done
fi
test -f "$apk"
adb install -r "$apk"
adb shell monkey -p org.scribe.viewer -c android.intent.category.LAUNCHER 1
node web/smoke/android-card-controls.mjs
