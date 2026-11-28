#!/usr/bin/env bash
# Builds "dist/Boltly.app" and "dist/Boltly-<version>-mac-<arch>.dmg". Run on a Mac:
#   ./build_mac.sh
# Needs Python 3.10+ (python.org or Homebrew). ffmpeg/Deno are optional at build time.
set -euo pipefail
cd "$(dirname "$0")"

PY=${PYTHON:-python3}
VERSION=$($PY -c "from version import VERSION; print(VERSION)")
ARCH=$(uname -m)                      # arm64 (Apple Silicon) or x86_64 (Intel)
APP="dist/Boltly.app"
DMG="dist/Boltly-$VERSION-mac-$ARCH.dmg"
echo "Building Boltly $VERSION for macOS ($ARCH)"

$PY -m pip install -q --upgrade pip
$PY -m pip install -q -r requirements.txt pyinstaller
$PY assets/make_icons.py
$PY build_extension.py

$PY -m PyInstaller --noconfirm --clean --windowed --name "Boltly" \
  --icon assets/icon.icns --osx-bundle-identifier app.boltly \
  --add-data "assets/icon.png:assets" --add-data "ui:ui" \
  --add-data "extension/chromium:extension/chromium" \
  --add-data "extension/firefox:extension/firefox" \
  --collect-all yt_dlp_ejs --copy-metadata yt-dlp --collect-data certifi --hidden-import certifi \
  --exclude-module tkinter --exclude-module customtkinter \
  --exclude-module numpy --exclude-module matplotlib \
  app.py

# Info.plist: version, category, allow the local (127.0.0.1) interface server, Retina
PLIST="$APP/Contents/Info.plist"
pb() { /usr/libexec/PlistBuddy -c "$1" "$PLIST" 2>/dev/null || true; }
pb "Set :CFBundleShortVersionString $VERSION"
pb "Add :CFBundleShortVersionString string $VERSION"
pb "Set :CFBundleVersion $VERSION"
pb "Add :LSApplicationCategoryType string public.app-category.utilities"
pb "Add :NSHighResolutionCapable bool true"
pb "Add :NSAppTransportSecurity dict"
pb "Add :NSAppTransportSecurity:NSAllowsLocalNetworking bool true"
pb "Add :NSHumanReadableCopyright string Boltly"

# Editing Info.plist breaks the signature: sign again (ad-hoc; see README for real signing)
codesign --force --deep --sign - "$APP"

# .dmg with the usual "drag to Applications" layout
STAGE=$(mktemp -d)
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
rm -f "$DMG"
hdiutil create -volname "Boltly" -srcfolder "$STAGE" -ov -format UDZO "$DMG" >/dev/null
rm -rf "$STAGE"

echo "Done: $APP"
echo "      $DMG ($(du -h "$DMG" | cut -f1))"
