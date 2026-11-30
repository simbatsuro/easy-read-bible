
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer


def clean_usfm(text):
    # Remove footnotes and cross-references
    text = re.sub(r'\\f\s.*?\\f\*', '', text)
    text = re.sub(r'\\x\s.*?\\x\*', '', text)

    # Keep the word, remove USFM word attributes
    text = re.sub(r'\\w\s+(.*?)\|.*?\\w\*', r'\1', text)

    # Remove formatting markers, retaining their content
    text = re.sub(r'\\[a-zA-Z]+\d*\*?', '', text)

    # Remove special quotation markers
    text = text.replace('⸤', '').replace('⸥', '')

    return ' '.join(text.split()).strip()


def superscript(number):
    return f'<super rise="4" size="7">{escape(number)}</super>'


def convert(input_file, output_file):
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'BookTitle',
        parent=styles['Title'],
        fontSize=20,
        leading=25,
        spaceAfter=14
    )

    chapter_style = ParagraphStyle(
        'Chapter',
        parent=styles['BodyText'],
        fontSize=10,
        leading=15,
        spaceBefore=6
    )

    prose_style = ParagraphStyle(
        'Prose',
        parent=styles['BodyText'],
        fontSize=10,
        leading=15,
        spaceAfter=7
    )

    poetry_style = ParagraphStyle(
        'Poetry',
        parent=styles['BodyText'],
        fontSize=10,
        leading=15,
        leftIndent=18,
        spaceAfter=2
    )

    story = []
    prose = []
    current_chapter = None

    def flush_prose():
        if prose:
            content = ' '.join(prose).strip()
            if content:
                story.append(Paragraph(content, prose_style))
            prose.clear()

    def add_verse(number, text, poetry=False):
        text = clean_usfm(text)

        if not text:
            return

        marker = ''

        # Print the chapter number only alongside verse 1
        if number == '1' and current_chapter:
            marker += superscript(current_chapter)

        marker += superscript(number)
        verse_content = f'{marker} {escape(text)}'

        if poetry:
            flush_prose()
            story.append(Paragraph(verse_content, poetry_style))
        else:
            prose.append(verse_content)

    with open(input_file, encoding='utf-8') as f:
        lines = f.readlines()

    for raw_line in lines:
        line = raw_line.strip()

        if not line:
            continue

        # Book title
        if re.match(r'\\mt\d*\s', line):
            flush_prose()
            title = clean_usfm(line)
            if title:
                story.append(Paragraph(escape(title), title_style))
            continue

        # Chapter number
        chapter = re.match(r'\\c\s+(\d+)', line)
        if chapter:
            flush_prose()
            current_chapter = chapter.group(1)
            story.append(Spacer(1, 4))
            continue

        # Omit section headings entirely
        if re.match(r'\\s\d*\s', line):
            continue

        # Poetry markers: \q, \q1, \q2, etc. and \sd0
        poetry_match = re.match(r'\\(q\d*|sd0)\s*(.*)', line)

        if poetry_match:
            marker, content = poetry_match.groups()

            verse = re.match(r'\\v\s+(\d+)\s*(.*)', content)
            if verse:
                number, text = verse.groups()
                add_verse(number, text, poetry=True)
            else:
                flush_prose()
                text = clean_usfm(content)
                if text:
                    story.append(Paragraph(
                        escape(text),
                        poetry_style
                    ))
            continue

        # Verse marker
        verse = re.match(r'\\v\s+(\d+)\s*(.*)', line)
        if verse:
            number, text = verse.groups()
            add_verse(number, text)
            continue

        # Paragraph markers: start a new prose paragraph
        if re.match(r'\\(p|m|pi\d*|mi|nb)\b', line):
            flush_prose()
            content = re.sub(r'^\\[a-zA-Z]+\d*\s*', '', line)
            text = clean_usfm(content)
            if text:
                prose.append(escape(text))
            continue

        # Ignore other structural markers, retain ordinary text
        text = clean_usfm(line)
        if text:
            prose.append(escape(text))

    flush_prose()

    pdf = SimpleDocTemplate(
        output_file,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm
    )

    pdf.build(story)
    print(f'Created: {output_file}')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print('Usage: python3 sfm_to_pdf.py input.sfm output.pdf')
        sys.exit(1)

    convert(sys.argv[1], sys.argv[2])
