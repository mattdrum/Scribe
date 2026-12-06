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
for attempt in {1..60}; do
  pid=$(adb shell pidof -s org.scribe.viewer 2>/dev/null || true)
  pid=$(echo "$pid" | tr -d '\r')
  if [[ -n "$pid" ]] && adb shell cat /proc/net/unix | grep -F "webview_devtools_remote_${pid}" >/dev/null; then break; fi
  sleep 1
done
test -n "$pid"
adb forward tcp:9222 "localabstract:webview_devtools_remote_${pid}"
trap 'adb forward --remove tcp:9222' EXIT
node web/smoke/android-card-controls.mjs
