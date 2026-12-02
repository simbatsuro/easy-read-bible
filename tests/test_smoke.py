"""Smoke test: the PDF renderer builds a combined PDF from the dummy fixtures."""
import subprocess
import sys
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def test_pdf_builds_from_fixtures(tmp_path):
    out = tmp_path / "demo.pdf"
    subprocess.run(
        [sys.executable, str(ROOT / "renderers/pdf/sfm_to_pdf.py"),
         str(ROOT / "tests/fixtures/usfm"), str(out)],
        check=True, capture_output=True,
    )
    reader = PdfReader(str(out))
    assert len(reader.pages) >= 8
    titles = [o.title for o in reader.outline]
    assert "Contents" in titles and "Genesis" in titles


def test_data_files_load():
    import yaml
    order = yaml.safe_load((ROOT / "data/book_order.yaml").read_text(encoding="utf-8"))
    notes = yaml.safe_load((ROOT / "data/dating_notes.yaml").read_text(encoding="utf-8"))
    assert sum("code" in row for row in order) == 66
    assert len(notes) == 66
