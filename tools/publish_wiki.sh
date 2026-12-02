#!/bin/sh
# Publish docs/wiki to https://github.com/mattdrum/Scribe.wiki.git
# Do not run this until that wiki repository exists. The owner's assistant publishes it.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
DEST=$(mktemp -d)
trap 'rm -rf "$DEST"' EXIT
git clone --depth 1 https://github.com/mattdrum/Scribe.wiki.git "$DEST"
cp "$ROOT"/docs/wiki/*.md "$DEST"/
cd "$DEST"
git add -A
if git diff --cached --quiet; then
  echo "wiki already matches docs/wiki"
  exit 0
fi
git -c user.email="scribe@localhost" -c user.name="SCRIBE publish" commit -m "Publish the SCRIBE 1.0 draft wiki"
git push origin HEAD
echo "published"
