# Easy Read Bible: architecture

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

1. **Data first.** Make the PDF script load `data/book_order.yaml`,
   `data/dating_notes.yaml` and `data/front_matter/*` instead of its built-in
   copies, then delete the copies. *(Not done: `core/build.py` and the app
   already read these files; the PDF script does not.)*
2. **Parser.** DONE for the app: `core/parser/usfm.py` returns `core.model.Book`
   (handles `\f` and `\ef` notes, `\fq`, `\xt`, poetry, headings, front matter).
3. **Builder.** DONE: `core/build.py --all` writes one SQLite database per version
   (books, verses, notes, FTS4 index) plus `editions.json`, which the app reads.
4. **PDF renderer** reads the Edition instead of raw USFM, so there is one parser.
   Output must match today's PDF (compare page by page). Until then, fix markup
   bugs in both places.
5. Add renderers (docx, epub, html) and the web app; desktop wraps the web app.
   Mobile is the Flutter app in `apps/mobile/`.

## Source formats

USFM/SFM (`core/parser/usfm.py`) and XML (`core/importers/xmlbible.py`: Zefania and
simple book/chapter/verse XML, OSIS) both produce the same `core.model.Book`, so the
builder, the database and the app do not care which format a version came from.
Add a format by writing another importer that returns `Book` objects.

## Rules of thumb

- The parser emits structure only: no fonts, no page logic.
- Anything a non-programmer might edit (dates, order, credits) is data, not code.
- Every formatting bug gets a small fixture in `tests/fixtures/` first.
