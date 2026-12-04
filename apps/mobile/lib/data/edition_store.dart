import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart' show rootBundle;
import 'package:path/path.dart' as p;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:sqflite/sqflite.dart';

import 'edition_db.dart';
import 'models.dart';

/// Knows which Bible versions are bundled (assets/editions/editions.json) and
/// opens their databases on demand. A database is copied to app storage the
/// first time, and again whenever its version hash in editions.json changes.
class EditionStore {
  EditionStore._(this.editions);
  final List<EditionMeta> editions;
  final Map<String, EditionDb> _open = {};

  static Future<EditionStore> load() async {
    final raw = await rootBundle.loadString('assets/editions/editions.json');
    final list = (jsonDecode(raw) as List).cast<Map<String, dynamic>>();
    return EditionStore._(list.map(EditionMeta.fromJson).toList());
  }

  Future<EditionDb> open(EditionMeta meta) async {
    final cached = _open[meta.id];
    if (cached != null) return cached;

    final dir = await getDatabasesPath();
    final path = p.join(dir, 'edition_${meta.id}.sqlite');
    final prefs = await SharedPreferences.getInstance();
    final key = 'edition_version_${meta.id}';

    if (prefs.getString(key) != meta.version || !await File(path).exists()) {
      await Directory(dir).create(recursive: true);
      final data = await rootBundle.load('assets/editions/${meta.file}');
      await File(path).writeAsBytes(
        data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes),
        flush: true,
      );
      await prefs.setString(key, meta.version);
    }
    final db = await EditionDb.openFile(path);
    _open[meta.id] = db;
    return db;
  }
}
