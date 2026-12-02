"""USFM -> model.Book.   STUB.

Move here from renderers/pdf/sfm_to_pdf.py:
  - clean_usfm, strip_usfm_markers, extract_footnotes (\\f and \\ef notes)
  - read_book_code / read_book_title
  - the line-by-line \\c \\v \\p \\q \\s parsing now inside build_story()
The parser should emit structure only (no ReportLab, no formatting), so DOCX,
EPUB, HTML and the apps can all use it.
"""
from pathlib import Path

from ..model import Book


def parse_book(path: Path) -> Book:
    raise NotImplementedError("Parser not migrated yet; see docs/ARCHITECTURE.md")
