"""Format-neutral data model every renderer and app reads."""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Note:
    label: str            # "a", "b", ... (restarts in each book)
    reference: str        # "1:3"
    text: str             # note text; <i>…</i> marks italics


@dataclass
class Verse:
    chapter: int          # 0 for front matter
    number: int           # first verse number (3 for "3-4")
    label: str            # as printed: "3-4", "12"; "" for front-matter paragraphs
    text: str = ""        # inline markup: <i>…</i>, [[fn:a]] note markers, \n between poetry lines
    notes: List[Note] = field(default_factory=list)
    poetry: bool = False
    para_start: bool = False
    heading: Optional[str] = None               # section heading shown above this verse

    @property
    def plain(self) -> str:
        """Searchable text: no markup, no note markers."""
        import re
        t = re.sub(r"\[\[fn:[a-z]+\]\]", "", self.text)
        t = t.replace("<i>", "").replace("</i>", "").replace("\n", " ")
        return " ".join(t.split())


@dataclass
class Book:
    code: str                                   # "GEN"
    name: str = ""                              # "Genesis"
    verses: List[Verse] = field(default_factory=list)
    kind: str = "book"                          # "book" | "preface"
    period: Optional[str] = None
    scholarly_date: Optional[str] = None
    traditional_date: Optional[str] = None
    dating_summary: Optional[str] = None
    dating_note: Optional[str] = None
    earliest_manuscript: Optional[str] = None

    @property
    def chapter_count(self) -> int:
        return max((v.chapter for v in self.verses), default=0)


@dataclass
class Edition:
    id: str                                     # "leb"
    abbreviation: str                           # "LEB"
    name: str                                   # "Lexham English Bible"
    copyright: str = ""
    language: str = "en"
    books: List[Book] = field(default_factory=list)   # already in print order
