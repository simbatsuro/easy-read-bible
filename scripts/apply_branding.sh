#!/usr/bin/env bash
# Show "Easy Read Bible" as the app name on each platform (the code's internal id stays
# bible_reader). Safe to run repeatedly; skips platform folders that do not exist.
#   scripts/apply_branding.sh        or:   make branding
set -euo pipefail

NAME="Easy Read Bible"
APP="$(cd "$(dirname "$0")/.." && pwd)/apps/mobile"

# Android: the label under the launcher icon.
MANIFEST="$APP/android/app/src/main/AndroidManifest.xml"
if [ -f "$MANIFEST" ]; then
  perl -pi -e "s/android:label=\"[^\"]*\"/android:label=\"$NAME\"/" "$MANIFEST"
  echo "Android: label set"
fi

# macOS: the app name (Easy Read Bible.app) and its menu bar name.
XCCONFIG="$APP/macos/Runner/Configs/AppInfo.xcconfig"
if [ -f "$XCCONFIG" ]; then
  perl -pi -e "s/^PRODUCT_NAME\s*=.*/PRODUCT_NAME = $NAME/" "$XCCONFIG"
  echo "macOS: PRODUCT_NAME set"
fi

# Linux: the window / header bar title.
CC="$APP/linux/runner/my_application.cc"
if [ -f "$CC" ]; then
  perl -pi -e "s/(gtk_header_bar_set_title\(header_bar,\s*)\"[^\"]*\"/\$1\"$NAME\"/; s/(gtk_window_set_title\(window,\s*)\"[^\"]*\"/\$1\"$NAME\"/" "$CC"
  echo "Linux: window title set"
fi
echo "Done."
