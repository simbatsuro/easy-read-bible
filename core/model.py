"""Format-neutral data model every renderer reads."""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Note:
    label: str            # "a", "b", ...
    reference: str        # "1:3"
    html: str             # note text, with <i> for italics


@dataclass
class Verse:
    chapter: int
    number: int
    html: str                                   # text with inline <i>, note markers
    notes: List[Note] = field(default_factory=list)
    poetry: bool = False                        # set as verse lines, not prose


@dataclass
class Book:
    code: str                                   # "GEN"
    name: str                                   # "Genesis"
    verses: List[Verse] = field(default_factory=list)
    scholarly_date: Optional[str] = None
    traditional_date: Optional[str] = None
    dating_note: Optional[str] = None
    earliest_manuscript: Optional[str] = None
    single_column: bool = False                 # preface-style front matter


@dataclass
class Edition:
    title: str
    books: List[Book] = field(default_factory=list)   # already in print order
    periods: List[str] = field(default_factory=list)
