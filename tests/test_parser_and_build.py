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


# ---------------------------------------------------------------- XML importers
import shutil  # noqa: E402

from core.importers import load_xml, smarten  # noqa: E402

XML = ROOT / "tests/fixtures/xml"


def test_zefania_like_xml():
    r = load_xml(XML / "zefania_sample.xml")
    assert r.fmt == "generic" and r.biblename == "DEMOZEF"
    assert [b.code for b in r.books] == ["GEN", "JHN", "PSA"]          # bnumber/name -> USFM codes
    gen = r.books[0]
    assert gen.verses[0].heading == "The Beginning"
    v2 = gen.verses[1]
    assert v2.text == "And the earth was <i>without</i> form[[fn:a]], and void."
    assert v2.notes[0].reference == "1:2" and "waste" in v2.notes[0].text


def test_typography():
    assert smarten("He said, `Ye shall not'--and it's so") == "He said, ‘Ye shall not’—and it’s so"


def test_osis_container_verses():
    r = load_xml(XML / "osis_container.xml")
    assert r.fmt == "osis" and r.biblename == "DEMOOSIS" and r.title == "Demo OSIS Bible"
    assert [b.code for b in r.books] == ["PSA", "JHN"]
    ps = r.books[0]
    assert ps.verses[0].heading == "A Psalm of David" and ps.verses[0].poetry
    assert ps.verses[0].text == "The LORD is my <i>own</i> shepherd;"
    assert ps.verses[1].notes[0].text == "Or rest" and "[[fn:a]]" in ps.verses[1].text
    john = r.books[1]
    assert not john.verses[0].notes                       # cross-reference notes are dropped
    assert john.verses[0].para_start and not john.verses[1].para_start


def test_osis_milestone_verses():
    r = load_xml(XML / "osis_milestone.xml")
    gen = r.books[0]
    assert [v.number for v in gen.verses] == [1, 2]
    assert gen.verses[1].text == "The earth was <i>formless</i> and empty."


def test_xml_that_is_not_a_bible_gives_a_clear_error(tmp_path):
    bad = tmp_path / "x.xml"
    bad.write_text("<root><thing/></root>")
    try:
        load_xml(bad)
    except ValueError as e:
        assert "no Bible books" in str(e)
    else:
        raise AssertionError("expected ValueError")


def test_each_whole_bible_xml_is_its_own_edition(tmp_path):
    src = tmp_path / "source" / "xml"
    src.mkdir(parents=True)
    shutil.copy(XML / "whole_a.xml", src / "Alpha Bible.xml")
    shutil.copy(XML / "whole_b.xml", src / "Beta Bible.xml")
    (src / "Beta Bible.yaml").write_text("abbreviation: BTA\nname: Beta Version\nlayout: flow\n")
    manifest = build_all(tmp_path / "source", ROOT / "data", tmp_path / "out")
    assert [(m["id"], m["abbreviation"], m["name"]) for m in manifest] == [
        ("wholea", "WHOLEA", "Alpha Bible"), ("bta", "BTA", "Beta Version")]
    a = sqlite3.connect(tmp_path / "out" / "wholea.sqlite")
    # verse-per-line is the default for XML with no paragraph info; apostrophes are curled
    assert a.execute("SELECT COUNT(*) FROM verses WHERE para_start=1 AND chapter=1 AND book_id>2").fetchone()[0] > 3
    assert "verse 1’s text" in a.execute("SELECT text FROM verses WHERE number=1 LIMIT 1 OFFSET 5").fetchone()[0]
    b = sqlite3.connect(tmp_path / "out" / "bta.sqlite")
    flags = b.execute("SELECT para_start FROM verses WHERE book_id IN (SELECT id FROM books WHERE code='EXO') ORDER BY id").fetchall()
    assert [f[0] for f in flags] == [1, 0, 0]              # layout: flow -> only the first verse starts a paragraph
    rows = {r[0]: r[1:] for r in a.execute("SELECT code, canon_ord, testament FROM books")}
    assert rows["GEN"] == (1, "OT") and "DATING" in rows
