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
| `source/usfm/` | your untouched .sfm files | put files here |
| `data/` | print order, dates, dating notes, credits (editable data) | exported, ready to edit |
| `core/` | parser, data model, edition builder (shared by every output) | **stubs** |
| `renderers/pdf/` | `sfm_to_pdf.py`, the current working script | **working** |
| `renderers/docx`, `epub`, `html` | other output formats | stubs |
| `apps/web`, `mobile`, `desktop` | apps that read the built edition | placeholders |
| `tests/` | dummy fixtures and a smoke test | working |
| `docs/ARCHITECTURE.md` | how it fits together and the migration plan | read this |

## Important

`renderers/pdf/sfm_to_pdf.py` is still the whole pipeline in one file: it
parses the USFM itself and carries its own copy of the order and dating
tables. The files in `data/` are exports of those tables, not yet read by the
script. See the migration steps in `docs/ARCHITECTURE.md`.
