#!/usr/bin/env python3
"""
Convert a folder of USFM/SFM books into one PDF.

Usage:
    python3 sfm_to_pdf.py INPUT_FOLDER output.pdf     (preface + books, combined, with contents)
    python3 sfm_to_pdf.py input.sfm output.pdf        (a single book, no contents)

Requires:  pip install reportlab pypdf
"""
import math
import os
import re
import sys
import tempfile
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
)

# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------
FIRST_BOOK = 0           # book files are numbered 00 ... 66
LAST_BOOK = 66
START_ON = "even"        # every book starts on an "even", "odd" or "any" page
TOC_TITLE = "Contents"

# A book file is any .sfm/.usfm whose name starts with a two-digit number,
# e.g. "00 ENG[B]LEB2012.sfm", "01 ENG[B]LEB2012.sfm", ...
BOOK_FILE_RE = re.compile(r"^(\d{2})\D.*\.u?sfm$", re.IGNORECASE)

# Files set in ONE column (no footnote column, no verse range in the header):
# file number 00, or any file whose \id is one of these codes.
PREFACE_NUMBERS = {0}
PREFACE_CODES = {"FRT", "INT"}

# Printing order. (USFM book code, name, date). The date is printed as a
# subtitle under the book name and in the contents. A ("SECTION", title, "")
# entry prints a divider page and a heading in the contents.
BOOK_ORDER = [
    ("JOB", "Job", "Unknown"),
    ("GEN", "Genesis", "1445–1405 B.C."),
    ("EXO", "Exodus", "1445–1405 B.C."),
    ("LEV", "Leviticus", "1445–1405 B.C."),
    ("NUM", "Numbers", "1445–1405 B.C."),
    ("DEU", "Deuteronomy", "1445–1405 B.C."),
    ("PSA", "Psalms", "1410–450 B.C."),
    ("JOS", "Joshua", "1405–1385 B.C."),
    ("JDG", "Judges", "ca. 1043 B.C."),
    ("RUT", "Ruth", "ca. 1030–1010 B.C."),
    ("SNG", "Song of Solomon", "971–965 B.C."),
    ("PRO", "Proverbs", "ca. 971–686 B.C."),
    ("ECC", "Ecclesiastes", "940–931 B.C."),
    ("1SA", "1 Samuel", "931–722 B.C."),
    ("2SA", "2 Samuel", "931–722 B.C."),
    ("OBA", "Obadiah", "850–840 B.C."),
    ("JOL", "Joel", "835–796 B.C."),
    ("JON", "Jonah", "ca. 775 B.C."),
    ("AMO", "Amos", "ca. 750 B.C."),
    ("HOS", "Hosea", "750–710 B.C."),
    ("MIC", "Micah", "735–710 B.C."),
    ("ISA", "Isaiah", "700–681 B.C."),
    ("NAM", "Nahum", "ca. 650 B.C."),
    ("ZEP", "Zephaniah", "635–625 B.C."),
    ("HAB", "Habakkuk", "615–605 B.C."),
    ("EZK", "Ezekiel", "590–570 B.C."),
    ("LAM", "Lamentations", "586 B.C."),
    ("JER", "Jeremiah", "586–570 B.C."),
    ("1KI", "1 Kings", "561–538 B.C."),
    ("2KI", "2 Kings", "561–538 B.C."),
    ("DAN", "Daniel", "536–530 B.C."),
    ("HAG", "Haggai", "ca. 520 B.C."),
    ("ZEC", "Zechariah", "480–470 B.C."),
    ("EZR", "Ezra", "457–444 B.C."),
    ("1CH", "1 Chronicles", "450–430 B.C."),
    ("2CH", "2 Chronicles", "450–430 B.C."),
    ("EST", "Esther", "450–331 B.C."),
    ("MAL", "Malachi", "433–424 B.C."),
    ("NEH", "Nehemiah", "424–400 B.C."),
    ("SECTION", "New Testament", ""),
    ("JAS", "James", "A.D. 44–49"),
    ("GAL", "Galatians", "A.D. 49–50"),
    ("MAT", "Matthew", "A.D. 50–60"),
    ("MRK", "Mark", "A.D. 50–60"),
    ("1TH", "1 Thessalonians", "A.D. 51"),
    ("2TH", "2 Thessalonians", "A.D. 51–52"),
    ("1CO", "1 Corinthians", "A.D. 55"),
    ("2CO", "2 Corinthians", "A.D. 55–56"),
    ("ROM", "Romans", "A.D. 56"),
    ("LUK", "Luke", "A.D. 60–61"),
    ("EPH", "Ephesians", "A.D. 60–62"),
    ("PHP", "Philippians", "A.D. 60–62"),
    ("PHM", "Philemon", "A.D. 60–62"),
    ("COL", "Colossians", "A.D. 60–62"),
    ("ACT", "Acts", "A.D. 62"),
    ("1TI", "1 Timothy", "A.D. 62–64"),
    ("TIT", "Titus", "A.D. 62–64"),
    ("1PE", "1 Peter", "A.D. 64–65"),
    ("2TI", "2 Timothy", "A.D. 66–67"),
    ("2PE", "2 Peter", "A.D. 67–68"),
    ("HEB", "Hebrews", "A.D. 67–69"),
    ("JUD", "Jude", "A.D. 68–70"),
    ("JHN", "John", "A.D. 80–90"),
    ("1JN", "1 John", "A.D. 90–95"),
    ("2JN", "2 John", "A.D. 90–95"),
    ("3JN", "3 John", "A.D. 90–95"),
    ("REV", "Revelation", "A.D. 94–96"),
]
BOOK_INFO = {code: (name, date) for code, name, date in BOOK_ORDER if code != "SECTION"}

# Standard book order of files 01-66; used if a file has no recognisable \id.
CANON_CODES = (
    "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO "
    "ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL "
    "MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB "
    "JAS 1PE 2PE 1JN 2JN 3JN JUD REV"
).split()
CODE_ALIASES = {
    "EZE": "EZK", "SOS": "SNG", "SON": "SNG", "JOE": "JOL", "NAH": "NAM",
    "JOH": "JHN", "PHI": "PHP", "MAR": "MRK", "JAM": "JAS", "PSL": "PSA",
}


# --------------------------------------------------------------------------
# USFM cleaning helpers
# --------------------------------------------------------------------------
def footnote_letter(number):
    result = ""
    while number:
        number -= 1
        result = chr(97 + number % 26) + result
        number //= 26
    return result


def strip_usfm_markers(text):
    # Keep text in word attributes and remove the attributes themselves.
    text = re.sub(r"\\w\s+(.*?)\|.*?\\w\*", r"\1", text, flags=re.DOTALL)
    # Remove all remaining USFM character/paragraph markers.
    text = re.sub(r"\\[a-zA-Z]+\d*\*?", "", text)
    return text


def clean_usfm(text):
    # Remove cross-references.
    text = re.sub(r"\\x\s.*?\\x\*", "", text, flags=re.DOTALL)

    # Preserve \add ... \add* as italic text.
    additions = []

    def save_add(match):
        additions.append(match.group(1))
        return f"ADDPLACEHOLDER{len(additions) - 1}END"

    text = re.sub(r"\\add\s+(.*?)\\add\*", save_add, text, flags=re.DOTALL)

    # Keep the displayed word from \w word|attributes\w*.
    text = re.sub(r"\\w\s+(.*?)\|.*?\\w\*", r"\1", text, flags=re.DOTALL)

    text = strip_usfm_markers(text)
    text = text.replace("⸤", "").replace("⸥", "")
    text = " ".join(text.split()).strip()
    text = escape(text)

    for index, addition in enumerate(additions):
        addition = strip_usfm_markers(addition)
        text = text.replace(
            f"ADDPLACEHOLDER{index}END",
            f"<i>{escape(' '.join(addition.split()).strip())}</i>",
        )
    return text


def extract_footnotes(text, note_counter):
    notes = []

    def replace_note(match):
        nonlocal note_counter
        content = match.group(1)

        ref_match = re.search(
            r"\\fr\s*(.*?)(?=\\[a-zA-Z]+\d*\s|\\[a-zA-Z]+\d*\*|\Z)",
            content, flags=re.DOTALL,
        )
        text_match = re.search(
            r"\\ft\s*(.*?)(?=\\[a-zA-Z]+\d*\s|\\[a-zA-Z]+\d*\*|\Z)",
            content, flags=re.DOTALL,
        )
        reference = ref_match.group(1).strip() if ref_match else ""
        note_text = text_match.group(1).strip() if text_match else ""
        note_text = clean_usfm(note_text)
        if not note_text:
            return ""

        note_counter += 1
        label = footnote_letter(note_counter)
        note = f"<b>{label}.</b>"
        if reference:
            note += f" {escape(reference)}"
        note += f" {note_text}"
        notes.append((label, note))
        return f"FOOTNOTEPLACEHOLDER{label}END"

    text = re.sub(r"\\f\s*[+-]?\s*(.*?)\\f\*", replace_note, text, flags=re.DOTALL)
    return text, notes, note_counter


def insert_footnote_markers(text):
    return re.sub(
        r"FOOTNOTEPLACEHOLDER([a-z]+)END",
        lambda m: f'<super rise="3" size="7">[{m.group(1)}]</super>',
        text,
    )


def read_book_title(path):
    """Best available book name found inside the file."""
    found = {}
    with open(path, encoding="utf-8-sig") as file:
        for raw_line in file:
            match = re.match(r"\\(toc[12]|h\d*|mt\d*)\s+(.*)", raw_line.strip())
            if not match:
                continue
            marker = match.group(1)
            key = "mt" if marker.startswith("mt") else "h" if marker.startswith("h") else marker
            text = " ".join(strip_usfm_markers(match.group(2)).split())
            if text and key not in found:
                found[key] = text
    for key in ("toc2", "toc1", "h", "mt"):
        if key in found:
            return found[key]
    return None


def read_book_code(path, number=None):
    """USFM book code (GEN, EXO, ...) from the \\id line, else from the file number."""
    with open(path, encoding="utf-8-sig") as file:
        for raw_line in file:
            match = re.match(r"\\id\s+(\S+)", raw_line.strip())
            if match:
                code = match.group(1).upper()
                code = CODE_ALIASES.get(code, code)
                if code in BOOK_INFO or code in PREFACE_CODES:
                    return code
                break
    if number is not None and 1 <= number <= len(CANON_CODES):
        return CANON_CODES[number - 1]
    return None


# --------------------------------------------------------------------------
# Paragraphs and page template
# --------------------------------------------------------------------------
MARKER_RE = re.compile(r"\[([a-z]+)\]")


class NoteParagraph(Paragraph):
    """A paragraph that carries its notes to the page where each note's
    marker actually lands, even when the paragraph is split across pages."""

    def __init__(self, text, style, notes=None, **kwargs):
        super().__init__(text, style, **kwargs)
        self.notes = list(notes or [])

    def split(self, availWidth, availHeight):
        parts = super().split(availWidth, availHeight)
        if parts and self.notes:
            # Work out which markers ([a], [b], ...) ended up in each piece
            # and give every piece only the notes it references.
            part_labels = []
            for part in parts:
                try:
                    plain = part.getPlainText()
                except Exception:
                    plain = ""
                part_labels.append(set(MARKER_RE.findall(plain)))

            assigned = [[] for _ in parts]
            for note in self.notes:
                label = note[0]
                index = next(
                    (i for i, labels in enumerate(part_labels) if label in labels),
                    0,  # marker not found: fall back to the first piece
                )
                assigned[index].append(note)

            for part, notes in zip(parts, assigned):
                part.notes = notes
        return parts


class BibleDocTemplate(BaseDocTemplate):
    def __init__(self, output_file, page_offset=0, book_name="", single_column=False):
        # page_offset: the number printed on this book's first page is 1 + offset,
        # so page numbers run continuously through the combined PDF.
        self.page_offset = page_offset
        self.book_name = book_name
        self.single_column = single_column
        self.page_notes = []
        self.page_verses = []   # "chapter:verse" labels drawn on the current page
        self.prev_ref = None    # last verse started on any earlier page
        page_width, page_height = A4

        left_margin = 12 * mm
        right_margin = 12 * mm
        top_margin = 15 * mm
        bottom_margin = 15 * mm
        centre_width = 25 * mm
        gap = 4 * mm

        usable_width = page_width - left_margin - right_margin
        text_height = page_height - top_margin - bottom_margin

        if single_column:
            # One full-width frame. Footnotes (if any) are set across the foot
            # of the page, in space reserved only on pages that need it.
            text_column_width = usable_width
            centre_x = left_margin
            overflow_x = left_margin
            frames = [Frame(
                left_margin, bottom_margin, usable_width, text_height,
                leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
                id="single_text",
            )]
            self.right_frame = frames[0]
        else:
            text_column_width = (usable_width - centre_width - 2 * gap) / 2
            left_frame = Frame(
                left_margin, bottom_margin, text_column_width, text_height,
                leftPadding=0, rightPadding=1 * mm, topPadding=0, bottomPadding=0,
                id="left_text",
            )
            centre_x = left_margin + text_column_width + gap
            right_x = centre_x + centre_width + gap
            # The right frame is full height by default. Pages whose footnotes
            # overflow the centre column get it shortened in draw_page_number.
            right_frame = Frame(
                right_x, bottom_margin, text_column_width, text_height,
                leftPadding=1 * mm, rightPadding=0, topPadding=0, bottomPadding=0,
                id="right_text",
            )
            frames = [left_frame, right_frame]
            self.right_frame = right_frame
            overflow_x = right_x

        self.base_right_y = bottom_margin
        self.base_right_h = text_height
        self.reserved = {}   # page -> overflow height reserved (from previous pass)
        self.needed = {}     # page -> overflow height needed (measured this pass)

        super().__init__(
            output_file, pagesize=A4,
            leftMargin=left_margin, rightMargin=right_margin,
            topMargin=top_margin, bottomMargin=bottom_margin,
        )

        self.left_margin = left_margin
        self.right_margin = right_margin
        self.centre_x = centre_x
        self.centre_width = centre_width
        self.centre_top = page_height - top_margin
        self.centre_bottom = bottom_margin
        self.overflow_x = overflow_x
        self.overflow_y = bottom_margin
        self.overflow_width = text_column_width
        self.page_width = page_width
        self.page_height = page_height

        self.note_style = ParagraphStyle(
            "Footnote",
            fontName="Helvetica",
            fontSize=6.5,
            leading=7.4,
            spaceAfter=1.5,
            alignment=0,  # left aligned - never justified/stretched
            splitLongWords=1,
            wordWrap="LTR",
        )
        self.overflow_style = ParagraphStyle(
            "FootnoteOverflow",
            parent=self.note_style,
            fontSize=6.3,
            leading=7.1,
            spaceAfter=1,
        )

        self.addPageTemplates([
            PageTemplate(
                id="BiblePage",
                frames=frames,
                onPage=self.draw_page_number,
            )
        ])

    def afterFlowable(self, flowable):
        notes = getattr(flowable, "notes", None)
        if notes:
            self.page_notes.extend(notes)

    # Called by each <onDraw name="verse" label="2:5"/> marker as its line is
    # drawn, so we know exactly which verses fall on which page.
    def verse_drawn(self, canvas, kind, label):
        if not self.page_verses and self.prev_ref and not self.single_column:
            # If the page does not open with the start of a verse, it opens
            # in the middle of the previous one: that verse is the first.
            frame = getattr(self, "frame", None)
            info = getattr(canvas, "_curr_tx_info", None) or {}
            cur_y = info.get("cur_y")
            at_top = (
                frame is not None
                and getattr(frame, "id", None) == "left_text"
                # Older ReportLab does not report the draw position; assume
                # the verse starts at the top of the column in that case.
                and (cur_y is None or cur_y >= self.centre_top - 20)
            )
            if not at_top:
                self.page_verses.append(self.prev_ref)
        self.page_verses.append(label)
        self.prev_ref = label

    def draw_page_number(self, canvas, doc):
        # Newer ReportLab looks <onDraw> callbacks up with setNamedCB; older
        # versions (e.g. the Debian/Ubuntu package) look for a canvas attribute.
        # Registering both works everywhere.
        if hasattr(canvas, "setNamedCB"):
            canvas.setNamedCB("verse", self.verse_drawn)
        canvas.verse = self.verse_drawn

        # Size the right frame for this page. onPage runs before the frames
        # are reset, so the new geometry takes effect for this page.
        reserve = self.reserved.get(doc.page, 0)
        f = self.right_frame
        f._y1 = self.base_right_y + reserve
        f._height = self.base_right_h - reserve
        if hasattr(f, "_geom"):
            f._geom()

        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawCentredString(
            self.page_width / 2, 9 * mm, str(doc.page + self.page_offset)
        )
        canvas.restoreState()

    def draw_header(self):
        canvas = self.canv
        refs = list(self.page_verses)
        if not refs and self.prev_ref and not self.single_column:
            refs = [self.prev_ref]   # whole page lies inside one verse

        y = self.page_height - 9.5 * mm
        canvas.saveState()
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawCentredString(self.page_width / 2, y, self.book_name)
        if refs:
            canvas.setFont("Helvetica", 8.5)
            # First verse on the page over the left column, last over the right.
            canvas.drawString(self.left_margin, y, refs[0])
            canvas.drawRightString(self.page_width - self.right_margin, y, refs[-1])
        canvas.setLineWidth(0.3)
        canvas.line(
            self.left_margin, y - 2 * mm,
            self.page_width - self.right_margin, y - 2 * mm,
        )
        canvas.restoreState()

    def afterPage(self):
        self.draw_header()
        self.page_verses = []

        if not self.page_notes:
            self.needed[self.page] = 0
            return

        canvas = self.canv
        seen = set()
        notes = []
        for label, note in self.page_notes:
            if label not in seen:
                seen.add(label)
                notes.append((label, note))

        # Always list notes in label order (a, b, ... z, aa, ab, ...), whatever
        # order the paragraphs reported them in.
        notes.sort(key=lambda item: (len(item[0]), item[0]))

        # In single-column mode there is no centre column: every note goes in
        # the space reserved across the foot of the page.
        centre_available = 0 if self.single_column else self.centre_top - self.centre_bottom
        centre_paragraphs = []
        overflow_paragraphs = []
        used_height = 0

        for label, note in notes:
            paragraph = Paragraph(note, self.note_style)
            _, height = paragraph.wrap(self.centre_width, max(centre_available, 1))
            required = height + self.note_style.spaceAfter
            if used_height + required <= centre_available:
                centre_paragraphs.append((paragraph, height))
                used_height += required
            else:
                overflow_paragraphs.append(note)

        # Measure the space the overflow notes need on this page.
        overflow_paras = []
        needed = 0
        for note in overflow_paragraphs:
            p = Paragraph(note, self.overflow_style)
            _, h = p.wrap(self.overflow_width, 10000)
            overflow_paras.append((p, h))
            needed += h + self.overflow_style.spaceAfter
        if overflow_paras:
            needed += 2 * mm
        self.needed[self.page] = needed
        region = self.reserved.get(self.page, needed)

        canvas.saveState()
        canvas.setLineWidth(0.3)
        if not self.single_column:
            canvas.line(
                self.centre_x - 1.5 * mm, self.centre_bottom,
                self.centre_x - 1.5 * mm, self.centre_top,
            )
            canvas.line(
                self.centre_x + self.centre_width + 1.5 * mm, self.centre_bottom,
                self.centre_x + self.centre_width + 1.5 * mm, self.centre_top,
            )

        # Centre notes begin at the top and flow downward. Paragraphs are
        # individually left aligned and wrapped to the narrow column width.
        cursor = self.centre_top
        for paragraph, height in centre_paragraphs:
            cursor -= height
            paragraph.drawOn(canvas, self.centre_x, cursor)
            cursor -= self.note_style.spaceAfter

        # Overflow notes sit at the bottom of the right column (or across the
        # foot of a single-column page), in a region that is only reserved on
        # pages that actually need it.
        if overflow_paras:
            top = self.overflow_y + region
            canvas.line(self.overflow_x, top, self.overflow_x + self.overflow_width, top)
            cursor = top - 2 * mm
            for paragraph, height in overflow_paras:
                cursor -= height
                paragraph.drawOn(canvas, self.overflow_x, cursor)
                cursor -= self.overflow_style.spaceAfter

        canvas.restoreState()
        self.page_notes = []


# --------------------------------------------------------------------------
# One book
# --------------------------------------------------------------------------
def build_story(input_file, subtitle=None):
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "BookTitle", parent=styles["Title"],
        fontSize=18, leading=22, spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "BookSubtitle", parent=styles["BodyText"],
        fontName="Helvetica-Oblique", fontSize=10, leading=13,
        alignment=TA_CENTER, textColor=colors.Color(0.3, 0.3, 0.3),
        spaceAfter=12,
    )
    heading_style = ParagraphStyle(
        "IntroHeading", parent=styles["BodyText"],
        fontName="Helvetica-Bold", fontSize=11, leading=14,
        spaceBefore=8, spaceAfter=4,
    )
    prose_style = ParagraphStyle(
        "Prose", parent=styles["BodyText"],
        fontSize=9, leading=12, spaceAfter=3,
        alignment=TA_JUSTIFY,
        splitLongWords=1,
    )
    poetry_style = ParagraphStyle(
        "Poetry", parent=prose_style,
        leading=10.2, spaceBefore=0, spaceAfter=0.5,
        leftIndent=0,  # no indent, so lines are centred in the column
        alignment=TA_CENTER,
    )

    story = []
    prose = []
    prose_notes = []
    current_chapter = None
    note_counter = 0
    poetry_mode = False
    subtitle_done = subtitle is None

    def flush_prose():
        if prose:
            content = " ".join(prose).strip()
            if content:
                story.append(NoteParagraph(content, prose_style, list(prose_notes)))
            prose.clear()
            prose_notes.clear()

    def add_verse(number, text, poetry=False):
        nonlocal note_counter
        text, notes, note_counter = extract_footnotes(text, note_counter)
        text = insert_footnote_markers(clean_usfm(text))
        if not text:
            return

        reference = f"{current_chapter}:1" if number == "1" and current_chapter else number
        # The invisible <onDraw> tag reports "chapter:verse" to the page when
        # this line is drawn; it is what feeds the running header.
        chapter_label = current_chapter or "0"
        tracker = f'<onDraw name="verse" label="{chapter_label}:{escape(number)}"/>'
        marker = f'<super rise="4" size="7">{escape(reference)}</super>'
        verse_content = f"{tracker}{marker} {text}".strip()

        if poetry:
            flush_prose()
            story.append(NoteParagraph(verse_content, poetry_style, notes))
        else:
            # Keep verses visually continuous in prose, while making each
            # verse independently trackable for page-specific footnotes.
            prose.append(verse_content)
            prose_notes.extend(notes)

    with open(input_file, encoding="utf-8-sig") as file:
        lines = file.readlines()

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        if re.match(r"\\mt\d*\s", line):
            flush_prose()
            title = clean_usfm(line)
            if title:
                story.append(Paragraph(title, title_style))
                if not subtitle_done:
                    story.append(Paragraph(escape(subtitle), subtitle_style))
                    subtitle_done = True
            continue

        chapter = re.match(r"\\c\s+(\d+)", line)
        if chapter:
            flush_prose()
            current_chapter = chapter.group(1)
            poetry_mode = False
            story.append(Spacer(1, 4))
            continue

        if re.match(r"\\s\d*\s", line):
            continue

        if re.match(r"\\(id|ide|h|toc\d*|rem|usfm|sts|cl|cp|ca)\b", line):
            continue

        # Introduction / preface markers.
        if re.match(r"\\imt\d*\s", line):
            flush_prose()
            title = clean_usfm(line)
            if title:
                story.append(Paragraph(title, title_style))
            continue
        if re.match(r"\\(is|ims)\d*\s", line):
            flush_prose()
            heading = clean_usfm(line)
            if heading:
                story.append(Paragraph(heading, heading_style))
            continue
        if re.match(r"\\ie\b", line):
            flush_prose()
            continue
        intro_match = re.match(r"\\(ip|ipi|im|imi|ipq|imq|ipr|ib|iq\d*|ili\d*|iot|io\d*)\b\s*(.*)", line)
        if intro_match:
            flush_prose()
            poetry_mode = False
            line = intro_match.group(2).strip()
            if not line:
                continue

        paragraph_match = re.match(r"\\(p|m|pi\d*|mi|nb)\s*(.*)", line)
        if paragraph_match:
            flush_prose()
            poetry_mode = False
            line = paragraph_match.group(2).strip()
            if not line:
                continue

        poetry_match = re.match(r"\\(q\d*)\s*(.*)", line)
        if poetry_match:
            poetry_mode = True
            line = poetry_match.group(2).strip()
            if not line:
                flush_prose()
                continue

        sd_match = re.match(r"\\sd0\s*(.*)", line)
        if sd_match:
            flush_prose()
            poetry_mode = True
            content, notes, note_counter = extract_footnotes(sd_match.group(1).strip(), note_counter)
            content = insert_footnote_markers(clean_usfm(content))
            if content:
                story.append(NoteParagraph(content, poetry_style, notes))
            continue

        verse = re.match(r"\\v\s+(\d+)\s*(.*)", line)
        if verse:
            number, text = verse.groups()
            add_verse(number, text, poetry=poetry_mode)
            continue

        text, notes, note_counter = extract_footnotes(line, note_counter)
        text = insert_footnote_markers(clean_usfm(text))
        if text:
            if poetry_mode:
                flush_prose()
                story.append(NoteParagraph(text, poetry_style, notes))
            else:
                prose.append(text)
                prose_notes.extend(notes)

    flush_prose()

    if not subtitle_done:
        # The file had no \mt title line: put the subtitle at the top anyway.
        story.insert(0, Paragraph(escape(subtitle), subtitle_style))
    return story


def build_book(input_file, output_file, page_offset=0, book_name="",
               subtitle=None, single_column=False, max_passes=8):
    """Build one book into its own PDF and return (page_count, passes).

    Reserving overflow space changes pagination, which changes which notes
    land on which page. So build repeatedly, growing the per-page reservation
    until every page has enough space. Because every book starts on a fresh
    page, each book converges independently of the others.
    """
    reserved = {}
    attempt = 0
    pages = 0
    for attempt in range(1, max_passes + 1):
        story = build_story(input_file, subtitle)  # rebuilt: ReportLab consumes flowables
        doc = BibleDocTemplate(
            output_file, page_offset=page_offset,
            book_name=book_name, single_column=single_column,
        )
        doc.reserved = dict(reserved)
        doc.build(story)
        pages = doc.page

        stable = True
        for page, need in doc.needed.items():
            if need > reserved.get(page, 0) + 0.01:
                reserved[page] = need  # only ever grows, so it converges
                stable = False
        if stable:
            break
    return pages, attempt


def build_divider(title, output_file):
    """A single page carrying just a section title (e.g. 'New Testament')."""
    page_w, page_h = A4
    c = pdfcanvas.Canvas(output_file, pagesize=A4)
    c.setFont("Helvetica-Bold", 30)
    c.drawCentredString(page_w / 2, page_h / 2, title)
    c.showPage()
    c.save()


# --------------------------------------------------------------------------
# Table of contents
# --------------------------------------------------------------------------
TOC_MARGIN_X = 12 * mm
TOC_MARGIN_TOP = 15 * mm
TOC_MARGIN_BOTTOM = 15 * mm
TOC_GAP = 10 * mm
TOC_ROW_H = 5.4 * mm
TOC_HEADING_H = 16 * mm


def layout_toc(entry_count):
    """Return (page_count, slots); slots[i] = (page, column, row, rows_in_column)."""
    page_h = A4[1]
    full_rows = int((page_h - TOC_MARGIN_TOP - TOC_MARGIN_BOTTOM) // TOC_ROW_H)
    first_rows = int((page_h - TOC_MARGIN_TOP - TOC_MARGIN_BOTTOM - TOC_HEADING_H) // TOC_ROW_H)

    slots = []
    remaining = entry_count
    page = 0
    while remaining > 0 or page == 0:
        rows_cap = first_rows if page == 0 else full_rows
        on_page = min(remaining, 2 * rows_cap)
        # Balance the two columns when the page is not full.
        rows = rows_cap if on_page == 2 * rows_cap else max(1, math.ceil(on_page / 2))
        for j in range(on_page):
            slots.append((page, j // rows, j % rows, rows))
        remaining -= on_page
        page += 1
    return page, slots


def build_toc(entries, output_file):
    """entries: list of dicts with title, date, start, kind ('section' or other).
    Returns link rectangles: [(toc_page_index, (x1, y1, x2, y2), entry_index), ...]"""
    page_w, page_h = A4
    col_w = (page_w - 2 * TOC_MARGIN_X - TOC_GAP) / 2
    _, slots = layout_toc(len(entries))

    c = pdfcanvas.Canvas(output_file, pagesize=A4)
    links = []
    current_page = 0

    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(page_w / 2, page_h - TOC_MARGIN_TOP - 6 * mm, TOC_TITLE)

    for index, (entry, (page, col, row, _rows)) in enumerate(zip(entries, slots)):
        while current_page < page:
            c.showPage()
            current_page += 1

        x = TOC_MARGIN_X + col * (col_w + TOC_GAP)
        y_top = page_h - TOC_MARGIN_TOP - (TOC_HEADING_H if page == 0 else 0) - row * TOC_ROW_H
        baseline = y_top - TOC_ROW_H + 1.6 * mm

        is_section = entry["kind"] == "section"
        font_name = "Helvetica-Bold" if is_section else "Helvetica"
        font_size = 10.5 if is_section else 9.5
        date_font, date_size = "Helvetica-Oblique", 7
        number = str(entry["start"])
        number_w = c.stringWidth(number, "Helvetica", 9.5)
        date = entry.get("date") or ""
        date_w = c.stringWidth(date, date_font, date_size) if date else 0

        max_title_w = col_w - number_w - 8 * mm - (date_w + 2 * mm if date else 0)
        shown = entry["title"]
        while c.stringWidth(shown, font_name, font_size) > max_title_w and len(shown) > 1:
            shown = shown[:-1]
        if shown != entry["title"]:
            shown = shown.rstrip() + "..."

        c.setFont(font_name, font_size)
        c.drawString(x, baseline, shown)
        text_end = x + c.stringWidth(shown, font_name, font_size)

        if date:
            c.saveState()
            c.setFillGray(0.35)
            c.setFont(date_font, date_size)
            c.drawString(text_end + 2 * mm, baseline, date)
            c.restoreState()
            text_end += 2 * mm + date_w

        c.setFont("Helvetica", 9.5)
        c.drawRightString(x + col_w, baseline, number)

        # Dotted leader between title/date and page number.
        leader_start = text_end + 2 * mm
        leader_end = x + col_w - number_w - 2 * mm
        if leader_end - leader_start > 3 * mm:
            c.saveState()
            c.setLineWidth(0.5)
            c.setLineCap(1)
            c.setDash(0.1, 1.6)
            c.line(leader_start, baseline + 0.6, leader_end, baseline + 0.6)
            c.restoreState()

        links.append((page, (x, y_top - TOC_ROW_H, x + col_w, y_top), index))

    c.showPage()
    c.save()
    return links


# --------------------------------------------------------------------------
# Whole collection
# --------------------------------------------------------------------------
def find_books(directory):
    found = {}
    for name in sorted(os.listdir(directory)):
        match = BOOK_FILE_RE.match(name)
        if not match:
            continue
        number = int(match.group(1))
        if not FIRST_BOOK <= number <= LAST_BOOK:
            continue
        if number in found:
            print(f"Warning: more than one file for book {number:02d}; "
                  f"using {os.path.basename(found[number])}, ignoring {name}")
            continue
        found[number] = os.path.join(directory, name)

    if not found:
        sys.exit(f"No book files (names starting with two digits, ending .sfm) found in {directory}")

    missing = [f"{n:02d}" for n in range(FIRST_BOOK, LAST_BOOK + 1) if n not in found]
    if missing:
        print("Warning: no file found for book(s): " + ", ".join(missing))
    return sorted(found.items())


def plan_units(books):
    """Turn the numbered files into the printing order.

    Returns a list of dicts: kind ('preface', 'section' or 'book'), title,
    date, path (None for sections)."""
    by_code = {}
    preface_files = []
    for number, path in books:
        code = read_book_code(path, number)
        if number in PREFACE_NUMBERS or code in PREFACE_CODES:
            preface_files.append((number, path))
        elif code is None:
            print(f"Warning: cannot tell which book file {os.path.basename(path)} is; skipping it")
        elif code in by_code:
            print(f"Warning: {code} appears twice; ignoring {os.path.basename(path)}")
        else:
            by_code[code] = path

    units = []
    for number, path in preface_files:
        title = read_book_title(path) or "Preface"
        units.append({"kind": "preface", "title": title, "date": "", "path": path})

    for code, name, date in BOOK_ORDER:
        if code == "SECTION":
            units.append({"kind": "section", "title": name, "date": "", "path": None})
        elif code in by_code:
            units.append({"kind": "book", "title": name, "date": date, "path": by_code.pop(code)})
        else:
            print(f"Warning: no file for {name} ({code})")

    for code, path in by_code.items():   # books not in BOOK_ORDER go last
        print(f"Note: {code} is not in BOOK_ORDER; adding it at the end")
        title = read_book_title(path) or code
        units.append({"kind": "book", "title": title, "date": "", "path": path})
    return units


def align_start(page):
    """First page number >= page that satisfies START_ON."""
    if START_ON == "even" and page % 2 == 1:
        return page + 1
    if START_ON == "odd" and page % 2 == 0:
        return page + 1
    return page


def convert_collection(books, output_file):
    try:
        from pypdf import PdfReader, PdfWriter
        from pypdf.annotations import Link
    except ImportError:
        sys.exit("This needs the pypdf package:  pip install pypdf")

    units = plan_units(books)
    toc_pages, _ = layout_toc(len(units))

    with tempfile.TemporaryDirectory() as tmp:
        next_page = toc_pages + 1
        for i, unit in enumerate(units):
            pdf_path = os.path.join(tmp, f"unit_{i:03d}.pdf")
            if unit["kind"] == "section":
                start = next_page          # divider goes wherever the last book ended
                build_divider(unit["title"], pdf_path)
                count, passes = 1, 1
            else:
                start = align_start(next_page)
                count, passes = build_book(
                    unit["path"], pdf_path, page_offset=start - 1,
                    book_name=unit["title"],
                    subtitle=unit["date"] or None,
                    single_column=(unit["kind"] == "preface"),
                )
            unit.update(start=start, count=count, pdf=pdf_path)
            next_page = start + count
            print(f"{unit['title']}: pages {start}-{start + count - 1} "
                  f"({passes} pass{'es' if passes > 1 else ''})")

        toc_path = os.path.join(tmp, "toc.pdf")
        links = build_toc(units, toc_path)

        writer = PdfWriter()
        for page in PdfReader(toc_path).pages:
            writer.add_page(page)
        writer.add_outline_item(title=TOC_TITLE, page_number=0)

        for unit in units:
            # Blank pages (no number printed) so the unit starts on its page.
            while len(writer.pages) < unit["start"] - 1:
                writer.add_blank_page(width=A4[0], height=A4[1])
            first_index = len(writer.pages)
            for page in PdfReader(unit["pdf"]).pages:
                writer.add_page(page)
            writer.add_outline_item(title=unit["title"], page_number=first_index)

        # Make each contents entry a clickable link to its book.
        for toc_page, rect, entry_index in links:
            writer.add_annotation(
                page_number=toc_page,
                annotation=Link(rect=rect, target_page_index=units[entry_index]["start"] - 1),
            )

        with open(output_file, "wb") as out:
            writer.write(out)

    print(f"Created: {output_file} ({len(writer.pages)} pages)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 sfm_to_pdf.py input_folder output.pdf\n"
              "       python3 sfm_to_pdf.py input.sfm output.pdf")
        sys.exit(1)

    source, target = sys.argv[1], sys.argv[2]
    if os.path.isdir(source):
        convert_collection(find_books(source), target)
    else:
        code = read_book_code(source)
        info = BOOK_INFO.get(code)
        name = info[0] if info else (read_book_title(source) or os.path.basename(source))
        pages, passes = build_book(
            source, target, book_name=name,
            subtitle=info[1] if info else None,
            single_column=(code in PREFACE_CODES),
        )
        print(f"Created: {target} ({pages} pages, {passes} pass{'es' if passes > 1 else ''})")