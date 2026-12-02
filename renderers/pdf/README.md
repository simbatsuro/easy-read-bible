# PDF renderer

`sfm_to_pdf.py` is the current, working script (unchanged). Run it directly:

    python3 renderers/pdf/sfm_to_pdf.py source/usfm build/bible.pdf

or use `make pdf` / `make demo` from the project root.

Print layout lives here and stays here: the three-column page, per-page
footnote placement, running headers, contents and even-page starts. Once
core/ exists this renderer reads the Edition instead of raw USFM.
