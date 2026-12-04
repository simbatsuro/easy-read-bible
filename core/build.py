"""Build edition databases for the apps.

One database per Bible version (LEB, NRSV, NKJV ...), each in its own folder:

    source/
      usfm/   (LEB files; edition.yaml optional)
      nrsv/   edition.yaml + the NRSV .sfm/.usfm files
      nkjv/   ...

    python -m core.build --all source data apps/mobile/assets/editions
    python -m core.build SOURCE_DIR DATA_DIR OUT.sqlite            (one edition)

edition.yaml (optional; inferred from the \\id line if missing):

    id: nrsv
    abbreviation: NRSV
    name: New Revised Standard Version
    copyright: "Copyright ... "
    language: en

Books are matched by their \\id code, so file names and numbering can differ
between versions. Dating notes, scholarly/traditional dates and the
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
from .model import Book, Edition
from .parser import parse_book


def discover(source: Path):
    """[(file number or None, path)] for every USFM file in the folder."""
    files = []
    for name in sorted(os.listdir(source)):
        if not USFM_FILE_RE.match(name):
            continue
        m = BOOK_FILE_RE.match(name)
        files.append((int(m.group(1)) if m else None, Path(source) / name))
    return files


def edition_info(source: Path) -> dict:
    """Edition id/name/copyright from edition.yaml, else inferred."""
    source = Path(source)
    info = {}
    meta = source / "edition.yaml"
    if meta.exists():
        info = yaml.safe_load(meta.read_text(encoding="utf-8")) or {}

    name = info.get("name")
    if not name:                                   # "\id JAS ENG - Lexham English Bible"
        for _num, path in discover(source):
            first = path.read_text(encoding="utf-8-sig").splitlines()[:1]
            m = re.match(r"\\id\s+\S+\s+(?:\S+\s+-\s+)?(.*)", first[0].strip()) if first else None
            if m and m.group(1).strip():
                name = m.group(1).strip()
                break
    name = name or source.name
    abbr = info.get("abbreviation")
    if not abbr:
        words = [w for w in re.split(r"\s+", name) if w]
        abbr = "".join(w[0] for w in words).upper() if len(words) > 1 else name.upper()
    ident = info.get("id") or re.sub(r"[^a-z0-9]+", "", abbr.lower()) or source.name
    return {"id": ident, "abbreviation": abbr, "name": name,
            "copyright": info.get("copyright", ""), "language": info.get("language", "en")}


def _front_matter_title(path: Path):
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"\\(?:toc1|toc2|h|mt\d*)\s+(.*)", line.strip())
        if m:
            return " ".join(m.group(1).split())
    return None


def build_edition(source: Path, data: Path, info: dict = None) -> Edition:
    source, data = Path(source), Path(data)
    info = info or edition_info(source)
    order = yaml.safe_load((data / "book_order.yaml").read_text(encoding="utf-8"))
    notes = yaml.safe_load((data / "dating_notes.yaml").read_text(encoding="utf-8"))

    preface, by_code = [], {}
    for number, path in discover(source):
        code = read_book_code(path, number)
        if number in PREFACE_NUMBERS or code in PREFACE_CODES:
            front = parse_book(path, code="FRT", intro=True)
            front.code = "FRT" if not preface else f"FRT{len(preface) + 1}"
            front.name = _front_matter_title(path) or "Preface"
            preface.append(front)
        elif code:
            if code in by_code:
                print(f"Warning: {code} appears twice; ignoring {path.name}")
            else:
                by_code[code] = path
        else:
            print(f"Warning: cannot identify {path.name}; skipped")

    edition = Edition(**info)
    edition.books.extend(preface)

    dating_page = data / "front_matter" / "notes_on_dating.usfm"
    if dating_page.exists():
        book = parse_book(dating_page, code="DATING", intro=True)
        book.name = "Notes on Dating"
        edition.books.append(book)

    period, missing = None, []
    for row in order:
        if "period" in row:
            period = row["period"]
            continue
        path = by_code.pop(row["code"], None)
        if path is None:
            missing.append(row["name"])
            continue
        book = parse_book(path, code=row["code"])
        note = notes.get(row["code"], {})
        book.name, book.period = row["name"], period
        book.scholarly_date = row.get("scholarly_date")
        book.traditional_date = row.get("traditional_date")
        book.dating_summary = note.get("scholarly_date")
        book.dating_note = note.get("note")
        book.earliest_manuscript = note.get("earliest_manuscript")
        edition.books.append(book)

    if missing:
        print(f"  Note: no file for {len(missing)} book(s): " + ", ".join(missing))
    for code, path in by_code.items():
        book = parse_book(path, code=code)
        book.name = APOCRYPHA.get(code, code)
        book.period = "Deuterocanonical books" if code in APOCRYPHA else "Other books"
        edition.books.append(book)
    return edition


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
    """Build every edition folder under source_root into out_dir + editions.json."""
    source_root, out_dir = Path(source_root), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for folder in sorted(p for p in source_root.iterdir() if p.is_dir()):
        if not discover(folder):
            continue
        info = edition_info(folder)
        print(f"{folder.name}: {info['abbreviation']} ({info['name']})")
        edition = build_edition(folder, data, info)
        version = write_sqlite(edition, out_dir / f"{info['id']}.sqlite")
        verses = sum(len(b.verses) for b in edition.books)
        print(f"  -> {len(edition.books)} books, {verses} verses, version {version}")
        manifest.append({**info, "file": f"{info['id']}.sqlite", "version": version})

    ids = [m["id"] for m in manifest]
    if len(ids) != len(set(ids)):
        sys.exit("Two editions have the same id; set a unique id in edition.yaml")
    (out_dir / "editions.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    for stale in out_dir.glob("*.sqlite"):          # drop editions that no longer exist
        if stale.name not in {m["file"] for m in manifest}:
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
