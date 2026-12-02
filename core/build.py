"""Assemble an Edition from source/usfm + data/*.yaml and write build/edition.json.

STUB. Intended flow:
  1. parse every file in source/usfm with core.parser
  2. order and name the books using data/book_order.yaml
  3. attach dates and notes from data/dating_notes.yaml
  4. add front matter from data/front_matter/
  5. write build/edition.json (and build/edition.sqlite for the apps)
"""
from pathlib import Path

from .model import Edition


def build_edition(source: Path, data: Path) -> Edition:
    raise NotImplementedError("Edition builder not written yet; see docs/ARCHITECTURE.md")
