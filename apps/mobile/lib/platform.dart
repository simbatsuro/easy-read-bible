import 'dart:io' show Platform;

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:path_provider/path_provider.dart';
import 'package:sqflite/sqflite.dart';

/// Linux and Windows use SQLite through FFI (see main.dart); Android, iOS and
/// macOS use the native sqflite plugin.
bool get usesSqfliteFfi => !kIsWeb && (Platform.isLinux || Platform.isWindows);

bool get isDesktop =>
    !kIsWeb && (Platform.isLinux || Platform.isMacOS || Platform.isWindows);

/// Where the copied edition databases live: the per-user application data
/// folder on Linux/Windows (e.g. ~/.local/share/...), sqflite's own folder
/// everywhere else.
Future<String> databaseDirectory() async {
  if (usesSqfliteFfi) {
    return (await getApplicationSupportDirectory()).path;
  }
  return getDatabasesPath();
}
