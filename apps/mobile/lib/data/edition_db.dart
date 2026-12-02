import 'dart:io';

import 'package:flutter/services.dart' show rootBundle;
import 'package:path/path.dart' as p;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:sqflite/sqflite.dart';

import 'models.dart';

/// Read-only access to the bundled edition.sqlite (built by core/build.py).
class EditionDb {
  EditionDb._(this._db);
  final Database _db;

  /// Copies the bundled database to app storage the first time, and again
  /// whenever assets/edition_version.txt changes.
  static Future<EditionDb> open() async {
    final dir = await getDatabasesPath();
    final path = p.join(dir, 'edition.sqlite');
    final prefs = await SharedPreferences.getInstance();
    final bundled =
        (await rootBundle.loadString('assets/edition_version.txt')).trim();

    if (prefs.getString('edition_version') != bundled ||
        !await File(path).exists()) {
      await Directory(dir).create(recursive: true);
      final data = await rootBundle.load('assets/edition.sqlite');
      await File(path).writeAsBytes(
        data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes),
        flush: true,
      );
      await prefs.setString('edition_version', bundled);
    }
    return EditionDb._(await openDatabase(path, readOnly: true));
  }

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
      SELECT v.book_id AS book_id, b.name AS name, v.chapter AS chapter,
             v.number AS number, v.label AS label,
             snippet(verses_fts, char(1), char(2), '…', -1, 14) AS snip
      FROM verses_fts
      JOIN verses v ON v.id = verses_fts.docid
      JOIN books b ON b.id = v.book_id
      WHERE verses_fts MATCH ?
      ORDER BY b.ord, v.id
      LIMIT ?
      ''',
      [match, limit],
    );
    return rows.map(SearchHit.fromMap).toList();
  }
}
