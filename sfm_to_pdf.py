
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak
)

def clean_usfm(text):
    # Remove footnotes and cross-references
    text = re.sub(r'\\f\s.*?\\f\*', '', text)
    text = re.sub(r'\\x\s.*?\\x\*', '', text)

    # Keep the actual word, discard USFM word attributes
    text = re.sub(r'\\w\s+(.*?)\|.*?\\w\*', r'\1', text)

    # Remove formatting markers but retain their content
    text = re.sub(r'\\[a-zA-Z]+\*?', '', text)

    # Remove special USFM quotation brackets
    text = text.replace('⸤', '').replace('⸥', '')

    return ' '.join(text.split()).strip()


def convert(input_file, output_file):
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'BookTitle', parent=styles['Title'],
        fontSize=20, spaceAfter=12
    )
    heading_style = ParagraphStyle(
        'Heading', parent=styles['Heading2'],
        fontSize=14, spaceBefore=10, spaceAfter=6
    )
    verse_style = ParagraphStyle(
        'Verse', parent=styles['BodyText'],
        fontSize=10, leading=15, spaceAfter=5
    )

    story = []
    book_title = Path(input_file).stem

    with open(input_file, encoding='utf-8') as f:
        lines = f.readlines()

    for line in lines:
        line = line.strip()

        if not line:
            continue

        # Book title
        if line.startswith('\\mt'):
            title = clean_usfm(line)
            story.append(Paragraph(escape(title), title_style))
            continue

        # Chapter
        chapter = re.match(r'\\c\s+(\d+)', line)
        if chapter:
            if story:
                story.append(PageBreak())
            story.append(Paragraph(
                f"Chapter {chapter.group(1)}", heading_style
            ))
            continue

        # Section heading
        if re.match(r'\\s\d', line):
            heading = clean_usfm(line)
            if heading:
                story.append(Paragraph(
                    escape(heading), heading_style
                ))
            continue

        # Verse
        verse = re.match(r'\\v\s+(\d+)\s*(.*)', line)
        if verse:
            number, text = verse.groups()
            text = clean_usfm(text)

            if text:
                story.append(Paragraph(
                    f"<b>{number}</b> {escape(text)}",
                    verse_style
                ))
            continue

        # Other text lines
        text = clean_usfm(line)
        if text:
            story.append(Paragraph(escape(text), verse_style))

    pdf = SimpleDocTemplate(
        output_file,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm
    )

    pdf.build(story)
    print(f"Created: {output_file}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python sfm_to_pdf.py input.sfm output.pdf")
        sys.exit(1)

    convert(sys.argv[1], sys.argv[2])
