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
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
)

# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------
FIRST_BOOK = 0           # book files are numbered 00 ... 66
LAST_BOOK = 66
START_ON = "even"        # every book starts on an "even", "odd" or "any" page
TOC_TITLE = "Contents"
DOCUMENT_TITLE = "Easy Read Bible"   # shown in the PDF reader's title bar

# A book file is any .sfm/.usfm whose name starts with a two-digit number,
# e.g. "00 ENG[B]LEB2012.sfm", "01 ENG[B]LEB2012.sfm", ...
BOOK_FILE_RE = re.compile(r"^(\d{2})\D.*\.u?sfm$", re.IGNORECASE)

# Files set in ONE column (no footnote column, no verse range in the header):
# file number 00, or any file whose \id is one of these codes.
PREFACE_NUMBERS = {0}
PREFACE_CODES = {"FRT", "INT"}

# Printing order: the chronological order of composition used in the Wikipedia
# article "Dating the Bible" (earliest layer first). Each entry is
#   (USFM book code, name, scholarly date, traditional date)
# The scholarly date is the subtitle under the book name; the traditional date
# is shown on the book's first page as the counter-argument. A
# ("PERIOD", heading, "", "") entry adds a heading to the contents (no page).
SHOW_PERIOD_HEADINGS = True
BOOK_ORDER = [
    ("PERIOD", "Monarchic period (1000–587 BCE)", "", ""),
    ("AMO", "Amos", "late 8th–early 7th c. BCE", "ca. 750 B.C."),
    ("ISA", "Isaiah", "8th–5th c. BCE", "700–681 B.C."),
    ("HOS", "Hosea", "late 8th–early 7th c. BCE", "750–710 B.C."),
    ("MIC", "Micah", "late 8th–early 7th c. BCE", "735–710 B.C."),
    ("NAM", "Nahum", "7th c. BCE", "ca. 650 B.C."),
    ("ZEP", "Zephaniah", "7th c. BCE", "635–625 B.C."),
    ("HAB", "Habakkuk", "7th c. BCE", "615–605 B.C."),
    ("JOS", "Joshua", "7th–6th c. BCE", "1405–1385 B.C."),
    ("JDG", "Judges", "7th–6th c. BCE", "ca. 1043 B.C."),
    ("1SA", "1 Samuel", "7th–6th c. BCE", "931–722 B.C."),
    ("2SA", "2 Samuel", "7th–6th c. BCE", "931–722 B.C."),
    ("1KI", "1 Kings", "7th–6th c. BCE", "561–538 B.C."),
    ("2KI", "2 Kings", "7th–6th c. BCE", "561–538 B.C."),
    ("DEU", "Deuteronomy", "7th–5th c. BCE", "1445–1405 B.C."),
    ("PERIOD", "Exilic period (586–539 BCE)", "", ""),
    ("OBA", "Obadiah", "c. 586 BCE", "850–840 B.C."),
    ("LAM", "Lamentations", "after 586 BCE", "586 B.C."),
    ("JER", "Jeremiah", "late 7th–early 6th c. BCE", "586–570 B.C."),
    ("EZK", "Ezekiel", "592–571 BCE", "590–570 B.C."),
    ("PERIOD", "Post-exilic, Persian period (538–332 BCE)", "", ""),
    ("GEN", "Genesis", "post-exilic; by c. 250 BCE", "1445–1405 B.C."),
    ("EXO", "Exodus", "post-exilic; by c. 250 BCE", "1445–1405 B.C."),
    ("LEV", "Leviticus", "exilic/post-exilic", "1445–1405 B.C."),
    ("NUM", "Numbers", "post-exilic; by c. 250 BCE", "1445–1405 B.C."),
    ("HAG", "Haggai", "520 BCE", "ca. 520 B.C."),
    ("ZEC", "Zechariah", "late 6th–3rd c. BCE", "480–470 B.C."),
    ("MAL", "Malachi", "5th c. BCE", "433–424 B.C."),
    ("JOL", "Joel", "450–350 BCE", "835–796 B.C."),
    ("1CH", "1 Chronicles", "350–300 BCE", "450–430 B.C."),
    ("2CH", "2 Chronicles", "350–300 BCE", "450–430 B.C."),
    ("EZR", "Ezra", "5th–3rd c. BCE", "457–444 B.C."),
    ("NEH", "Nehemiah", "5th–3rd c. BCE", "424–400 B.C."),
    ("RUT", "Ruth", "Persian period", "ca. 1030–1010 B.C."),
    ("PERIOD", "Post-exilic, Hellenistic period (331–164 BCE)", "", ""),
    ("JOB", "Job", "6th–4th c. BCE", "Unknown"),
    ("ECC", "Ecclesiastes", "450–180 BCE", "940–931 B.C."),
    ("PRO", "Proverbs", "cannot be dated as a whole", "ca. 971–686 B.C."),
    ("SNG", "Song of Solomon", "after the 6th c. BCE", "971–965 B.C."),
    ("JON", "Jonah", "Persian or Hellenistic", "ca. 775 B.C."),
    ("PSA", "Psalms", "pre-exilic to Hellenistic", "1410–450 B.C."),
    ("EST", "Esther", "3rd–4th c. BCE", "450–331 B.C."),
    ("DAN", "Daniel", "168–164 BCE", "536–530 B.C."),
    ("PERIOD", "Roman period (after 63 BCE)", "", ""),
    ("GAL", "Galatians", "c. 48 or 55 CE", "A.D. 49–50"),
    ("1TH", "1 Thessalonians", "c. 51 CE", "A.D. 51"),
    ("2TH", "2 Thessalonians", "c. 51 CE or after 70 CE", "A.D. 51–52"),
    ("1CO", "1 Corinthians", "c. 53–57 CE", "A.D. 55"),
    ("PHP", "Philippians", "c. 54–55 CE", "A.D. 60–62"),
    ("PHM", "Philemon", "c. 54–55 CE", "A.D. 60–62"),
    ("2CO", "2 Corinthians", "c. 55–58 CE", "A.D. 55–56"),
    ("ROM", "Romans", "c. 57–58 CE", "A.D. 56"),
    ("COL", "Colossians", "c. 62 CE or after 70 CE", "A.D. 60–62"),
    ("MRK", "Mark", "c. 65–73 CE", "A.D. 50–60"),
    ("JAS", "James", "c. 65–85 CE", "A.D. 44–49"),
    ("1PE", "1 Peter", "c. 75–90 CE", "A.D. 64–65"),
    ("MAT", "Matthew", "c. 80–90 CE", "A.D. 50–60"),
    ("LUK", "Luke", "c. 80–90 CE", "A.D. 60–61"),
    ("ACT", "Acts", "c. 80–90 CE", "A.D. 62"),
    ("EPH", "Ephesians", "c. 80–90 CE", "A.D. 60–62"),
    ("HEB", "Hebrews", "c. 80–90 CE", "A.D. 67–69"),
    ("JHN", "John", "c. 90–100 CE", "A.D. 80–90"),
    ("1JN", "1 John", "c. 90–110 CE", "A.D. 90–95"),
    ("2JN", "2 John", "c. 90–110 CE", "A.D. 90–95"),
    ("3JN", "3 John", "c. 90–110 CE", "A.D. 90–95"),
    ("REV", "Revelation", "c. 95 CE", "A.D. 94–96"),
    ("1TI", "1 Timothy", "c. 100 CE", "A.D. 62–64"),
    ("2TI", "2 Timothy", "c. 100 CE", "A.D. 66–67"),
    ("TIT", "Titus", "c. 100 CE", "A.D. 62–64"),
    ("JUD", "Jude", "uncertain; before 2 Peter", "A.D. 68–70"),
    ("2PE", "2 Peter", "c. 110 CE", "A.D. 67–68"),
]
BOOK_INFO = {code: (name, date, trad)
             for code, name, date, trad in BOOK_ORDER if code != "PERIOD"}

# Scholarly dating notes, summarised (in our own words) from the Wikipedia
# article "Dating the Bible" (CC BY-SA). code -> (date, note, earliest manuscript)
_TORAH = ("The Documentary hypothesis explains the Torah as drawn from four sources "
          "(schools of writers rather than individuals): Priestly, Yahwist, Elohist and "
          "Deuteronomist. The Priestly source is generally agreed to be post-exilic; there "
          "is no agreement about the others.")
_DEUT_HIST = ("Part of the Deuteronomistic history (Deuteronomy-Kings), a unified work "
              "proposed by Martin Noth in 1943. A first edition is placed under Josiah in the "
              "late 7th century BCE and a completed edition in the exile; some scholars see "
              "further additions after the exile.")
_JEHOIACHIN = (" The narrative ends with Jehoiachin's release in Babylon about 560 BCE, "
               "which Noth took as the date of completion, though some find that reasoning "
               "inadequate.")
_P46 = "P46 (late 2nd or 3rd c. CE)"
_P72 = "P72 (3rd/4th c. CE)"
_PASTORAL = "Codex Sinaiticus (c. 350 CE); P32 (c. 200 CE)"
_JOHN_EP = "P9, Uncial 0232, Codex Sinaiticus (3rd/4th c. CE)"
_EZRA = ("Ezra-Nehemiah was originally a single work. Its origins lie in the Persian "
         "period, and it may have reached its final form as late as the Ptolemaic period, "
         "c. 300-200 BCE.")
_CHRON = ("Composed between 400 and 250 BCE, probably 350-300, in the late Persian or "
          "early Hellenistic period.")
_JOHN_LETTERS = ("The letters give no clear indication of date; scholars tend to place them "
                 "about a decade after the Gospel of John.")
_PASTORAL_NOTE = ("reflects a more developed church organisation than Paul's undisputed "
                  "letters.")
DATING_NOTES = {
    "AMO": ("late 8th-early 7th c. BCE",
            "The earliest layer (Amos 2:6-9:10) was composed in the late 8th or early 7th "
            "century BCE; the book was expanded and reshaped during the exile.", None),
    "ISA": ("8th-5th c. BCE, in three sections",
            "Scholars distinguish First Isaiah (chs. 1-39, late 8th-early 7th century BCE), "
            "Second Isaiah (chs. 40-55, an anonymous prophet in exile in Babylon around "
            "mid-century) and Third Isaiah (chs. 56-66, written in Jerusalem just after the "
            "exile, in the Persian period).", None),
    "HOS": ("late 8th-early 7th c. BCE",
            "Core traditions go back to the second half of the 8th century BCE; the book "
            "was expanded and reshaped in the exile.", None),
    "MIC": ("late 8th-early 7th c. BCE",
            "Chapters 1-3 are the oldest part (c. 750-700 BCE); the book was expanded and "
            "reshaped in the exile.", None),
    "NAM": ("7th c. BCE",
            "An oracle concerning Nineveh, the Assyrian city destroyed in 612 BCE; the text "
            "assumes the fall of Thebes and calls for Nineveh's destruction.", None),
    "ZEP": ("7th c. BCE",
            "Set in the reign of King Josiah (c. 649-609 BCE); expanded and reshaped in the "
            "exile.", None),
    "HAB": ("7th c. BCE",
            "Possibly written shortly before the Battle of Carchemish in 605 BCE.", None),
    "JOS": ("7th-6th c. BCE", _DEUT_HIST, None),
    "JDG": ("7th-6th c. BCE",
            _DEUT_HIST + " The Song of Deborah (ch. 5) is placed in the late 12th to late "
            "11th century BCE, though dates in the monarchic period have been argued.", None),
    "1SA": ("7th-6th c. BCE", _DEUT_HIST, None),
    "2SA": ("7th-6th c. BCE", _DEUT_HIST, None),
    "1KI": ("7th-6th c. BCE", _DEUT_HIST + _JEHOIACHIN, None),
    "2KI": ("7th-6th c. BCE", _DEUT_HIST + _JEHOIACHIN, None),
    "DEU": ("7th-5th c. BCE, in layers",
            "Began as a body of laws (chs. 5-26, placed under Josiah). Chapters 1-4 and "
            "29-30 were added in the exile to introduce the Deuteronomistic history. Later "
            "the book was detached, expanded (chs. 19-25, 27, 31-34) and made the "
            "conclusion of the Torah. The Song of Moses (ch. 32, without the editorial "
            "32:44-55) is placed between the 12th and 8th centuries BCE.", None),
    "OBA": ("c. 586 BCE", "Its core arose around the fall of Jerusalem in 586 BCE.", None),
    "LAM": ("after 586 BCE",
            "Its background is the destruction of Jerusalem by Babylon in 586 BCE.", None),
    "JER": ("late 7th-early 6th c. BCE; two versions",
            "The prophet was active from the last decade of the 7th century into the early "
            "6th. The book survives in Greek and Hebrew versions, the Greek being the "
            "earlier: it was probably finalised in the early Persian period and translated "
            "in the 3rd century BCE, while the later Hebrew (Masoretic) version dates from "
            "between then and the 2nd century BCE.", None),
    "EZK": ("visions dated 593-571 BCE",
            "The book dates its visions to 593-571 BCE (the prophet is placed in Babylon "
            "from 592) and probably preserves much of the historical Ezekiel, but it grew "
            "over a long period with additions by a later school of followers.", None),
    "GEN": ("post-exilic; final text by c. 250 BCE",
            "Most critical scholars hold that the Torah reached its present form after the "
            "exile; manuscript evidence sets 250 BCE as the latest possible date for its "
            "final text. Genesis is seen as a post-exilic blend of Priestly and "
            "non-Priestly material. " + _TORAH, None),
    "EXO": ("post-exilic; final text by c. 250 BCE",
            "An anthology drawn from nearly every period of Israel's history, brought into "
            "its present shape in the post-exilic Torah. The Song of the Sea (Exodus 15) "
            "is placed in the late 13th century BCE.", None),
    "LEV": ("exilic or post-exilic",
            "Regarded as entirely Priestly in character, from the exilic or post-exilic "
            "period.", None),
    "NUM": ("post-exilic; final text by c. 250 BCE",
            "A Priestly reworking of an older non-Priestly (Yahwistic) original. The poem "
            "of Numbers 24 is placed in the 11th-10th centuries BCE, and an early variant "
            "of the Priestly Blessing survives on the Ketef Hinnom scrolls (late 7th-early "
            "6th century BCE), the oldest surviving biblical text.", None),
    "HAG": ("520 BCE",
            "Dates itself to the second year of the Persian king Darius, 520 BCE.", None),
    "ZEC": ("late 6th-3rd c. BCE",
            "Chapters 1-8 are contemporary with Haggai (520 BCE); chapters 9-14 are "
            "later, placed between the 5th and 3rd centuries BCE.", None),
    "MAL": ("5th c. BCE",
            "Contemporary with, or just before, the missions of Ezra and Nehemiah, which "
            "are themselves hard to date.", None),
    "JOL": ("450-350 BCE",
            "Placed in the late Persian period, with Hellenistic dates also proposed.", None),
    "1CH": ("350-300 BCE", _CHRON, None),
    "2CH": ("350-300 BCE", _CHRON, None),
    "EZR": ("5th-3rd c. BCE", _EZRA, None),
    "NEH": ("5th-3rd c. BCE", _EZRA, None),
    "RUT": ("Persian period", "Commonly dated to the Persian period (538-332 BCE).", None),
    "JOB": ("6th-4th c. BCE",
            "Generally placed between the 6th and 4th centuries BCE; it shares the wisdom "
            "outlook of Proverbs and Ecclesiastes, and may reflect contact with Greek "
            "culture.", None),
    "ECC": ("450-180 BCE",
            "Persian loanwords and Aramaic idioms rule out a date much before 450 BCE, and "
            "Ben Sira's use of it (in Sirach) rules out a date after about 180 BCE.", None),
    "PRO": ("cannot be dated as a whole",
            "A collection of collections reflecting a way of life that lasted over a "
            "thousand years.", None),
    "SNG": ("after the 6th c. BCE",
            "Could have been composed at any time after the 6th century BCE; it may be as "
            "early as the 4th or 5th century but seems to reflect contact with Greek "
            "culture.", None),
    "JON": ("Persian or Hellenistic period",
            "Dated no later than the 2nd century BCE. Critical scholars generally read it "
            "as a fictional tale.", None),
    "PSA": ("pre-exilic to Hellenistic",
            "The first two-thirds of the Psalter are mostly pre-exilic and the last third "
            "mostly post-exilic. A possible early collection of Davidic psalms ending at "
            "Psalm 89 dates from the exile; the book probably took its five-part shape "
            "after the exile and kept being revised into Hellenistic and even Roman "
            "times. Psalm 29 is placed among the oldest material (12th-10th century BCE).",
            None),
    "EST": ("3rd-4th c. BCE", "Usually placed in the 3rd or 4th century BCE.", None),
    "DAN": ("168-164 BCE",
            "Can be dated fairly precisely from its veiled prediction of the death of a "
            "Greek king of Syria.", None),
    "GAL": ("c. 48 or 55 CE",
            "An undisputed Pauline letter, and with 1 Thessalonians one of the two "
            "earliest writings in this edition. The date depends on whether it was sent to "
            "northern Galatia (the later date) or southern Galatia.", _P46),
    "1TH": ("c. 51 CE",
            "One of the earliest genuine Pauline letters; some date it about 50 CE.", _P46),
    "2TH": ("c. 51 CE or after 70 CE",
            "If genuine, it follows closely on 1 Thessalonians; some scholars see a much "
            "later author writing in Paul's name.", "P92 (c. 300 CE)"),
    "1CO": ("c. 53-57 CE",
            "An undisputed Pauline letter; Paul says he plans to revisit the church he "
            "founded around 50-52 CE.", _P46),
    "PHP": ("c. 54-55 CE",
            "A genuine Pauline letter. It mentions Caesar's household, but some of its "
            "news cannot have come from Rome, which points to an earlier imprisonment, "
            "perhaps at Ephesus.", _P46),
    "PHM": ("c. 54-55 CE",
            "A genuine Pauline letter, written from an imprisonment (probably at Ephesus) "
            "that Paul expects to end soon.", "P87 (3rd c. CE)"),
    "2CO": ("c. 55-58 CE",
            "An undisputed Pauline letter, written in Macedonia after Paul left Ephesus.",
            _P46),
    "ROM": ("c. 57-58 CE",
            "An undisputed Pauline letter, written as Paul prepared to leave Asia Minor "
            "and Greece, hoping to work in Spain.", "P46 (mid-2nd to mid-3rd c. CE)"),
    "COL": ("c. 62 CE or after 70 CE",
            "Some place it late in Paul's career, around his Roman imprisonment; its "
            "language and theology lead others to an unknown author writing in Paul's "
            "name.", _P46),
    "MRK": ("c. 65-73 CE",
            "References to persecution and war in Judea point either to Nero's "
            "persecution at Rome or to the Jewish revolt.", "P45 (c. 250 CE)"),
    "JAS": ("c. 65-85 CE",
            "More an exhortation than a letter; the quality of its Greek makes authorship "
            "by James the brother of Jesus unlikely.", "P20, P23 (early 3rd c. CE)"),
    "1PE": ("c. 75-90 CE", "", _P72),
    "MAT": ("c. 80-90 CE",
            "Reflects the final separation of church and synagogue (c. 85 CE) and the "
            "Roman destruction of the Temple in 70 CE, and uses Mark as a source.",
            "P104 (2nd c. CE)"),
    "LUK": ("c. 80-90 CE",
            "Written a generation after the first disciples, draws on Mark, and addresses "
            "concerns raised by the Temple's destruction in 70 CE.",
            "P4, P75 (c. 175-250 CE)"),
    "ACT": ("c. 80-90 CE",
            "Dated with Luke because it uses Mark and looks back on Jerusalem's fall. If "
            "it knows Paul's letters and Josephus, an early 2nd-century date is more "
            "likely.", "P29, P45, P48, P53, P91 (c. 250 CE)"),
    "EPH": ("c. 80-90 CE",
            "Many scholars think it was written after Paul's death in Rome by an author "
            "using his name.", _P46),
    "HEB": ("c. 80-90 CE",
            "Its polished Greek and theology do not match Paul's undisputed letters, but "
            "the mention of Timothy led to its early grouping with the Pauline writings.",
            _P46),
    "JHN": ("c. 90-100 CE",
            "The upper limit comes from evidence that the gospel was known early in the "
            "2nd century; the lower from a reference to Christians being expelled from "
            "synagogues.", "P52 (c. 125-175 CE)"),
    "1JN": ("c. 90-110 CE", _JOHN_LETTERS, _JOHN_EP),
    "2JN": ("c. 90-110 CE", _JOHN_LETTERS, _JOHN_EP),
    "3JN": ("c. 90-110 CE", _JOHN_LETTERS, _JOHN_EP),
    "REV": ("c. 95 CE",
            "Clues in the visions point to the reign of the emperor Domitian (81-96 CE), "
            "before the writing of 1 and 2 Timothy, Titus and the letters of John in "
            "traditional scholarship.", "P98 (c. 150-200 CE)"),
    "1TI": ("c. 100 CE", "With 2 Timothy and Titus, it " + _PASTORAL_NOTE, _PASTORAL),
    "2TI": ("c. 100 CE", "With 1 Timothy and Titus, it " + _PASTORAL_NOTE, _PASTORAL),
    "TIT": ("c. 100 CE", "With 1 and 2 Timothy, it " + _PASTORAL_NOTE, _PASTORAL),
    "JUD": ("uncertain",
            "Appears to come after the apostolic letters were circulating but before "
            "2 Peter, which uses it.", _P72),
    "2PE": ("c. 110 CE",
            "Apparently the latest writing in the set: it quotes Jude, assumes knowledge "
            "of Paul's letters and refers to the story of the Transfiguration.", _P72),
}

# Front-matter pages (set in one column like the preface), written as USFM.
DATING_INTRO_USFM = r"""\id FRT
\mt1 Notes on Dating
\is About the order and the dates
\ip Books are printed in the chronological order of composition used in the Wikipedia article "Dating the Bible", earliest layer first, and the date under each title is the date given there. Most books reached their present form later than their oldest material, so the dates are approximate. The dates by which these books were traditionally placed are kept on each book's first page as a counter-argument. Both views are shown, and this edition does not choose between them. The headings in the contents follow the article's historical periods.
\is The manuscript evidence
\ip The oldest surviving Hebrew Bible manuscripts are the Dead Sea Scrolls, from about the 2nd century BCE. The oldest copy of the whole Christian Bible is Codex Sinaiticus, from the 4th century CE; its Old Testament is a copy of the Greek translation known as the Septuagint. The oldest surviving manuscripts of the vocalized Masoretic Text come from the 9th century CE. Apart from a few passages in the Prophets, almost no Old Testament text is contemporary with the events it describes.
\is How books are dated
\ip The date of composition is worked out mainly from internal evidence, above all references to datable historical events. Textual criticism and the study of the writing and inscriptions of manuscripts add evidence about the relative age of different parts of the Bible. Much of the Hebrew Bible may have been gathered into its present form in the 5th century BCE. The later books were written mostly in the second half of the 1st century CE: the earliest is probably Galatians (about 48 CE) or 1 Thessalonians (about 50 CE), and the latest is probably 2 Peter (about 110 CE). Revelation is generally placed in the reign of Domitian (81-96 CE).
\is The periods
\ip Pre-monarchic (13th century-1000 BCE). Only poems, not whole books: the Song of the Sea (late 13th century), Psalm 29 (12th-10th), the Song of Deborah (late 12th-late 11th, with later datings proposed), Numbers 24 (11th-10th) and the Song of Moses (12th-8th, without its editorial layer, Deuteronomy 32:44-55).
\ip Monarchic (1000-587 BCE). The earliest layer of Amos, First Isaiah, Hosea and Micah 1-3 (late 8th-early 7th century); Nahum, Zephaniah (under Josiah, c. 649-609) and Habakkuk (possibly shortly before 605) in the 7th century; the first edition of the Deuteronomistic history and Deuteronomy 5-26 under Josiah; and an early form of the Priestly Blessing on the Ketef Hinnom scrolls (late 7th-early 6th century), the oldest surviving biblical text.
\ip Exilic (586-539 BCE). The core of Obadiah (586); the completed Deuteronomistic history; Deuteronomy 1-4 and 29-30; Jeremiah and Ezekiel (active 592-571); Second Isaiah (Isaiah 40-55) in Babylon around mid-century; the expansion of Hosea, Amos, Micah and Zephaniah; and possibly an early collection of Davidic psalms ending at Psalm 89.
\ip Post-exilic, Persian (538-332 BCE). The Torah (its final text no later than 250 BCE) with Deuteronomy's closing expansions; Third Isaiah (Isaiah 56-66); the later Masoretic version of Jeremiah; Haggai (520); Zechariah 1-8 (with Haggai) and 9-14 (5th century or later); Malachi (5th century); Joel (450-350); Chronicles (350-300); and the origins of Ezra-Nehemiah, which may have reached final form as late as c. 300-200 BCE.
\ip Post-exilic, Hellenistic (331-164 BCE). Job, Ecclesiastes, Proverbs and the Song of Songs (possibly earlier, but showing contact with Greek culture); Jonah (Persian or Hellenistic, no later than the 2nd century); most of the last third of the Psalms; and Daniel (168-164).
\ip Maccabean/Hasmonean (164-63 BCE) and Roman (after 63 BCE). The later writings of this edition were composed largely between about 50 and 110 CE, within the Roman period.
\is Books not in this edition
\ip For reference, the article dates the deuterocanonical books as follows: Tobit 225-175 BCE; Sirach 196-175 BCE (probably c. 175); Baruch and the Letter of Jeremiah, 2nd century BCE; 1 Maccabees about 146-129 BCE; Judith 150-100 BCE (estimates range from the 5th century BCE to the 2nd century CE); 2 Maccabees 134-100 BCE; 3 Maccabees 100-75 BCE ("very probable", between 100 BCE and 70 CE); Wisdom of Solomon late 1st century BCE to early 1st century CE; 4 Maccabees mid-1st century CE; the Additions to Daniel, from the late 6th century BCE (Bel and the Dragon) to possibly 95-80 BCE (Susanna).
\is Source
\ip The scholarly dating notes are summarised from the Wikipedia article "Dating the Bible", which is available under the Creative Commons Attribution-ShareAlike licence. They reflect that article's account of mainstream critical scholarship, not the view of every tradition.
\ip https://en.wikipedia.org/wiki/Dating_the_Bible
"""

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


# Footnotes: \f ... \f* and the extended form \ef ... \ef*.
NOTE_RE = re.compile(r"\\(e?f)\s+(.*?)\\\1\*", re.DOTALL)


def extract_footnotes(text, note_counter):
    notes = []

    def replace_note(match):
        nonlocal note_counter
        # Byte-order marks and the leading "*" some notes carry are noise.
        content = match.group(2).replace("\ufeff", "").strip()
        content = re.sub(r"^[+\-?]\s*", "", content)          # the caller (+, -, ?)

        reference = ""
        ref_match = re.match(r"\\fr\s*(.*?)(?=\\[a-zA-Z]+\d*\*?(?:\s|$)|\Z)", content, flags=re.DOTALL)
        if ref_match:
            reference = " ".join(ref_match.group(1).split())
            content = content[ref_match.end():]

        # \fq / \fqa / \fk (quoted or key text) are shown in italics up to
        # the next \ft; \ft, \xt and the like are simply dropped.
        content = re.sub(
            r"\\(?:fq|fqa|fk)\s+(.*?)(?=\\ft\b|\\fr\b|\Z)",
            lambda m: f"ITALOPEN{m.group(1).strip()}ITALCLOSE ",
            content, flags=re.DOTALL,
        )
        note_text = clean_usfm(content)
        note_text = note_text.replace("ITALOPEN", "<i>").replace("ITALCLOSE", "</i>")
        note_text = re.sub(r"^\*+\s*", "", note_text).strip()
        note_text = re.sub(r"\s+([;,.:])", r"\1", note_text)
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

    text = NOTE_RE.sub(replace_note, text)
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
def pretty_dashes(text):
    """Use an en dash between numbers (1445-1405 -> 1445–1405)."""
    return re.sub(r"(?<=\d)-(?=\d)", "–", text or "")


def format_dating_note(note, traditional=None):
    date, text, fragment = note
    xml = f"<b>Scholarly dating:</b> {escape(pretty_dashes(date))}."
    if text:
        xml += f" {escape(pretty_dashes(text))}"
    if fragment:
        xml += f" <b>Earliest manuscript:</b> {escape(pretty_dashes(fragment))}."
    if traditional:
        xml += (f"<br/><b>Traditional dating (counter-argument):</b> "
                f"{escape(pretty_dashes(traditional))}.")
    return xml


# --------------------------------------------------------------------------
# Compact front matter (preface): address blocks and name lists
# --------------------------------------------------------------------------
CREDIT_LABEL_RE = re.compile(
    r"^(?:general |senior |lead |managing |bible )?(editors?|translators?|contributors?)"
    r"(?: team| list)?:?$",
    re.IGNORECASE,
)
SHORT_LINE_LIMIT = 60     # a preface paragraph this short counts as a "line"
MERGED_LINE_CHARS = 100   # merged short lines are packed into lines this long


def _plain(item):
    try:
        return " ".join(item.getPlainText().split())
    except Exception:
        return ""


def _is_short(item):
    return (
        isinstance(item, Paragraph)
        and item.style.name == "Prose"
        and not getattr(item, "notes", None)
        and 0 < len(_plain(item)) <= SHORT_LINE_LIMIT
    )


def _is_label(item):
    return (
        isinstance(item, Paragraph)
        and item.style.name in ("Prose", "IntroHeading")
        and len(_plain(item)) <= 40
        and bool(CREDIT_LABEL_RE.match(_plain(item)))
    )


def _credits_table(groups, usable_width):
    """groups: [(label, [names])] -> one table, translators spread over two columns."""
    label_style = ParagraphStyle("CreditLabel", fontName="Helvetica-Bold", fontSize=9.5, leading=12)
    name_style = ParagraphStyle("CreditName", fontName="Helvetica", fontSize=8.5, leading=10.6)

    columns = []   # (group index, [names])
    for gi, (label, names) in enumerate(groups):
        if re.match(r"translator", label, re.IGNORECASE) and len(names) >= 6:
            half = (len(names) + 1) // 2
            columns.append((gi, names[:half]))
            columns.append((gi, names[half:]))
        else:
            columns.append((gi, names))

    header = []
    seen = set()
    for gi, _names in columns:
        if gi in seen:
            header.append("")
        else:
            header.append(Paragraph(escape(groups[gi][0]), label_style))
            seen.add(gi)
    body = [[Paragraph(escape(n), name_style) for n in names] for _gi, names in columns]

    style = [("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
             ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
             ("LINEBELOW", (0, 0), (-1, 0), 0.4, colors.black)]
    start = 0
    for gi in range(len(groups)):
        cols = [i for i, (g, _n) in enumerate(columns) if g == gi]
        if len(cols) > 1:
            style.append(("SPAN", (cols[0], 0), (cols[-1], 0)))
    table = Table([header, body], colWidths=[usable_width / len(columns)] * len(columns))
    table.setStyle(TableStyle(style))
    table.spaceBefore = 6
    table.spaceAfter = 8
    return table


def compact_front_matter(story):
    """Tidy a one-column preface:
    - Editors / Translators lists become side-by-side columns (editors in one,
      translators in two), so three columns in all;
    - runs of short lines (an address block, say) become one or two lines."""
    usable_width = A4[0] - 24 * mm

    def take_run(j):
        names = []
        while j < len(story) and _is_short(story[j]) and not _is_label(story[j]):
            names.append(_plain(story[j]))
            j += 1
        return names, j

    out = []
    i = 0
    while i < len(story):
        item = story[i]
        if _is_label(item):
            names, j = take_run(i + 1)
            if len(names) >= 3:
                groups = [(_plain(item), names)]
                while j < len(story) and _is_label(story[j]):
                    more, j2 = take_run(j + 1)
                    if len(more) < 3:
                        break
                    groups.append((_plain(story[j]), more))
                    j = j2
                out.append(_credits_table(groups, usable_width))
                i = j
                continue
        out.append(item)
        i += 1

    line_style = ParagraphStyle("ShortLines", fontName="Helvetica", fontSize=8.5, leading=11,
                                alignment=TA_CENTER, spaceBefore=2, spaceAfter=6)
    merged = []
    k = 0
    while k < len(out):
        if _is_short(out[k]):
            j = k
            while j < len(out) and _is_short(out[j]):
                j += 1
            run = [_plain(x) for x in out[k:j]]
            if len(run) >= 2:
                lines, current = [], ""
                for piece in run:
                    candidate = f"{current} · {piece}" if current else piece
                    if current and len(candidate) > MERGED_LINE_CHARS:
                        lines.append(current)
                        current = piece
                    else:
                        current = candidate
                lines.append(current)
                merged.append(Paragraph("<br/>".join(escape(x) for x in lines), line_style))
            else:
                merged.append(out[k])
            k = j
        else:
            merged.append(out[k])
            k += 1
    return merged


def build_story(input_file, subtitle=None, dating_note=None, traditional=None, compact=False):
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
    note_style = ParagraphStyle(
        "DatingNote", parent=styles["BodyText"],
        fontSize=8, leading=10.2, alignment=TA_JUSTIFY,
        textColor=colors.Color(0.2, 0.2, 0.2),
        backColor=colors.Color(0.94, 0.94, 0.94), borderPadding=4,
        spaceBefore=4, spaceAfter=12, leftIndent=4, rightIndent=4,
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
    # Paragraphs that go straight after the book title: the traditional date
    # (subtitle) and the scholarly dating note.
    extras = []
    if subtitle:
        extras.append(Paragraph(escape(pretty_dashes(subtitle)), subtitle_style))
    if dating_note:
        extras.append(Paragraph(format_dating_note(dating_note, traditional), note_style))
    extras_done = not extras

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
                if not extras_done:
                    story.extend(extras)
                    extras_done = True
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

    if not extras_done:
        # The file had no \mt title line: put them at the top anyway.
        story[0:0] = extras
    if compact:
        story = compact_front_matter(story)
    return story


def build_book(input_file, output_file, page_offset=0, book_name="",
               subtitle=None, single_column=False, dating_note=None,
               traditional=None, max_passes=8):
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
        story = build_story(input_file, subtitle, dating_note, traditional,
                            compact=single_column)  # rebuilt: ReportLab consumes flowables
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
    """entries: list of dicts with title, date, start, kind ('heading' or other).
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

        if entry["kind"] == "heading":
            # Period heading: bold text, no page number, no link.
            c.setFont("Helvetica-Bold", 9)
            c.drawString(x, baseline, entry["title"])
            c.saveState()
            c.setLineWidth(0.3)
            c.line(x, baseline - 1.2 * mm, x + col_w, baseline - 1.2 * mm)
            c.restoreState()
            continue

        font_name = "Helvetica"
        font_size = 9.5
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

    Returns a list of dicts: kind ('preface', 'heading' or 'book'), title,
    date, traditional, path (None for headings)."""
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

    # Front-matter pages explaining the dating notes (written to a temp file later).
    units.append({"kind": "preface", "title": "Notes on Dating", "date": "",
                  "path": None, "text": DATING_INTRO_USFM})

    for code, name, date, traditional in BOOK_ORDER:
        if code == "PERIOD":
            if SHOW_PERIOD_HEADINGS:
                units.append({"kind": "heading", "title": name, "date": "", "path": None})
        elif code in by_code:
            units.append({"kind": "book", "title": name, "date": date,
                          "traditional": traditional, "path": by_code.pop(code),
                          "note": DATING_NOTES.get(code)})
        else:
            print(f"Warning: no file for {name} ({code})")

    for code, path in by_code.items():   # books not in BOOK_ORDER go last
        print(f"Note: {code} is not in BOOK_ORDER; adding it at the end")
        title = read_book_title(path) or code
        units.append({"kind": "book", "title": title, "date": "", "path": path})

    # Drop period headings that ended up with no book under them.
    cleaned = []
    for index, unit in enumerate(units):
        if unit["kind"] == "heading":
            following = units[index + 1] if index + 1 < len(units) else None
            if not following or following["kind"] == "heading":
                continue
        cleaned.append(unit)
    return cleaned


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
            if unit.get("text"):   # generated front-matter page
                unit["path"] = os.path.join(tmp, f"unit_{i:03d}.sfm")
                with open(unit["path"], "w", encoding="utf-8") as handle:
                    handle.write(unit["text"])
            if unit["kind"] == "heading":      # contents heading only, no page
                unit.update(start=None, count=0, pdf=None)
                continue
            else:
                start = align_start(next_page)
                count, passes = build_book(
                    unit["path"], pdf_path, page_offset=start - 1,
                    book_name=unit["title"],
                    subtitle=unit["date"] or None,
                    single_column=(unit["kind"] == "preface"),
                    dating_note=unit.get("note"),
                    traditional=unit.get("traditional"),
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
            if unit["kind"] == "heading":
                continue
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

        writer.add_metadata({"/Title": DOCUMENT_TITLE})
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
            dating_note=DATING_NOTES.get(code),
            traditional=info[2] if info else None,
        )
        print(f"Created: {target} ({pages} pages, {passes} pass{'es' if passes > 1 else ''})")
