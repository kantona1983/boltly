#!/usr/bin/env bash
# Builds the Safari extension (macOS). Needs Xcode (not just the command-line tools).
#   ./build_safari.sh
# Result: "dist/Boltly for Safari.app". Open it once, then in Safari:
#   Settings > Extensions > tick "Boltly".
# Unsigned builds: Safari > Settings > Advanced > "Show features for web developers", then
#   Develop menu > "Allow Unsigned Extensions" (Safari forgets this when it quits).
# Safari has no downloads API, so it can't catch normal downloads; the YouTube / social
# buttons, the right-click menu and "Download links on this page" work.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
$PY build_extension.py >/dev/null
OUT=build/safari
rm -rf "$OUT"
xcrun safari-web-extension-converter extension/safari \
  --project-location "$OUT" --app-name "Boltly for Safari" \
  --bundle-identifier app.boltly.safari --macos-only --no-open --no-prompt --copy-resources --force
PROJ=$(find "$OUT" -name "*.xcodeproj" -maxdepth 3 | head -1)
xcodebuild -project "$PROJ" -scheme "Boltly for Safari" -configuration Release \
  -derivedDataPath "$OUT/derived" CODE_SIGN_IDENTITY="-" CODE_SIGNING_REQUIRED=NO build | tail -3
APP=$(find "$OUT/derived" -name "Boltly for Safari.app" -type d | head -1)
mkdir -p dist
rm -rf "dist/Boltly for Safari.app"
cp -R "$APP" "dist/Boltly for Safari.app"
echo "Done: dist/Boltly for Safari.app"
