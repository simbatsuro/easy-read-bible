import 'package:sqflite/sqflite.dart';

import 'models.dart';

/// Read-only access to one edition's database (built by core/build.py).
class EditionDb {
  EditionDb._(this._db);
  final Database _db;

  /// Uses the global databaseFactory, which main() points at the FFI
  /// implementation on Linux/Windows.
  static Future<EditionDb> openFile(String path) async => EditionDb._(
      await databaseFactory.openDatabase(path,
          options: OpenDatabaseOptions(readOnly: true)));

  Future<List<BookInfo>> books() async {
    final rows = await _db.query('books', orderBy: 'ord');
    return rows.map(BookInfo.fromMap).toList();
  }

  Future<List<VerseRow>> verses(int bookId, int chapter) async {
    final rows = await _db.query(
      'verses',
      where: 'book_id = ? AND chapter = ?',
      whereArgs: [bookId, chapter],
      orderBy: 'id',
    );
    return rows.map(VerseRow.fromMap).toList();
  }

  /// Verse numbers present in a chapter (for the Verse tab of the picker).
  Future<List<int>> verseNumbers(int bookId, int chapter) async {
    final rows = await _db.rawQuery(
      'SELECT DISTINCT number FROM verses WHERE book_id = ? AND chapter = ? ORDER BY number',
      [bookId, chapter],
    );
    return rows.map((r) => r['number'] as int).toList();
  }

  Future<List<NoteRow>> notes(int bookId, int chapter) async {
    final rows = await _db.query(
      'notes',
      where: 'book_id = ? AND chapter = ?',
      whereArgs: [bookId, chapter],
      orderBy: 'id',
    );
    return rows.map(NoteRow.fromMap).toList();
  }

  /// Full-text search (FTS4). Every word is a prefix match, all words required.
  Future<List<SearchHit>> search(String query, {int limit = 200}) async {
    final tokens = RegExp(r'[\p{L}\p{N}]+', unicode: true)
        .allMatches(query.toLowerCase())
        .map((m) => m.group(0)!)
        .toList();
    if (tokens.isEmpty) return const [];
    final match = tokens.map((t) => '$t*').join(' ');

    final rows = await _db.rawQuery(
      '''
      SELECT b.code AS code, b.name AS name, v.chapter AS chapter,
             v.number AS number, v.label AS label,
             snippet(verses_fts, char(1), char(2), '…', -1, 14) AS snip
      FROM verses_fts
      JOIN verses v ON v.id = verses_fts.docid
      JOIN books b ON b.id = v.book_id
      WHERE verses_fts MATCH ?
      ORDER BY b.canon_ord, b.ord, v.id
      LIMIT ?
      ''',
      [match, limit],
    );
    return rows.map(SearchHit.fromMap).toList();
  }
}
