#!/bin/bash
# Sign a pre-alpha APK with the reusable TEST-ONLY key from the environment.
# Never enable xtrace. Never print the keystore, passwords, or key bytes.
set -euo pipefail

required=(
  ANDROID_TEST_KEYSTORE_B64
  ANDROID_TEST_KEYSTORE_PASSWORD
  ANDROID_TEST_KEY_ALIAS
  ANDROID_TEST_KEY_PASSWORD
)
missing=()
for name in "${required[@]}"; do
  if [[ -z "${!name:-}" ]]; then
    missing+=("$name")
  fi
done
if ((${#missing[@]})); then
  echo "::error::Android in-place upgrades need one reusable TEST-ONLY signing key."
  echo "This is not a production or Play Store release key. Do not commit the keystore or the passwords."
  echo "Add these GitHub Actions repository secrets:"
  for name in "${missing[@]}"; do
    echo "  - ${name}"
  done
  echo "Create a PKCS12 keystore locally, then store only the secret values:"
  echo "  keytool -genkeypair -keystore scribe-android-test.p12 -storetype PKCS12 \\"
  echo "    -alias scribe-test -keyalg RSA -keysize 2048 -validity 3650 \\"
  echo "    -dname 'CN=SCRIBE Android test'"
  echo "  ANDROID_TEST_KEYSTORE_B64 is the output of: base64 -w0 scribe-android-test.p12"
  echo "  ANDROID_TEST_KEYSTORE_PASSWORD, ANDROID_TEST_KEY_ALIAS, and ANDROID_TEST_KEY_PASSWORD are the values you chose."
  echo "The APK already installed from a disposable per-build key cannot be upgraded in place."
  echo "Uninstall that one build after exporting any answers you need. Later APKs signed with this key install over each other."
  exit 1
fi

if [[ $# -ne 2 ]]; then
  echo "usage: android_test_sign.sh <input-apk> <output-apk>" >&2
  exit 2
fi

tools="${ANDROID_HOME:?ANDROID_HOME is required}/build-tools/36.0.0"
umask 077
workdir=$(mktemp -d)
trap 'rm -rf "$workdir"' EXIT
key="$workdir/scribe-test.p12"
printf '%s' "$ANDROID_TEST_KEYSTORE_B64" | base64 -d > "$key"
aligned="$workdir/aligned.apk"
"$tools/zipalign" -P 16 -f 4 "$1" "$aligned"
mkdir -p "$(dirname "$2")"
"$tools/apksigner" sign \
  --ks "$key" \
  --ks-pass env:ANDROID_TEST_KEYSTORE_PASSWORD \
  --ks-key-alias "$ANDROID_TEST_KEY_ALIAS" \
  --key-pass env:ANDROID_TEST_KEY_PASSWORD \
  --out "$2" \
  "$aligned"
fingerprint=$("$tools/apksigner" verify --print-certs "$2" | awk -F': ' '/Signer #1 certificate SHA-256 digest:/{print $2; exit}')
if [[ -z "$fingerprint" ]]; then
  echo "::error::Signed APK did not produce a certificate SHA-256 fingerprint." >&2
  exit 1
fi
badging=$("$tools/aapt" dump badging "$2")
package=$(printf '%s\n' "$badging" | awk -F"'" '/^package:/{print $2; exit}')
version=$(printf '%s\n' "$badging" | awk -F"'" '/^package:/{print $4; exit}')
if [[ "$package" != "org.scribe.viewer" ]]; then
  echo "::error::Expected applicationId org.scribe.viewer, found ${package}." >&2
  exit 1
fi
echo "Signed test APK applicationId=${package} versionCode=${version}"
echo "Test certificate SHA-256: ${fingerprint}"
