import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Last reading position and text size, persisted between launches.
class ReaderState extends ChangeNotifier {
  ReaderState._(this._prefs) {
    _fontScale = _prefs.getDouble('fontScale') ?? 1.0;
    _bookId = _prefs.getInt('bookId');
    _chapter = _prefs.getInt('chapter') ?? 1;
  }

  static Future<ReaderState> load() async =>
      ReaderState._(await SharedPreferences.getInstance());

  final SharedPreferences _prefs;
  late double _fontScale;
  int? _bookId;
  late int _chapter;

  double get fontScale => _fontScale;
  int? get bookId => _bookId;
  int get chapter => _chapter;

  void setPosition(int bookId, int chapter) {
    if (_bookId == bookId && _chapter == chapter) return;
    _bookId = bookId;
    _chapter = chapter;
    _prefs.setInt('bookId', bookId);
    _prefs.setInt('chapter', chapter);
    notifyListeners();
  }

  void setFontScale(double value) {
    _fontScale = value;
    _prefs.setDouble('fontScale', value);
    notifyListeners();
  }
}
