# Easy Read Bible

Easy Read Bible is a Bible reading and publishing toolkit. USFM/SFM and XML source files go in;
a print-ready PDF and reading apps for Android, macOS and Linux come out. The
source text is the single source of truth, and everything else is generated
from it.

> **Status: work in progress, not released.** Bible texts keep their own
> copyright. Builds containing real text are for private testing only until the
> licensing review described in [LICENCE.md](LICENCE.md) is done.

## What it does today

- **PDF edition** (`make pdf`): three-column pages with the footnotes in the
  centre column, running headers with the first and last verse on each page,
  every book starting on an even page, a clickable contents with bookmarks, and
  a dating note on each book's first page.
- **Dating and order:** books are printed in the chronological order of
  composition from Wikipedia's "Dating the Bible", with the traditional dates
  kept beside the scholarly ones as the counter-argument.
- **Several Bible versions:** each USFM folder, and each whole-Bible XML file
  (Zefania, OSIS, simple book/chapter/verse XML), becomes one version, stored as
  its own SQLite database with a full-text search index.
- **Reader app** (Flutter): standard Book, Chapter, Verse navigation (standard
  or chronological book order), a version selector that keeps your place,
  footnotes and dating panel, search, adjustable text size.
- **Platforms:** Android works; macOS and Linux (elementary OS) share the same
  code, with packaging scripts for a `.dmg` and a `.deb`.

## Progress

| Area | State |
|---|---|
| USFM parser (`\f` and `\ef` notes, poetry, headings, front matter) | done |
| PDF generator (layout, footnotes, headers, contents, dating notes) | done |
| Edition builder and per-version SQLite databases | done |
| XML import (Zefania, OSIS, simple) | done, tested on one real file |
| Android app v1 | done |
| macOS and Linux apps | code written; first builds being tested |
| Bookmarks and highlights, parallel versions, settings page | not started |
| DOCX, EPUB and web outputs | stubs only |
| Move the PDF script onto `core/` (one parser instead of two) | not started |
| Linux Flatpak, signed macOS build | not started |
| **Licensing review of each Bible text** | **to do before any release** |

## Quick start

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt

    make demo          # PDF from the dummy files -> build/demo.pdf
    make test          # tests

To use your own texts, put them under `source/` (one folder per USFM version;
XML files can all go in `source/xml/`), then:

    make pdf           # PDF -> build/bible.pdf (from source/usfm)
    make app-data      # build every version into the app's assets
    make inspect FILE="source/xml/My Bible.xml"   # check an XML file first

The app: see [apps/mobile/README.md](apps/mobile/README.md). In short, from
`apps/mobile` run `flutter pub get`, then `flutter run -d <android|macos|linux>`.
Desktop packages: `make desktop-macos` (on a Mac) and `make desktop-linux` (on
Linux).

## Where things live

| Folder | What it is |
|---|---|
| `source/<version>/` | untouched .sfm/.usfm files, one folder per version |
| `source/xml/` | XML Bibles; each whole-Bible file is its own version |
| `data/` | print order, dates, dating notes, front matter (editable data) |
| `core/` | parser, XML importers, data model, edition builder |
| `renderers/pdf/` | `sfm_to_pdf.py`, the print-layout PDF script |
| `renderers/docx`, `epub`, `html` | other output formats (stubs) |
| `apps/mobile/` | the Flutter app for Android, macOS and Linux |
| `apps/web`, `apps/desktop` | placeholders (desktop is built from `apps/mobile`) |
| `scripts/` | `package_macos.sh` (.dmg) and `package_linux_deb.sh` (.deb) |
| `tests/` | dummy fixtures and tests |
| `docs/ARCHITECTURE.md` | how it fits together and the migration plan |

## Things to know

- The PDF script (`renderers/pdf/sfm_to_pdf.py`) still has its own USFM parser
  and its own copy of the order and dating tables, while the app uses `core/`.
  When you fix a markup bug, fix it in both until the PDF renderer is moved onto
  `core/` (see `docs/ARCHITECTURE.md`). The app and its databases read `data/`.
- XML Bibles carry no paragraph information, so each verse is shown on its own
  line by default; set `layout: flow` in the version's `.yaml` to run them
  together. See `source/xml/README.md`.
- Each full version adds roughly 12 MB to the app before compression.
- Desktop builds must be made on their own OS (Flutter cannot cross-compile
  them).

## Licence

See [LICENCE.md](LICENCE.md). In short: the code is all rights reserved for now,
the dating notes credit Wikipedia (CC BY-SA), the demo data is made-up text, and
each Bible translation stays with its own copyright holder, to be reviewed before
any release.
