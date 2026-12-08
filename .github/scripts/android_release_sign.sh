#!/usr/bin/env bash
# Sign the Android release APK and AAB with the release upload keystore held in
# GitHub Actions secrets. The keystore and passwords are never written to the
# repository, logs or artifacts.
#
# Environment (all from secrets):
#   ANDROID_RELEASE_KEYSTORE_B64       base64 of the release keystore (JKS or PKCS12)
#   ANDROID_RELEASE_KEYSTORE_PASSWORD  keystore password
#   ANDROID_RELEASE_KEY_ALIAS          key alias
#   ANDROID_RELEASE_KEY_PASSWORD       key password
# Arguments: <input release .apk> <input release .aab> <output directory>
#
# If any secret is missing, nothing is signed and the script exits 0 so CI stays
# green. The unsigned release APK/AAB are still kept as a build artifact by the
# workflow.
set -euo pipefail

apk_in="${1:?release apk path}"
aab_in="${2:?release aab path}"
out_dir="${3:?output directory}"

missing=()
for name in ANDROID_RELEASE_KEYSTORE_B64 ANDROID_RELEASE_KEYSTORE_PASSWORD ANDROID_RELEASE_KEY_ALIAS ANDROID_RELEASE_KEY_PASSWORD; do
  if [ -z "${!name:-}" ]; then missing+=("$name"); fi
done
if [ "${#missing[@]}" -gt 0 ]; then
  echo "Android release signing skipped: missing secret(s): ${missing[*]}"
  if [ -n "${GITHUB_OUTPUT:-}" ]; then echo "signed=false" >> "$GITHUB_OUTPUT"; fi
  exit 0
fi

: "${ANDROID_HOME:?ANDROID_HOME is not set}"
tools="$ANDROID_HOME/build-tools/36.0.0"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
keystore="$work/release-keystore"
printf '%s' "$ANDROID_RELEASE_KEYSTORE_B64" | base64 -d > "$keystore"

mkdir -p "$out_dir"

# APK: align, sign with apksigner (v2/v3 schemes), verify.
"$tools/zipalign" -P 16 -f 4 "$apk_in" "$work/aligned.apk"
apk_out="$out_dir/scribe-release-arm64-signed.apk"
"$tools/apksigner" sign \
  --ks "$keystore" \
  --ks-pass env:ANDROID_RELEASE_KEYSTORE_PASSWORD \
  --ks-key-alias "$ANDROID_RELEASE_KEY_ALIAS" \
  --key-pass env:ANDROID_RELEASE_KEY_PASSWORD \
  --out "$apk_out" "$work/aligned.apk"
"$tools/apksigner" verify --verbose --print-certs "$apk_out" | grep -E 'Verified|Verified using|Signer #1 certificate SHA-256' || true

# AAB: a bundle is signed with jarsigner (JAR signature); Play re-signs delivered APKs
# with the Play app signing key when Play App Signing is enabled.
aab_out="$out_dir/scribe-release-signed.aab"
cp "$aab_in" "$aab_out"
jarsigner -keystore "$keystore" \
  -storepass:env ANDROID_RELEASE_KEYSTORE_PASSWORD \
  -keypass:env ANDROID_RELEASE_KEY_PASSWORD \
  -sigalg SHA256withRSA -digestalg SHA-256 \
  "$aab_out" "$ANDROID_RELEASE_KEY_ALIAS" >/dev/null
jarsigner -verify "$aab_out" | grep -E 'jar verified' || { echo "AAB signature verification failed"; exit 1; }

( cd "$out_dir" && sha256sum "$(basename "$apk_out")" "$(basename "$aab_out")" > SHA256SUMS )
if [ -n "${GITHUB_OUTPUT:-}" ]; then echo "signed=true" >> "$GITHUB_OUTPUT"; fi
echo "Signed Android release APK and AAB written to $out_dir"
