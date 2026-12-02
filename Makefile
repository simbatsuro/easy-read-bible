PY ?= python3

# Real edition: put your .sfm files in source/usfm/ first.
pdf:
	$(PY) renderers/pdf/sfm_to_pdf.py source/usfm build/bible.pdf

# Try it on the dummy fixtures.
demo:
	$(PY) renderers/pdf/sfm_to_pdf.py tests/fixtures/usfm build/demo.pdf

test:
	$(PY) -m pytest -q tests

# Not built yet - see docs/ARCHITECTURE.md
docx epub html:
	@echo "renderers/$@ is a stub; see docs/ARCHITECTURE.md"; exit 1

clean:
	rm -f build/*.pdf build/*.json build/*.sqlite

.PHONY: pdf demo test docx epub html clean
