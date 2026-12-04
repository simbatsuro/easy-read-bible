import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.build import build_all, build_edition, edition_info, write_sqlite  # noqa: E402
from core.parser import parse_book  # noqa: E402

FIX = ROOT / "tests/fixtures/usfm"
SRC = ROOT / "tests/fixtures/source"


def test_extended_and_nested_notes():
    book = parse_book(FIX / "59 DUMMY[B]EDITION.sfm")
    notes = {n.label: n for v in book.verses for n in v.notes}
    assert len(notes) == 6
    assert notes["a"].text.startswith("Here “<i>because</i>”")
    assert notes["c"].text == "A quotation from Lev 19:18"
    assert notes["d"].text == "A quotation from Exod 20:14; Deut 5:18"
    assert "<i>circumstance</i>" in notes["e"].text


def test_verse_markup_and_poetry():
    book = parse_book(FIX / "59 DUMMY[B]EDITION.sfm")
    v3 = next(v for v in book.verses if v.chapter == 1 and v.number == 3)
    assert v3.text.startswith("<i>because you</i>[[fn:a]] know")
    v6 = next(v for v in book.verses if v.chapter == 4 and v.number == 6)
    assert "\n" in v6.text and "[[fn:" in v6.text
    assert book.chapter_count == 4


def test_edition_info_inferred_and_explicit():
    assert edition_info(SRC / "demo-a")["abbreviation"] == "DEMA"
    inferred = edition_info(FIX)                       # no edition.yaml in this folder
    assert inferred["name"] == "DUMMY" and inferred["id"] == "dummy"


def test_single_edition_sqlite(tmp_path):
    edition = build_edition(SRC / "demo-a", ROOT / "data")
    names = [b.name for b in edition.books]
    assert names[0] == "Dummy Edition" and names[1] == "Notes on Dating"
    assert names.index("Psalms") < names.index("Matthew") < names.index("Revelation")
    out = tmp_path / "e.sqlite"
    write_sqlite(edition, out)
    db = sqlite3.connect(out)
    rows = {r[0]: r[1:] for r in db.execute("SELECT code, canon_ord, testament, ord FROM books")}
    assert rows["GEN"][:2] == (1, "OT") and rows["REV"][:2] == (66, "NT")
    assert rows["FRT"][:2] == (0, "FRONT") and rows["DATING"][:2] == (0, "FRONT")
    # canonical and chronological orders differ (Psalms prints after Genesis here, James before Matthew)
    assert rows["JAS"][2] < rows["MAT"][2]
    hits = db.execute(
        "SELECT v.chapter, v.number FROM verses_fts JOIN verses v ON v.id = verses_fts.docid "
        "WHERE verses_fts MATCH 'tomorrow*'").fetchall()
    assert hits == [(4, 14)]
    assert dict(db.execute("SELECT key, value FROM meta"))["abbreviation"] == "DEMA"


def test_build_all_makes_one_db_per_edition(tmp_path):
    manifest = build_all(SRC, ROOT / "data", tmp_path)
    assert [m["abbreviation"] for m in manifest] == ["DEMA", "DEMB"]
    assert json.loads((tmp_path / "editions.json").read_text())[1]["file"] == "demob.sqlite"
    b = sqlite3.connect(tmp_path / "demob.sqlite")
    texts = " ".join(r[0] for r in b.execute("SELECT text FROM verses"))
    assert "the LORD" in texts and " God " not in texts
