#!/usr/bin/env bash
# Build the macOS app and wrap it in a .dmg.  Run this ON A MAC.
#   scripts/package_macos.sh
# Output: build/dist/EasyReadBible-macos.dmg
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/apps/mobile"

[ -d macos ] || { echo "No macos/ folder. Run once:  cd apps/mobile && flutter create --platforms=macos,linux --project-name bible_reader --org com.example ."; exit 1; }

flutter pub get
flutter build macos --release

APP="$(ls -d build/macos/Build/Products/Release/*.app | head -1)"
echo "Built: $APP"

# Ad-hoc signature so the app runs on Apple Silicon. (Distributing to other Macs
# without a Developer ID certificate means users right-click > Open the first time.)
codesign --force --deep --sign - "$APP" || true

mkdir -p "$ROOT/build/dist"
OUT="$ROOT/build/dist/EasyReadBible-macos.dmg"
rm -f "$OUT"
STAGE="$(mktemp -d)"
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
hdiutil create -volname "Easy Read Bible" -srcfolder "$STAGE" -ov -format UDZO "$OUT"
rm -rf "$STAGE"
echo "Wrote $OUT"
