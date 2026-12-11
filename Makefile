PY ?= python3

# ---- PDF -------------------------------------------------------------------
# Real edition: put your .sfm files in source/usfm/ first.
pdf:
	$(PY) renderers/pdf/sfm_to_pdf.py source/usfm build/bible.pdf

demo:
	$(PY) renderers/pdf/sfm_to_pdf.py tests/fixtures/usfm build/demo.pdf

# ---- Databases for the apps (one per Bible version) ------------------------
# Every folder under source/ with .sfm/.usfm files becomes a version in the app.
app-data:
	$(PY) -m core.build --all source data apps/mobile/assets/editions

# Same, from the two dummy versions in tests/fixtures/source (what ships in the zip).
demo-db:
	$(PY) -m core.build --all tests/fixtures/source data apps/mobile/assets/editions

# ---- Desktop apps (run each on its own OS; see apps/mobile/README.md) ---------
desktop-macos:
	scripts/package_macos.sh

desktop-linux:
	scripts/package_linux_deb.sh

# Set the visible app name ("Easy Read Bible") in the generated platform folders.
branding:
	scripts/apply_branding.sh

# Check what the importer makes of an XML Bible:  make inspect FILE="source/xml/My Bible.xml"
inspect:
	$(PY) -m core.inspect_xml "$(FILE)"

test:
	$(PY) -m pytest -q tests

# Not built yet - see docs/ARCHITECTURE.md
docx epub html:
	@echo "renderers/$@ is a stub; see docs/ARCHITECTURE.md"; exit 1

clean:
	rm -f build/*.pdf

.PHONY: pdf demo app-data demo-db inspect desktop-macos desktop-linux branding test docx epub html clean
