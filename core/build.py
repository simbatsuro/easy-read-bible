"""Build edition databases for the apps.

One database per Bible version (LEB, NRSV, KJV21 ...). Each folder under source/
can hold:

  * USFM/SFM files (one file per book): the folder is ONE edition;
  * XML Bibles (Zefania, OSIS, simple book/chapter/verse XML): each XML file that
    holds a whole Bible is its OWN edition, so a folder of XML files gives one
    version per file.

    python -m core.build --all source data apps/mobile/assets/editions
    python -m core.build SOURCE_DIR DATA_DIR OUT.sqlite            (first edition in a folder)

Describing an edition (all optional; inferred if missing):
  * USFM folder:   edition.yaml in the folder
  * XML file:      <file name>.yaml next to it, e.g.  21st Century KJV.yaml
  * a folder with a single edition may also use edition.yaml

    id: kj21
    abbreviation: KJ21
    name: 21st Century King James Version
    copyright: "Copyright ..."
    language: en
    layout: verse-per-line     # XML without paragraph info: verse-per-line (default) or flow
    smart_quotes: true         # XML: `x' -> curly quotes, -- -> em dash (default true)

Books are matched by code/name inside each file, so file names and numbering can
differ between versions. Dating notes, scholarly/traditional dates and the
chronological order come from data/ and are attached to every edition.
"""
import hashlib
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

import yaml

from .codes import (APOCRYPHA, BOOK_FILE_RE, PREFACE_CODES, PREFACE_NUMBERS, USFM_FILE_RE,
                    canon_order, read_book_code, testament)
from .importers import load_xml, smarten
from .model import Book, Edition
from .parser import parse_book


WHOLE_BIBLE_MIN_BOOKS = 20      # an XML file with at least this many books is a whole Bible


def discover(source: Path):
    """[(file number or None, path)] for every USFM or XML file in the folder."""
    files = []
    for name in sorted(os.listdir(source)):
        if not USFM_FILE_RE.match(name):
            continue
        m = BOOK_FILE_RE.match(name)
        files.append((int(m.group(1)) if m else None, Path(source) / name))
    return files


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def _yaml(path: Path) -> dict:
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}


def _fill(info: dict, name, abbr, fallback_id):
    name = info.get("name") or name or fallback_id
    abbr = info.get("abbreviation") or abbr
    if not abbr:
        words = [w for w in re.split(r"\s+", name) if w]
        abbr = "".join(w[0] for w in words).upper() if len(words) > 1 else name.upper()
    return {**info, "id": info.get("id") or _slug(abbr) or fallback_id, "abbreviation": abbr,
            "name": name, "copyright": info.get("copyright", ""), "language": info.get("language", "en")}


def edition_info(source: Path, files=None) -> dict:
    """Describe the USFM folder edition: edition.yaml, else inferred from the \\id line."""
    source = Path(source)
    info = _yaml(source / "edition.yaml")
    name = info.get("name")
    if not name:                                   # "\\id JAS ENG - Lexham English Bible"
        for _num, path in (files if files is not None else discover(source)):
            if path.suffix.lower() == ".xml":
                continue
            first = path.read_text(encoding="utf-8-sig").splitlines()[:1]
            m = re.match(r"\\id\s+\S+\s+(?:\S+\s+-\s+)?(.*)", first[0].strip()) if first else None
            if m and m.group(1).strip():
                name = m.group(1).strip()
                break
    return _fill(info, name, None, _slug(source.name) or "edition")


def xml_edition_info(path: Path, result, folder_yaml: dict = None) -> dict:
    """Describe a whole-Bible XML file: <file>.yaml, else its own metadata and file name."""
    info = {**(folder_yaml or {}), **_yaml(path.with_suffix(".yaml"))}
    name = result.title if result.title and not info.get("name") else None
    return _fill(info, name or path.stem, result.biblename, _slug(path.stem) or "edition")


def plan_editions(folder: Path, cache: dict) -> list:
    """Split a folder into editions: [{'info': {...}, 'files': [(num, path)], 'xml': path|None}]."""
    folder = Path(folder)
    files = discover(folder)
    folder_files, whole = [], []
    for number, path in files:
        if path.suffix.lower() == ".xml":
            if path not in cache:
                cache[path] = load_xml(path)
            (whole if len(cache[path].books) >= WHOLE_BIBLE_MIN_BOOKS else folder_files).append((number, path))
        else:
            folder_files.append((number, path))

    groups = []
    if folder_files:
        groups.append({"info": edition_info(folder, folder_files), "files": folder_files, "xml": None})
    sole = len(groups) + len(whole) == 1
    folder_yaml = _yaml(folder / "edition.yaml") if sole else None
    for number, path in whole:
        groups.append({"info": xml_edition_info(path, cache[path], folder_yaml),
                       "files": [(number, path)], "xml": path})
    return groups


def _front_matter_title(path: Path):
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"\\(?:toc1|toc2|h|mt\d*)\s+(.*)", line.strip())
        if m:
            return " ".join(m.group(1).split())
    return None


def build_edition_group(group: dict, data: Path, cache: dict) -> Edition:
    data = Path(data)
    info = {k: group["info"][k] for k in ("id", "abbreviation", "name", "copyright", "language")}
    options = group["info"]
    order = yaml.safe_load((data / "book_order.yaml").read_text(encoding="utf-8"))
    notes = yaml.safe_load((data / "dating_notes.yaml").read_text(encoding="utf-8"))

    preface, by_code, from_xml = [], {}, set()
    for number, path in group["files"]:
        if path.suffix.lower() == ".xml":
            result = cache[path]
            for w in result.warnings:
                print(f"  XML note ({path.name}): {w}")
            for book in result.books:
                if book.code in by_code:
                    print(f"  Warning: {book.code} appears twice; ignoring the second")
                    continue
                by_code[book.code] = book
                from_xml.add(book.code)
            continue
        code = read_book_code(path, number)
        if number in PREFACE_NUMBERS or code in PREFACE_CODES:
            front = parse_book(path, code="FRT", intro=True)
            front.code = "FRT" if not preface else f"FRT{len(preface) + 1}"
            front.name = _front_matter_title(path) or "Preface"
            preface.append(front)
        elif code:
            if code in by_code:
                print(f"  Warning: {code} appears twice; ignoring {path.name}")
            else:
                by_code[code] = path
        else:
            print(f"  Warning: cannot identify {path.name}; skipped")

    # XML text: tidy typography and decide paragraph layout.
    layout = options.get("layout", "verse-per-line")
    smart = options.get("smart_quotes", True)
    for code in from_xml:
        book = by_code[code]
        plain = not cache[group["xml"]].has_paragraphs if group["xml"] else True
        for verse in book.verses:
            if smart:
                verse.text = smarten(verse.text)
                for note in verse.notes:
                    note.text = smarten(note.text)
            if plain and layout != "flow":
                verse.para_start = True

    edition = Edition(**info)
    edition.books.extend(preface)

    dating_page = data / "front_matter" / "notes_on_dating.usfm"
    if dating_page.exists():
        book = parse_book(dating_page, code="DATING", intro=True)
        book.name = "Notes on Dating"
        edition.books.append(book)

    def resolve(src, code):
        return src if isinstance(src, Book) else parse_book(src, code=code)

    period, missing = None, []
    for row in order:
        if "period" in row:
            period = row["period"]
            continue
        src = by_code.pop(row["code"], None)
        if src is None:
            missing.append(row["name"])
            continue
        book = resolve(src, row["code"])
        note = notes.get(row["code"], {})
        book.code, book.name, book.period = row["code"], row["name"], period
        book.scholarly_date = row.get("scholarly_date")
        book.traditional_date = row.get("traditional_date")
        book.dating_summary = note.get("scholarly_date")
        book.dating_note = note.get("note")
        book.earliest_manuscript = note.get("earliest_manuscript")
        edition.books.append(book)

    if missing:
        print(f"  Note: no file for {len(missing)} book(s): " + ", ".join(missing))
    for code, src in by_code.items():
        book = resolve(src, code)
        book.code, book.name = code, APOCRYPHA.get(code, code)
        book.period = "Deuterocanonical books" if code in APOCRYPHA else "Other books"
        edition.books.append(book)
    return edition


def build_edition(source: Path, data: Path, info: dict = None) -> Edition:
    """Convenience: build the first edition found in a folder."""
    cache = {}
    groups = plan_editions(Path(source), cache)
    if not groups:
        raise ValueError(f"No USFM or XML files in {source}")
    group = groups[0]
    if info:
        group["info"] = {**group["info"], **info}
    return build_edition_group(group, data, cache)


SCHEMA = """
CREATE TABLE android_metadata (locale TEXT);
INSERT INTO android_metadata VALUES ('en_US');
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE books (
  id INTEGER PRIMARY KEY, code TEXT, name TEXT, ord INTEGER, canon_ord INTEGER,
  testament TEXT, period TEXT, kind TEXT,
  scholarly_date TEXT, traditional_date TEXT, dating_summary TEXT, dating_note TEXT,
  earliest_manuscript TEXT, chapter_count INTEGER);
CREATE TABLE verses (
  id INTEGER PRIMARY KEY, book_id INTEGER, chapter INTEGER, number INTEGER, label TEXT,
  text TEXT, poetry INTEGER, para_start INTEGER, heading TEXT);
CREATE INDEX verses_ref ON verses(book_id, chapter);
CREATE TABLE notes (
  id INTEGER PRIMARY KEY, book_id INTEGER, chapter INTEGER, verse INTEGER,
  label TEXT, reference TEXT, text TEXT);
CREATE INDEX notes_ref ON notes(book_id, chapter);
CREATE VIRTUAL TABLE verses_fts USING fts4(plain, tokenize=simple);
"""


def write_sqlite(edition: Edition, out: Path) -> str:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    db = sqlite3.connect(out)
    db.executescript(SCHEMA)
    digest = hashlib.sha1()
    for ord_, book in enumerate(edition.books, start=1):
        db.execute(
            "INSERT INTO books VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (ord_, book.code, book.name, ord_, canon_order(book.code), testament(book.code),
             book.period, book.kind, book.scholarly_date, book.traditional_date,
             book.dating_summary, book.dating_note, book.earliest_manuscript,
             book.chapter_count))
        for verse in book.verses:
            cur = db.execute(
                "INSERT INTO verses (book_id, chapter, number, label, text, poetry, para_start, heading)"
                " VALUES (?,?,?,?,?,?,?,?)",
                (ord_, verse.chapter, verse.number, verse.label, verse.text,
                 int(verse.poetry), int(verse.para_start), verse.heading))
            vid = cur.lastrowid
            db.execute("INSERT INTO verses_fts (docid, plain) VALUES (?, ?)", (vid, verse.plain))
            for note in verse.notes:
                db.execute(
                    "INSERT INTO notes (book_id, chapter, verse, label, reference, text)"
                    " VALUES (?,?,?,?,?,?)",
                    (ord_, verse.chapter, verse.number, note.label, note.reference, note.text))
            digest.update(verse.text.encode("utf-8"))
    version = digest.hexdigest()[:12]
    for key, value in [("id", edition.id), ("abbreviation", edition.abbreviation),
                       ("name", edition.name), ("copyright", edition.copyright),
                       ("language", edition.language), ("version", version)]:
        db.execute("INSERT INTO meta VALUES (?, ?)", (key, value))
    db.commit()
    db.execute("VACUUM")
    db.close()
    return version


def build_all(source_root: Path, data: Path, out_dir: Path) -> list:
    """Build every edition under source_root into out_dir + editions.json."""
    source_root, out_dir = Path(source_root), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest, used = [], set()
    cache = {}
    for folder in sorted(p for p in source_root.iterdir() if p.is_dir()):
        try:
            groups = plan_editions(folder, cache)
        except ValueError as error:
            print(f"{folder.name}: {error}")
            continue
        for group in groups:
            info = group["info"]
            base, n = info["id"], 2
            while info["id"] in used:                    # two editions with the same id
                info["id"] = f"{base}{n}"
                n += 1
            if info["id"] != base:
                print(f"  Note: id '{base}' was taken; using '{info['id']}' (set id: in the .yaml to choose)")
            used.add(info["id"])
            label = group["xml"].name if group["xml"] else folder.name
            print(f"{label}: {info['abbreviation']} ({info['name']})")
            edition = build_edition_group(group, data, cache)
            version = write_sqlite(edition, out_dir / f"{info['id']}.sqlite")
            verses = sum(len(b.verses) for b in edition.books)
            print(f"  -> {len(edition.books)} books, {verses} verses, version {version}")
            manifest.append({**{k: info[k] for k in ("id", "abbreviation", "name", "copyright", "language")},
                             "file": f"{info['id']}.sqlite", "version": version})

    (out_dir / "editions.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    keep = {m["file"] for m in manifest}
    for stale in out_dir.glob("*.sqlite"):          # drop editions that no longer exist
        if stale.name not in keep:
            stale.unlink()
    return manifest


def main(argv):
    if len(argv) == 5 and argv[1] == "--all":
        manifest = build_all(Path(argv[2]), Path(argv[3]), Path(argv[4]))
        if not manifest:
            print(f"No edition folders with .sfm/.usfm files found under {argv[2]}")
            return 1
        print(f"Wrote {len(manifest)} edition(s) to {argv[4]}")
        return 0
    if len(argv) == 4:
        edition = build_edition(Path(argv[1]), Path(argv[2]))
        version = write_sqlite(edition, Path(argv[3]))
        verses = sum(len(b.verses) for b in edition.books)
        print(f"Wrote {argv[3]}: {len(edition.books)} books, {verses} verses, version {version}")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
