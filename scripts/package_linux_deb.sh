#!/usr/bin/env bash
# Build the Linux app and package it as a .deb (installs on elementary OS, Ubuntu,
# Debian).  Run this ON LINUX (Flutter cannot cross-compile desktop apps).
#   scripts/package_linux_deb.sh
# Output: build/dist/bible-reader_<version>_<arch>.deb
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APPDIR="$ROOT/apps/mobile"
cd "$APPDIR"

[ -d linux ] || { echo "No linux/ folder. Run once:  cd apps/mobile && flutter create --platforms=macos,linux --project-name bible_reader --org com.example ."; exit 1; }

VERSION="$(grep '^version:' pubspec.yaml | sed 's/version: *//; s/+.*//')"
ARCH="$(dpkg --print-architecture)"            # amd64 or arm64
MULTIARCH="$(dpkg-architecture -qDEB_HOST_MULTIARCH 2>/dev/null || echo x86_64-linux-gnu)"

flutter pub get
flutter build linux --release
BUNDLE="$(ls -d build/linux/*/release/bundle | head -1)"
BIN="$(basename "$(find "$BUNDLE" -maxdepth 1 -type f -perm -u+x | head -1)")"
echo "Bundle: $BUNDLE  (binary: $BIN)"

PKG="$ROOT/build/dist/bible-reader_${VERSION}_${ARCH}"
rm -rf "$PKG"
mkdir -p "$PKG/DEBIAN" "$PKG/opt/bible-reader" "$PKG/usr/bin" \
         "$PKG/usr/share/applications" "$PKG/usr/share/icons/hicolor/256x256/apps"
cp -r "$BUNDLE/." "$PKG/opt/bible-reader/"

# Launcher: puts the app's lib folder on the library path (the SQLite link below lives there).
cat > "$PKG/usr/bin/bible-reader" <<LAUNCH
#!/bin/sh
export LD_LIBRARY_PATH="/opt/bible-reader/lib:\${LD_LIBRARY_PATH:-}"
exec /opt/bible-reader/$BIN "\$@"
LAUNCH
chmod 755 "$PKG/usr/bin/bible-reader"

cp "$ROOT/scripts/linux/bible-reader.png" "$PKG/usr/share/icons/hicolor/256x256/apps/bible-reader.png"
cat > "$PKG/usr/share/applications/bible-reader.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Bible Reader
Comment=Offline Bible reader with footnotes, dating notes and search
Exec=bible-reader
Icon=bible-reader
Terminal=false
Categories=Education;Literature;
Keywords=Bible;Scripture;
DESKTOP

cat > "$PKG/DEBIAN/control" <<CONTROL
Package: bible-reader
Version: $VERSION
Section: education
Priority: optional
Architecture: $ARCH
Depends: libgtk-3-0, libsqlite3-0, liblzma5
Maintainer: Bible Reader <noreply@example.com>
Description: Offline Bible reader
 Reads several Bible versions offline, with footnotes, dating notes and
 full-text search.
CONTROL

# The app opens "libsqlite3.so"; the runtime package only provides libsqlite3.so.0.
cat > "$PKG/DEBIAN/postinst" <<POSTINST
#!/bin/sh
set -e
mkdir -p /opt/bible-reader/lib
ln -sf /usr/lib/$MULTIARCH/libsqlite3.so.0 /opt/bible-reader/lib/libsqlite3.so
exit 0
POSTINST
chmod 755 "$PKG/DEBIAN/postinst"

dpkg-deb --build --root-owner-group "$PKG" "$ROOT/build/dist/bible-reader_${VERSION}_${ARCH}.deb"
echo
echo "Wrote build/dist/bible-reader_${VERSION}_${ARCH}.deb"
echo "Install:  sudo apt install ./build/dist/bible-reader_${VERSION}_${ARCH}.deb"
