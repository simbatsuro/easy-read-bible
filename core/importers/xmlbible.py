"""XML Bible importers -> model.Book.

Supported (detected automatically):
  * Zefania XML and look-alikes:  <XMLBIBLE><BIBLEBOOK bnumber bname><CHAPTER cnumber><VERS vnumber>
  * OpenSong / Beblia / other simple layouts: <bible><b n=..><c n=..><v n=..> (any
    book/chapter/verse element names and attributes are tried)
  * OSIS (container or milestone verses, notes, poetry lines, headings)

Output uses the same inline markup as the USFM parser:
  <i>..</i> italics, [[fn:a]] footnote markers, \\n between poetry lines.
"""
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from ..codes import ALL_CODES, CANON_CODES, code_from_name, code_from_osis
from ..model import Book, Note, Verse
from ..parser.usfm import footnote_letter

LB = "\x03"          # temporary line-break marker


@dataclass
class XmlResult:
    fmt: str
    books: List[Book] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    biblename: Optional[str] = None       # e.g. "ENGLISHK21" / OSIS work id
    title: Optional[str] = None
    has_paragraphs: bool = False          # False: the file says nothing about paragraphs


def local(tag) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def smarten(text: str) -> str:
    """Typographic clean-up for old plain-text Bibles: `quote' and -- ."""
    text = text.replace("`", "‘").replace("'", "’").replace("--", "—")
    return text


def _finish(raw: str) -> str:
    """Balance <i> tags, collapse whitespace, turn line-break markers into \\n."""
    out, depth = [], 0
    for token in re.split(r"(</?i>)", raw):
        if token == "<i>":
            depth += 1
            out.append(token)
        elif token == "</i>":
            if depth:
                depth -= 1
                out.append(token)
        else:
            out.append(token)
    out.append("</i>" * depth)
    text = "".join(out)
    text = re.sub(r"<i>(\s*)</i>", r"\1", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r" ?" + LB + r" ?", "\n", text)
    return text.strip("\n ")


def _lower_attrs(e):
    return {k.rsplit("}", 1)[-1].lower(): v for k, v in e.attrib.items()}


# ------------------------------------------------------------------ generic (Zefania etc.)
BOOK_TAGS = {"book", "b", "biblebook"}
CHAPTER_TAGS = {"chapter", "c"}
VERSE_TAGS = {"verse", "v", "vers"}
ITALIC_TAGS = {"i", "em", "add", "transchange", "it", "emphasis"}
NOTE_TAGS = {"note", "footnote", "fn"}
SKIP_TAGS = {"xref", "crossref"}
HEADING_TAGS = {"caption", "title", "heading"}


def _render(elem, notes, counter, ref, in_note=False) -> str:
    """Element -> inline markup, collecting footnotes into `notes`."""
    out = [elem.text or ""]
    for child in elem:
        tag = local(child.tag).lower()
        if tag in SKIP_TAGS:
            pass
        elif tag in NOTE_TAGS:
            if not in_note:
                inner = _finish(_render(child, None, counter, ref, True))
                if inner:
                    counter[0] += 1
                    label = footnote_letter(counter[0])
                    notes.append(Note(label=label, reference=ref, text=inner))
                    out.append(f"[[fn:{label}]]")
        elif tag in ITALIC_TAGS or (tag == "style" and "italic" in (child.get("css") or "").lower()):
            out.append("<i>" + _render(child, notes, counter, ref, in_note) + "</i>")
        elif tag == "br":
            out.append(" ")
        else:
            out.append(_render(child, notes, counter, ref, in_note))
        out.append(child.tail or "")
    return "".join(out)


def _first(attrs, keys):
    for k in keys:
        if attrs.get(k) not in (None, ""):
            return attrs[k]
    return None


def _book_code(attrs, position, total, warnings):
    """Work out the USFM code of a <book> element from whatever attributes it has."""
    for key in ("code", "osisid", "id", "bsname"):
        v = attrs.get(key)
        if v and not v.isdigit():
            code = code_from_osis(v) or code_from_name(v)
            if code:
                return code
    named = None
    for key in ("bname", "name", "n", "title"):
        v = attrs.get(key)
        if v and not v.isdigit():
            named = code_from_name(v)
            if named:
                break
    number = _first(attrs, ("bnumber", "number", "num", "n", "id"))
    numbered = None
    if number and number.isdigit() and 1 <= int(number) <= len(CANON_CODES):
        numbered = CANON_CODES[int(number) - 1]
    if named and numbered and named != numbered:
        warnings.append(f"book {number} is named '{attrs.get('bname') or attrs.get('name')}' "
                        f"(using the name: {named}, not number {numbered})")
    if named or numbered:
        return named or numbered
    if total == len(CANON_CODES) and position < total:      # 66 books, no usable ids: file order
        return CANON_CODES[position]
    return None


def _parse_generic(root) -> XmlResult:
    result = XmlResult(fmt="generic", biblename=_first(_lower_attrs(root), ("biblename", "translation", "name")))

    def find_books(e):
        if local(e.tag).lower() in BOOK_TAGS:
            yield e
            return
        for c in e:
            yield from find_books(c)

    book_elems = list(find_books(root))
    for position, belem in enumerate(book_elems):
        battrs = _lower_attrs(belem)
        code = _book_code(battrs, position, len(book_elems), result.warnings)
        if not code:
            result.warnings.append(
                f"skipped a book it could not identify: {dict(belem.attrib)}")
            continue
        book = Book(code=code)
        counter = [0]
        chapters = [c for c in belem.iter() if local(c.tag).lower() in CHAPTER_TAGS]
        for ci, celem in enumerate(chapters, start=1):
            cnum = _first(_lower_attrs(celem), ("cnumber", "number", "num", "n", "id"))
            chapter = int(cnum) if cnum and cnum.isdigit() else ci
            heading = None
            vi = 0
            for child in celem.iter():
                tag = local(child.tag).lower()
                if tag in HEADING_TAGS and child is not celem:
                    text = _finish(_render(child, None, counter, "", True))
                    if text:
                        heading = (heading + " " + text) if heading else text
                    continue
                if tag not in VERSE_TAGS:
                    continue
                vi += 1
                vnum = _first(_lower_attrs(child), ("vnumber", "number", "num", "n", "id"))
                label = vnum if vnum else str(vi)
                m = re.match(r"\d+", label)
                number = int(m.group()) if m else vi
                notes: List[Note] = []
                text = _finish(_render(child, notes, counter, f"{chapter}:{number}"))
                if not text:
                    continue
                book.verses.append(Verse(chapter=chapter, number=number, label=label, text=text,
                                         notes=notes, para_start=(vi == 1), heading=heading))
                heading = None
        if book.verses:
            result.books.append(book)
        else:
            result.warnings.append(f"{code}: no verses found")
    return result


# ------------------------------------------------------------------ OSIS
def _walk(elem):
    yield "start", elem
    if elem.text:
        yield "text", elem.text
    for child in elem:
        yield from _walk(child)
        if child.tail:
            yield "text", child.tail
    yield "end", elem


class _OsisReader:
    def __init__(self, result: XmlResult):
        self.result = result
        self.book = None
        self.verse = None
        self.vbuf, self.nbuf, self.hbuf = [], None, None
        self.skip = 0
        self.note_depth = 0
        self.heading = None
        self.para_next = True
        self.in_lg = 0
        self.chapter = 0
        self.counter = 0
        self.flags = []

    # ---- buffers
    def emit(self, s):
        if self.skip:
            return
        if self.nbuf is not None:
            self.nbuf.append(s)
        elif self.hbuf is not None:
            self.hbuf.append(s)
        elif self.verse is not None:
            self.vbuf.append(s)

    def close_verse(self):
        if self.verse is not None:
            self.verse.text = _finish("".join(self.vbuf))
            self.verse = None
        self.vbuf = []

    def start_book(self, code):
        self.close_verse()
        self.book = None
        if not code:
            self.result.warnings.append("skipped an OSIS book it could not identify")
            return
        self.book = Book(code=code)
        self.result.books.append(self.book)
        self.counter, self.chapter, self.para_next, self.heading = 0, 0, True, None

    def open_verse(self, label):
        self.close_verse()
        m = re.match(r"\d+", label or "")
        if self.book is None or not m:
            return
        self.verse = Verse(chapter=self.chapter, number=int(m.group()), label=label,
                           poetry=self.in_lg > 0, para_start=self.para_next, heading=self.heading)
        self.para_next, self.heading = False, None
        self.book.verses.append(self.verse)

    # ---- events
    def start(self, tag, e):
        flag = ""
        a = e.attrib
        if tag == "div" and a.get("type") == "book":
            self.start_book(code_from_osis(a.get("osisID", "")))
        elif tag == "chapter":
            ident = a.get("osisID") or a.get("sID") or ""
            tail = ident.split(".")[-1]
            if tail.isdigit():
                self.chapter = int(tail)
            self.para_next = True
        elif tag == "verse":
            if a.get("eID"):
                self.close_verse()
            else:
                ident = (a.get("osisID") or a.get("sID") or "").split()
                parts = ident[0].split("-")[0].split(".") if ident else []
                if len(parts) >= 3 and parts[-2].isdigit():
                    self.chapter = int(parts[-2])
                label = parts[-1] if len(parts) >= 3 else a.get("n", "")
                self.open_verse(label)
                if not a.get("sID"):
                    flag = "v"                              # container verse
        elif tag == "title":
            if a.get("type") == "main":
                self.skip += 1
                flag = "s"
            else:
                self.hbuf = []
                flag = "t"
        elif tag == "note":
            if a.get("type") in ("crossReference", "x-cross-ref"):
                self.skip += 1
                flag = "s"
            elif self.verse is not None:
                self.note_depth += 1
                if self.note_depth == 1:
                    self.nbuf = []
                flag = "n"
            else:
                self.skip += 1
                flag = "s"
        elif tag in ("rdg", "rdgGrp", "figure", "index"):
            self.skip += 1
            flag = "s"
        elif tag == "lg":
            self.in_lg += 1
            self.para_next = True
            flag = "g"
        elif tag == "l":
            if self.verse is not None:
                self.verse.poetry = True
                if self.vbuf:
                    self.emit(LB)
        elif tag == "p":
            self.para_next = True
        elif tag == "transChange" or (tag == "hi" and a.get("type") in ("italic", "emphasis")) or tag == "i":
            self.emit("<i>")
            flag = "i"
        elif tag == "q" and a.get("marker"):
            self.emit(a["marker"])
        self.flags.append(flag)

    def end(self, tag, e):
        flag = self.flags.pop()
        if flag == "i":
            self.emit("</i>")
        elif flag == "v":
            self.close_verse()
        elif flag == "s":
            self.skip -= 1
        elif flag == "g":
            self.in_lg -= 1
        elif flag == "t":
            text = _finish("".join(self.hbuf or []))
            self.hbuf = None
            if text:
                self.heading = (self.heading + " " + text) if self.heading else text
        elif flag == "n":
            self.note_depth -= 1
            if self.note_depth == 0:
                text = _finish("".join(self.nbuf or []))
                self.nbuf = None
                if text and self.verse is not None:
                    self.counter += 1
                    label = footnote_letter(self.counter)
                    self.verse.notes.append(Note(label=label, text=text,
                                                 reference=f"{self.chapter}:{self.verse.number}"))
                    self.vbuf.append(f"[[fn:{label}]]")

    def run(self, root):
        for kind, item in _walk(root):
            if kind == "text":
                self.emit(item)
            elif kind == "start":
                self.start(local(item.tag), item)
            else:
                self.end(local(item.tag), item)
        self.close_verse()


def _parse_osis(root) -> XmlResult:
    result = XmlResult(fmt="osis", has_paragraphs=True)
    for e in root.iter():
        tag = local(e.tag)
        if tag == "osisText":
            result.biblename = e.get("osisIDWork")
        elif tag == "title" and result.title is None and e.text and e.text.strip():
            result.title = e.text.strip()
            break
        elif tag == "div":
            break
    _OsisReader(result).run(root)
    result.books = [b for b in result.books if b.verses]
    return result


# ------------------------------------------------------------------ entry point
def load_xml(path) -> XmlResult:
    path = Path(path)
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as error:
        raise ValueError(f"{path.name} is not well-formed XML: {error}") from error
    kind = local(root.tag).lower()
    result = _parse_osis(root) if kind == "osis" else _parse_generic(root)
    if not result.books:
        raise ValueError(
            f"{path.name}: no Bible books found (root element <{local(root.tag)}>). "
            "Supported: Zefania/simple book-chapter-verse XML and OSIS. "
            "Run `python -m core.inspect_xml FILE` or send me the first lines of the file.")
    if result.biblename is None:
        result.biblename = _first(_lower_attrs(root), ("biblename", "translation", "name", "osisidwork"))
    return result
