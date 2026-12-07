# Bible project

USFM/SFM source files in, finished editions out (PDF today; DOCX, EPUB, web,
mobile and desktop later). The USFM is the source of truth; everything else is
generated from it.

## Quick start

    pip install -r requirements.txt
    make demo        # builds build/demo.pdf from the dummy files in tests/fixtures
    make test        # smoke test

To build your real edition, copy your numbered `.sfm` files (`00 …`, `01 …`
to `66 …`) into `source/usfm/` and run:

    make pdf         # -> build/bible.pdf

## Where things live

| Folder | What it is | Status |
|---|---|---|
| `source/<version>/` | one folder of untouched .sfm files per Bible version (LEB, NRSV, ...) | put files here |
| `source/xml/` | XML Bibles (Zefania, OSIS, simple); each file becomes a version | put files here |
| `data/` | print order, dates, dating notes, front matter (editable data) | ready to edit |
| `core/` | USFM parser, data model, edition builder (one database per version) | **working** |
| `renderers/pdf/` | `sfm_to_pdf.py`, the print-layout PDF script | **working** |
| `renderers/docx`, `epub`, `html` | other output formats | stubs |
| `apps/mobile/` | Flutter app (Android, macOS, Linux) over the edition databases | **v1 written, see its README** |
| `scripts/` | `package_macos.sh` (.dmg), `package_linux_deb.sh` (.deb) | **written; run on each OS** |
| `apps/web` | a web app | placeholder (`apps/desktop` is unused: desktop is in `apps/mobile`) |
| `tests/` | dummy fixtures and tests | working |
| `docs/ARCHITECTURE.md` | how it fits together and the migration plan | read this |

## Important

`renderers/pdf/sfm_to_pdf.py` still parses the USFM itself and carries its own
copy of the order and dating tables, so the PDF and the app currently use two
parsers. They agree on the fixtures, but when you fix a markup bug, fix it in
both until the PDF renderer is moved onto `core/` (docs/ARCHITECTURE.md, step 4).
The files in `data/` are what `core/build.py` (and so the app) reads.

## Quick start for the app

    make demo-db                      # two dummy versions into apps/mobile/assets/editions
    make app-data                     # your real versions from source/*/
    cd apps/mobile && cat README.md   # Flutter steps
