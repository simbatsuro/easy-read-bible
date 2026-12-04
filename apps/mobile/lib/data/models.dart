enum BookOrder { canonical, chronological }

/// One Bible version (LEB, NRSV, ...) as listed in assets/editions/editions.json.
class EditionMeta {
  const EditionMeta({
    required this.id,
    required this.abbreviation,
    required this.name,
    required this.copyright,
    required this.file,
    required this.version,
  });

  final String id;
  final String abbreviation;
  final String name;
  final String copyright;
  final String file;
  final String version;

  factory EditionMeta.fromJson(Map<String, dynamic> j) => EditionMeta(
        id: j['id'] as String,
        abbreviation: j['abbreviation'] as String,
        name: j['name'] as String,
        copyright: (j['copyright'] as String?) ?? '',
        file: j['file'] as String,
        version: j['version'] as String,
      );
}

class ChapterRef {
  const ChapterRef(this.code, this.chapter);
  final String code;
  final int chapter;
}

class BookInfo {
  const BookInfo({
    required this.id,
    required this.code,
    required this.name,
    required this.kind,
    required this.chapterCount,
    required this.ord,
    required this.canonOrd,
    required this.testament,
    this.period,
    this.scholarlyDate,
    this.traditionalDate,
    this.datingSummary,
    this.datingNote,
    this.earliestManuscript,
  });

  final int id; // row id inside one edition's database
  final String code; // USFM code (GEN, JHN, ...): the same in every edition
  final String name;
  final String kind; // 'book' | 'preface'
  final int chapterCount;
  final int ord; // chronological print order
  final int canonOrd; // standard order (0 for front matter)
  final String testament; // OT | NT | AP | FRONT
  final String? period;
  final String? scholarlyDate;
  final String? traditionalDate;
  final String? datingSummary;
  final String? datingNote;
  final String? earliestManuscript;

  bool get isPreface => kind == 'preface';

  bool get hasDating =>
      _has(datingSummary) ||
      _has(datingNote) ||
      _has(earliestManuscript) ||
      _has(traditionalDate);

  static bool _has(String? s) => s != null && s.trim().isNotEmpty;

  factory BookInfo.fromMap(Map<String, Object?> m) => BookInfo(
        id: m['id'] as int,
        code: m['code'] as String,
        name: m['name'] as String,
        kind: m['kind'] as String,
        chapterCount: (m['chapter_count'] as int?) ?? 0,
        ord: (m['ord'] as int?) ?? 0,
        canonOrd: (m['canon_ord'] as int?) ?? 0,
        testament: (m['testament'] as String?) ?? 'FRONT',
        period: m['period'] as String?,
        scholarlyDate: m['scholarly_date'] as String?,
        traditionalDate: m['traditional_date'] as String?,
        datingSummary: m['dating_summary'] as String?,
        datingNote: m['dating_note'] as String?,
        earliestManuscript: m['earliest_manuscript'] as String?,
      );
}

class VerseRow {
  const VerseRow({
    required this.id,
    required this.chapter,
    required this.number,
    required this.label,
    required this.text,
    required this.poetry,
    required this.paraStart,
    this.heading,
  });

  final int id;
  final int chapter;
  final int number;
  final String label;
  final String text; // inline markup, see ui/markup.dart
  final bool poetry;
  final bool paraStart;
  final String? heading;

  factory VerseRow.fromMap(Map<String, Object?> m) => VerseRow(
        id: m['id'] as int,
        chapter: m['chapter'] as int,
        number: m['number'] as int,
        label: (m['label'] as String?) ?? '',
        text: (m['text'] as String?) ?? '',
        poetry: (m['poetry'] as int?) == 1,
        paraStart: (m['para_start'] as int?) == 1,
        heading: m['heading'] as String?,
      );
}

class NoteRow {
  const NoteRow({
    required this.label,
    required this.reference,
    required this.text,
    required this.verse,
  });

  final String label;
  final String reference;
  final String text;
  final int verse;

  factory NoteRow.fromMap(Map<String, Object?> m) => NoteRow(
        label: m['label'] as String,
        reference: (m['reference'] as String?) ?? '',
        text: (m['text'] as String?) ?? '',
        verse: (m['verse'] as int?) ?? 0,
      );
}

class SearchHit {
  const SearchHit({
    required this.code,
    required this.bookName,
    required this.chapter,
    required this.number,
    required this.label,
    required this.snippet,
  });

  final String code;
  final String bookName;
  final int chapter;
  final int number;
  final String label;
  final String snippet; // matches wrapped in \u0001 ... \u0002

  factory SearchHit.fromMap(Map<String, Object?> m) => SearchHit(
        code: m['code'] as String,
        bookName: m['name'] as String,
        chapter: m['chapter'] as int,
        number: m['number'] as int,
        label: (m['label'] as String?) ?? '',
        snippet: (m['snip'] as String?) ?? '',
      );
}
