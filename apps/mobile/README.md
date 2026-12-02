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

From the project root:

    make app-data      # builds build/edition.sqlite from source/usfm
                       # and copies it + edition_version.txt into apps/mobile/assets/

The app copies the bundled database into its own storage on first launch, and
again whenever `assets/edition_version.txt` changes (the version is a hash of
the text), so a rebuilt edition replaces the old one automatically.

## Release build

    flutter build appbundle --release     # Play Store
    flutter build apk --release           # sideload

## Layout

    lib/main.dart                  providers + app shell
    lib/data/edition_db.dart       opens the DB; books / verses / notes / search queries
    lib/data/models.dart           row classes
    lib/state/reader_state.dart    last position and text size (shared_preferences)
    lib/ui/home_page.dart          Books | Search tabs, grouped by period, "Continue"
    lib/ui/chapter_picker_page.dart
    lib/ui/reader_page.dart        PageView of chapters; verses, poetry, headings
    lib/ui/search_page.dart        FTS4 search, tap a hit to open and highlight the verse
    lib/ui/markup.dart             tokenizer for <i> and [[fn:x]] (unit-tested)
    lib/ui/widgets/verse_text.dart inline markup -> TextSpans, tappable footnote letters
    lib/ui/widgets/notes_sheet.dart  Footnotes | Dating bottom sheet

## Notes

- Search uses SQLite FTS4 (every Android version has it); words match as prefixes.
- Verse text uses the markup described in `core/parser/usfm.py`.
- Not yet done: bookmarks/highlights, verse sharing, a settings page.
