# Easy Read Bible: Flutter app (Android, macOS, Linux)

(The folder is still called `mobile`; the same code runs on the desktop too.)

Offline reader over `assets/edition.sqlite`, the file `core/build.py` exports.
Version 1: browse books and chapters (swipe between chapters), full-text
search, and a sheet with the chapter's footnotes and the book's dating notes.

## First run

The platform folder is not in the repo; generate it once:

    cd apps/mobile
    flutter create --platforms=android --project-name bible_reader --org com.example .
    rm -f test/widget_test.dart      # the template test does not match this app
    flutter pub get
    flutter test
    flutter run

`flutter create .` should leave `lib/` and `pubspec.yaml` alone; if it did
replace `lib/main.dart`, restore it from the zip.

## Putting your real text in the app

One folder per Bible version under `source/` (see `source/usfm/README.md`):

    source/usfm/   your LEB files
    source/nrsv/   edition.yaml + NRSV files
    source/nkjv/   edition.yaml + NKJV files
    source/xml/    any number of XML Bibles; each file is a version

From the project root:

    make app-data      # builds every version into apps/mobile/assets/editions/

Then stop the app and run `flutter run` again (assets are bundled at build
time). The app copies each version's database into its own storage on first
use, and again whenever that version's text changes.

## Navigation

- The reader is the home screen. The app bar has two buttons: the passage
  (`John 3`) and the version (`LEB`).
- Tap the passage to open **Go to**: Book -> Chapter -> Verse. Books are in the
  standard order (Old Testament / New Testament / Deuterocanonical) with a
  switch to the chronological order.
- Tap the version to switch. Your book and chapter carry over, because places
  are stored as book codes (JHN), not per-version ids.
- Swipe left/right between chapters; the buttons at the foot of a chapter step
  across book boundaries.
- Search covers the current version.

## Desktop: macOS and Linux (elementary OS)

Desktop apps are built **on their own OS**: Flutter cannot cross-compile them.
The same code and the same editions go into every platform, so run
`make app-data` first (from the project root) to put your versions into
`apps/mobile/assets/editions/`.

One-time setup, from `apps/mobile` (this adds the `macos/` and `linux/` folders
next to `android/`):

    flutter create --platforms=macos,linux --project-name bible_reader --org com.example .
    rm -f test/widget_test.dart      # if it was recreated
    cd ../.. && make branding        # shows "Easy Read Bible" as the app/window name

The code's internal id stays `bible_reader` (Dart package names cannot contain
spaces or capitals); `make branding` only sets the name people see: the Android
app label, the macOS app name and the Linux window title. Run it again after
re-generating a platform folder.

### macOS (on your Mac)

Needs Xcode (from the App Store) and CocoaPods (`brew install cocoapods`).
`flutter doctor` tells you what is missing.

    cd apps/mobile
    flutter run -d macos                # try it
    cd ../.. && make desktop-macos      # -> build/dist/EasyReadBible-macos.dmg

The .dmg is unsigned. It runs on the Mac that built it. On another Mac,
Control-click the app > Open the first time (or `xattr -dr com.apple.quarantine`
on it). Removing that warning needs an Apple Developer ID and notarisation.

### Linux / elementary OS (on the Linux machine, or a VM)

Install Flutter for Linux (download the SDK from flutter.dev and add `flutter/bin`
to your PATH; `snap` is not installed on elementary by default), then:

    sudo apt install clang cmake ninja-build pkg-config libgtk-3-dev liblzma-dev libsqlite3-dev
    flutter doctor
    cd apps/mobile
    flutter run -d linux                # try it
    cd ../.. && make desktop-linux      # -> build/dist/easy-read-bible_0.1.0_amd64.deb

Install the package with:

    sudo apt install ./build/dist/easy-read-bible_0.1.0_amd64.deb

It then appears in the applications menu as "Easy Read Bible". `libsqlite3-dev` is
only needed to *run from source*; the .deb depends on the normal runtime
library instead. Build on elementary OS 7 (or Ubuntu 22.04) and the package also
installs on newer releases.

elementary's AppCenter takes Flatpaks, not .deb files. A Flatpak is possible
later; the .deb is the quickest route for your own machines.

### What is different on the desktop

- Wide windows (720 px and up) get a side navigation rail instead of the bottom
  bar, and the text is kept to a readable width.
- Left / Right arrow keys change chapter; Ctrl+F (Cmd+F on a Mac) opens Search;
  the app bar has previous/next chapter buttons.
- A mouse or trackpad can drag between chapters, as a finger does on a phone.
- On Linux the databases are copied to `~/.local/share/` (the app's data folder)
  and opened with SQLite through FFI (`sqflite_common_ffi`); macOS uses the same
  native plugin as the phone.
- The window title and starting size come from the generated runner
  (`linux/runner/my_application.cc`, `macos/Runner/`), if you want to change them.

## Release build

    flutter build appbundle --release     # Play Store
    flutter build apk --release           # sideload

## Layout

    lib/main.dart                    loads AppState; provider above MaterialApp
    lib/data/edition_store.dart      reads editions.json; copies/opens each version's DB
    lib/data/edition_db.dart         books / verses / notes / search queries (one version)
    lib/data/models.dart             EditionMeta, BookInfo, VerseRow, ...
    lib/state/app_state.dart         version, book code, chapter, text size, book order
    lib/ui/home_shell.dart           Read | Search tabs
    lib/ui/read_screen.dart          app bar (passage + version), chapter pager, chapter view
    lib/ui/picker_page.dart          Go to: Book -> Chapter -> Verse
    lib/ui/search_page.dart          FTS4 search in the current version
    lib/ui/markup.dart               tokenizer for <i> and [[fn:x]] (unit-tested)
    lib/ui/widgets/edition_sheet.dart  version selector
    lib/ui/widgets/verse_text.dart   inline markup -> TextSpans, tappable footnote letters
    lib/ui/widgets/notes_sheet.dart  Footnotes | Dating bottom sheet

## Notes

- Search uses SQLite FTS4 (every Android version has it); words match as prefixes.
- Verse text uses the markup described in `core/parser/usfm.py`.
- Dating notes and the chronological order come from `data/` and are attached to every version.
- Not yet done: a Flatpak for elementary's AppCenter, a signed macOS build, bookmarks/highlights, verse sharing, a settings page, parallel (side-by-side) versions.
