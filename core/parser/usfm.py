"""USFM -> model.Book. Structure only: no fonts, no page logic.

Inline markup in Verse.text:
    <i>...</i>     added/italic words (\\add, \\it)
    [[fn:a]]       footnote marker (the note itself is in Verse.notes)
    \\n            line break between poetry lines
Handles \\f ... \\f* and \\ef ... \\ef* notes, including \\fq and \\xt inside them.
"""
import re
from pathlib import Path

from ..codes import PREFACE_CODES, read_book_code
from ..model import Book, Note, Verse

NOTE_RE = re.compile(r"\\(e?f)\s+(.*?)\\\1\*", re.DOTALL)
IT_OPEN, IT_CLOSE = "\x01", "\x02"          # temporary italic markers
SKIP_RE = re.compile(r"\\(id|ide|h|toc\d*|rem|usfm|sts|cl|cp|ca|mt\d*|imt\d*|b|ie|sd\d*|r|mr|ms\d*)\b")
INTRO_PARA_RE = re.compile(r"\\(ip|ipi|im|imi|ipq|imq|ipr|iq\d*|ili\d*|iot|io\d*)\b\s*(.*)", re.DOTALL)


def footnote_letter(number: int) -> str:
    result = ""
    while number:
        number -= 1
        result = chr(97 + number % 26) + result
        number //= 26
    return result


def _strip_markers(text: str) -> str:
    text = re.sub(r"\\w\s+(.*?)\|.*?\\w\*", r"\1", text, flags=re.DOTALL)
    return re.sub(r"\\[a-zA-Z]+\d*\*?", "", text)


def clean_inline(text: str) -> str:
    """USFM inline text -> text with <i> italics (no footnotes handled here)."""
    text = re.sub(r"\\x\s.*?\\x\*", "", text, flags=re.DOTALL)          # cross-references
    text = re.sub(
        r"\\(add|it)\s+(.*?)\\\1\*",
        lambda m: IT_OPEN + _strip_markers(m.group(2)).strip() + IT_CLOSE,
        text, flags=re.DOTALL,
    )
    text = _strip_markers(text)
    text = text.replace("⸤", "").replace("⸥", "").replace("\ufeff", "")
    text = " ".join(text.split())
    return text.replace(IT_OPEN, "<i>").replace(IT_CLOSE, "</i>")


def extract_notes(text: str, counter: int):
    """Replace each note with a [[fn:x]] marker; return (text, [Note], counter)."""
    notes = []

    def replace(match):
        nonlocal counter
        content = match.group(2).replace("\ufeff", "").strip()
        content = re.sub(r"^[+\-?]\s*", "", content)                    # caller
        reference = ""
        ref = re.match(r"\\fr\s*(.*?)(?=\\[a-zA-Z]+\d*\*?(?:\s|$)|\Z)", content, flags=re.DOTALL)
        if ref:
            reference = " ".join(ref.group(1).split())
            content = content[ref.end():]
        content = re.sub(                                                # quoted text -> italic
            r"\\(?:fq|fqa|fk)\s+(.*?)(?=\\ft\b|\\fr\b|\Z)",
            lambda m: f"{IT_OPEN}{m.group(1).strip()}{IT_CLOSE} ", content, flags=re.DOTALL,
        )
        note_text = clean_inline(content)
        note_text = re.sub(r"^\*+\s*", "", note_text)
        note_text = re.sub(r"\s+([;,.:])", r"\1", note_text).strip()
        if not note_text:
            return ""
        counter += 1
        label = footnote_letter(counter)
        notes.append(Note(label=label, reference=reference, text=note_text))
        return f"[[fn:{label}]]"

    return NOTE_RE.sub(replace, text), notes, counter


def parse_book(path, code=None, intro=None) -> Book:
    path = Path(path)
    code = code or read_book_code(path) or path.stem
    intro = (code in PREFACE_CODES) if intro is None else intro
    book = Book(code=code, kind="preface" if intro else "book")

    chapter = 0
    counter = 0
    poetry = False
    para_next = True
    heading = None
    current = None

    def add_text(raw, line_break=False):
        nonlocal counter
        if current is None or not raw.strip():
            return
        raw, notes, counter = extract_notes(raw, counter)
        text = clean_inline(raw)
        if not text:
            return
        sep = "" if not current.text else ("\n" if line_break else " ")
        current.text += sep + text
        for note in notes:
            note.reference = note.reference or f"{current.chapter}:{current.number}"
        current.notes.extend(notes)

    def start_verse(label, number, body):
        nonlocal current, para_next, heading
        current = Verse(chapter=chapter, number=number, label=label,
                        poetry=poetry, para_start=para_next, heading=heading)
        para_next, heading = False, None
        book.verses.append(current)
        add_text(body)

    lines = path.read_text(encoding="utf-8-sig").splitlines()
    for raw in lines:
        line = raw.strip()
        if not line or SKIP_RE.match(line):
            continue

        match = re.match(r"\\c\s+(\d+)", line)
        if match:
            chapter, poetry, para_next, current = int(match.group(1)), False, True, None
            continue

        match = re.match(r"\\(?:s\d*|is\d*|ims\d*)\s+(.*)", line)       # section headings
        if match:
            heading = clean_inline(extract_notes(match.group(1), 0)[0]) or None
            para_next = True
            continue

        if intro:                                                        # front matter
            match = INTRO_PARA_RE.match(line) or re.match(r"\\(p|m)\b\s*(.*)", line)
            if match:
                body = match.group(2)
                current = Verse(chapter=0, number=len(book.verses) + 1, label="",
                                para_start=True, heading=heading)
                heading = None
                book.verses.append(current)
                add_text(body)
            else:
                add_text(line)
            continue

        line_break = False
        match = re.match(r"\\(p|m|pi\d*|mi|nb)\b\s*(.*)", line)
        if match:
            para_next, poetry, line = True, False, match.group(2).strip()
        else:
            match = re.match(r"\\(q\d*)\b\s*(.*)", line)
            if match:
                poetry, line_break, line = True, True, match.group(2).strip()

        for part in re.split(r"(?=\\v\s+\d)", line):
            part = part.strip()
            if not part:
                continue
            verse = re.match(r"\\v\s+(\d+(?:[-–]\d+)?[a-z]?)\s*(.*)", part, flags=re.DOTALL)
            if verse:
                label = verse.group(1)
                start_verse(label, int(re.match(r"\d+", label).group()), verse.group(2))
            else:
                add_text(part, line_break)
                line_break = False
    return book
