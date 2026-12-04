# Flutter app (Android)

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
- Not yet done: bookmarks/highlights, verse sharing, a settings page, parallel (side-by-side) versions.
