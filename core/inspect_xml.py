"""Check what the importer makes of an XML Bible.

    python -m core.inspect_xml "path/to/Bible.xml"

Prints the detected format, the books found (with chapter/verse/note counts),
anything it could not identify, and a sample verse - so you can see at a glance
whether a file will import correctly.
"""
import sys

from .importers import load_xml, smarten


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 1
    result = load_xml(argv[1])
    total_v = sum(len(b.verses) for b in result.books)
    print(f"format: {result.fmt}    name in file: {result.biblename or '-'}    title: {result.title or '-'}")
    print(f"{len(result.books)} books, {total_v} verses"
          + ("   (whole Bible: becomes its own version)" if len(result.books) >= 20
             else "   (partial: grouped with the other files in its folder)"))
    for b in result.books:
        notes = sum(len(v.notes) for v in b.verses)
        print(f"  {b.code}  {b.chapter_count:>3} ch  {len(b.verses):>5} v" + (f"  {notes} notes" if notes else ""))
    for w in result.warnings:
        print("  WARNING:", w)
    first = result.books[0]
    sample = first.verses[0]
    print(f"\nsample ({first.code} {sample.chapter}:{sample.label}):")
    print("  raw:     ", sample.text)
    print("  as shown:", smarten(sample.text))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
