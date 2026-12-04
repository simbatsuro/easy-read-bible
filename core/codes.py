"""Book codes shared by the parser and the edition builder."""
import re

# Standard order of files 01-66; used when a file has no recognisable \id.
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

# Deuterocanonical / Apocrypha (USFM codes), printed after the New Testament.
APOCRYPHA = {
    "TOB": "Tobit", "JDT": "Judith", "ESG": "Esther (Greek)", "WIS": "Wisdom of Solomon",
    "SIR": "Sirach", "BAR": "Baruch", "LJE": "Letter of Jeremiah",
    "S3Y": "Prayer of Azariah", "SUS": "Susanna", "BEL": "Bel and the Dragon",
    "1MA": "1 Maccabees", "2MA": "2 Maccabees", "3MA": "3 Maccabees", "4MA": "4 Maccabees",
    "1ES": "1 Esdras", "2ES": "2 Esdras", "MAN": "Prayer of Manasseh", "PS2": "Psalm 151",
}
ALL_CODES = CANON_CODES + list(APOCRYPHA)

PREFACE_CODES = {"FRT", "INT"}
PREFACE_NUMBERS = {0}

BOOK_FILE_RE = re.compile(r"^(\d{2})\D.*\.u?sfm$", re.IGNORECASE)
USFM_FILE_RE = re.compile(r".*\.u?sfm$", re.IGNORECASE)


def testament(code):
    """'OT', 'NT', 'AP' (deuterocanon) or 'FRONT' (front matter)."""
    if code in CANON_CODES:
        return "OT" if CANON_CODES.index(code) < 39 else "NT"
    if code in APOCRYPHA:
        return "AP"
    return "FRONT"


def canon_order(code):
    """Position in the standard (canonical) order; 0 for front matter."""
    if code in CANON_CODES:
        return CANON_CODES.index(code) + 1
    if code in APOCRYPHA:
        return 100 + list(APOCRYPHA).index(code)
    return 0


def read_book_code(path, number=None):
    """USFM book code from the \\id line, else from the file number."""
    with open(path, encoding="utf-8-sig") as file:
        for raw_line in file:
            match = re.match(r"\\id\s+(\S+)", raw_line.strip())
            if match:
                code = match.group(1).upper()
                code = CODE_ALIASES.get(code, code)
                if code in ALL_CODES or code in PREFACE_CODES:
                    return code
                break
    if number is not None and 1 <= number <= len(CANON_CODES):
        return CANON_CODES[number - 1]
    return None
