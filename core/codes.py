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
USFM_FILE_RE = re.compile(r".*\.(u?sfm|xml)$", re.IGNORECASE)   # USFM or XML sources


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


# ---- names and other code schemes (used by the XML importers) ----------------
ENGLISH_NAMES = {
    "GEN": "Genesis", "EXO": "Exodus", "LEV": "Leviticus", "NUM": "Numbers",
    "DEU": "Deuteronomy", "JOS": "Joshua", "JDG": "Judges", "RUT": "Ruth",
    "1SA": "1 Samuel", "2SA": "2 Samuel", "1KI": "1 Kings", "2KI": "2 Kings",
    "1CH": "1 Chronicles", "2CH": "2 Chronicles", "EZR": "Ezra", "NEH": "Nehemiah",
    "EST": "Esther", "JOB": "Job", "PSA": "Psalms", "PRO": "Proverbs",
    "ECC": "Ecclesiastes", "SNG": "Song of Solomon", "ISA": "Isaiah", "JER": "Jeremiah",
    "LAM": "Lamentations", "EZK": "Ezekiel", "DAN": "Daniel", "HOS": "Hosea",
    "JOL": "Joel", "AMO": "Amos", "OBA": "Obadiah", "JON": "Jonah", "MIC": "Micah",
    "NAM": "Nahum", "HAB": "Habakkuk", "ZEP": "Zephaniah", "HAG": "Haggai",
    "ZEC": "Zechariah", "MAL": "Malachi", "MAT": "Matthew", "MRK": "Mark", "LUK": "Luke",
    "JHN": "John", "ACT": "Acts", "ROM": "Romans", "1CO": "1 Corinthians",
    "2CO": "2 Corinthians", "GAL": "Galatians", "EPH": "Ephesians", "PHP": "Philippians",
    "COL": "Colossians", "1TH": "1 Thessalonians", "2TH": "2 Thessalonians",
    "1TI": "1 Timothy", "2TI": "2 Timothy", "TIT": "Titus", "PHM": "Philemon",
    "HEB": "Hebrews", "JAS": "James", "1PE": "1 Peter", "2PE": "2 Peter",
    "1JN": "1 John", "2JN": "2 John", "3JN": "3 John", "JUD": "Jude", "REV": "Revelation",
}
ENGLISH_NAMES.update(APOCRYPHA)

_NAME_ALIASES = {
    "psalm": "PSA", "psalms of david": "PSA", "song of songs": "SNG", "songs": "SNG",
    "canticles": "SNG", "canticle of canticles": "SNG", "song": "SNG",
    "revelation of john": "REV", "revelation of st john": "REV", "revelations": "REV",
    "apocalypse": "REV", "ecclesiasticus": "SIR", "wisdom": "WIS",
    "wisdom of ben sira": "SIR", "sirach": "SIR", "tobias": "TOB", "judith": "JDT",
    "baruch": "BAR", "obadia": "OBA", "canticle": "SNG", "qoheleth": "ECC",
    "philippians": "PHP", "phillipians": "PHP", "jude": "JUD", "judges": "JDG",
    "ezekial": "EZK", "habbakuk": "HAB", "zephania": "ZEP",
}

_OSIS = {
    "Gen": "GEN", "Exod": "EXO", "Lev": "LEV", "Num": "NUM", "Deut": "DEU", "Josh": "JOS",
    "Judg": "JDG", "Ruth": "RUT", "1Sam": "1SA", "2Sam": "2SA", "1Kgs": "1KI", "2Kgs": "2KI",
    "1Chr": "1CH", "2Chr": "2CH", "Ezra": "EZR", "Neh": "NEH", "Esth": "EST", "Job": "JOB",
    "Ps": "PSA", "Prov": "PRO", "Eccl": "ECC", "Song": "SNG", "Isa": "ISA", "Jer": "JER",
    "Lam": "LAM", "Ezek": "EZK", "Dan": "DAN", "Hos": "HOS", "Joel": "JOL", "Amos": "AMO",
    "Obad": "OBA", "Jonah": "JON", "Mic": "MIC", "Nah": "NAM", "Hab": "HAB", "Zeph": "ZEP",
    "Hag": "HAG", "Zech": "ZEC", "Mal": "MAL", "Matt": "MAT", "Mark": "MRK", "Luke": "LUK",
    "John": "JHN", "Acts": "ACT", "Rom": "ROM", "1Cor": "1CO", "2Cor": "2CO", "Gal": "GAL",
    "Eph": "EPH", "Phil": "PHP", "Col": "COL", "1Thess": "1TH", "2Thess": "2TH",
    "1Tim": "1TI", "2Tim": "2TI", "Titus": "TIT", "Phlm": "PHM", "Heb": "HEB", "Jas": "JAS",
    "1Pet": "1PE", "2Pet": "2PE", "1John": "1JN", "2John": "2JN", "3John": "3JN",
    "Jude": "JUD", "Rev": "REV",
    "Tob": "TOB", "Jdt": "JDT", "EsthGr": "ESG", "AddEsth": "ESG", "Wis": "WIS", "Sir": "SIR",
    "Bar": "BAR", "EpJer": "LJE", "PrAzar": "S3Y", "Sus": "SUS", "Bel": "BEL",
    "1Macc": "1MA", "2Macc": "2MA", "3Macc": "3MA", "4Macc": "4MA", "1Esd": "1ES",
    "2Esd": "2ES", "PrMan": "MAN", "AddPs": "PS2",
}


def code_from_osis(osis_id):
    """'Gen' / 'John' / 'Matt.1.1' -> USFM code, or None."""
    head = (osis_id or "").split(".")[0].strip()
    return _OSIS.get(head)


def _norm_name(name):
    n = re.sub(r"[^a-z0-9 ]+", " ", (name or "").lower())
    for junk in ("the gospel according to", "gospel according to", "the epistle of paul the apostle to the",
                 "epistle of paul to the", "the epistle to the", "epistle to the", "the first book of",
                 "the second book of", "the third book of", "the book of", "book of", "the general epistle of",
                 "the epistle of", "epistle of", "the revelation of", "saint", "st"):
        n = re.sub(rf"\b{junk}\b", " ", n) if junk in ("saint", "st") else n.replace(junk, " ")
    n = " ".join(n.split())
    for word, digit in (("first", "1"), ("second", "2"), ("third", "3"),
                        ("1st", "1"), ("2nd", "2"), ("3rd", "3"),
                        ("iii", "3"), ("ii", "2"), ("i", "1")):
        if n.startswith(word + " "):
            n = digit + n[len(word):]
            break
    return re.sub(r"^([123])(?=[a-z])", r"\1 ", n)


_NAME_LOOKUP = {_norm_name(v): k for k, v in ENGLISH_NAMES.items()}
_NAME_LOOKUP.update({_norm_name(k): v for k, v in _NAME_ALIASES.items()})


def code_from_name(name):
    """'Genesis', '1 Sam', 'First Samuel', 'Song of Songs', 'GEN' -> USFM code, or None."""
    raw = (name or "").strip()
    if raw.upper() in ALL_CODES:
        return raw.upper()
    n = _norm_name(raw)
    if n in _NAME_LOOKUP:
        return _NAME_LOOKUP[n]
    if len(n) >= 3:                                    # '1 sam', 'gen', 'matt'
        hits = {code for key, code in _NAME_LOOKUP.items() if key.startswith(n)}
        if len(hits) == 1:
            return hits.pop()
    return None
