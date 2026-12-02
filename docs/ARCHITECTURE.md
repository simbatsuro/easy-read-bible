# Architecture

    source/usfm  ->  core (parse, model, build)  ->  build/edition.json|sqlite
                                                        |-> renderers/pdf   -> bible.pdf
                                                        |-> renderers/docx  -> bible.docx
                                                        |-> renderers/epub  -> bible.epub
                                                        |-> renderers/html  -> static site
                                                        '-> apps/web (+ mobile, desktop wrappers)

## Where sfm_to_pdf.py goes

`renderers/pdf/sfm_to_pdf.py`. Today it does three jobs in one file:

| Job | Where it ends up |
|---|---|
| Parse USFM (footnotes, verses, poetry, titles) | `core/parser/usfm.py` |
| Order, names, dates, dating notes, front-matter text | `data/*.yaml`, `data/front_matter/` (already exported) |
| Page layout (3 columns, notes, headers, contents, merge) | stays in `renderers/pdf/` |

## Migration (each step keeps `make demo` working)

1. **Data first.** Make the script load `data/book_order.yaml`,
   `data/dating_notes.yaml` and `data/front_matter/*` instead of its built-in
   copies. Delete the copies. (Low risk, big editing win.)
2. **Parser.** Move the parsing functions into `core/parser/usfm.py`, returning
   `core.model.Book`. Add a test per fixture.
3. **Builder.** Implement `core/build.py` to write `build/edition.json`.
4. **PDF renderer** reads the Edition instead of raw USFM. Output must match
   step 0 (compare the PDFs).
5. Add renderers (docx, epub, html) and the web app, then wrap it for mobile
   and desktop.

## Rules of thumb

- The parser emits structure only: no fonts, no page logic.
- Anything a non-programmer might edit (dates, order, credits) is data, not code.
- Every formatting bug gets a small fixture in `tests/fixtures/` first.
