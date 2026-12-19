import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../data/edition_db.dart';
import '../data/edition_store.dart';
import '../data/models.dart';

/// Which version, book, chapter and text size are in use. The position is kept
/// as a book code (JHN) + chapter, so switching version keeps your place.
class AppState extends ChangeNotifier {
  AppState._(this._store, this._prefs);

  static Future<AppState> load() async {
    final store = await EditionStore.load();
    if (store.editions.isEmpty) {
      throw StateError(
          'No editions found in assets/editions/editions.json. Run `make app-data`.');
    }
    final state = AppState._(store, await SharedPreferences.getInstance());
    await state._init();
    return state;
  }

  final EditionStore _store;
  final SharedPreferences _prefs;

  late EditionMeta edition;
  late EditionDb db;
  List<BookInfo> books = const [];
  String bookCode = '';
  int chapter = 1;
  int? highlightVerse;
  double fontScale = 1.0;
  BookOrder order = BookOrder.canonical;

  /// Versions starred in Settings; only these appear in the reader's version menu.
  Set<String> favourites = {};

  List<EditionMeta> get editions => _store.editions;

  /// The reader's version menu: the starred versions in list order, plus the
  /// one being read (so it never disappears from the menu while in use).
  List<EditionMeta> get menuEditions => editions
      .where((e) => favourites.contains(e.id) || e.id == edition.id)
      .toList();

  bool isFavourite(EditionMeta e) => favourites.contains(e.id);

  void toggleFavourite(EditionMeta e) {
    if (!favourites.remove(e.id)) favourites.add(e.id);
    _prefs.setStringList('favouriteEditions', favourites.toList());
    notifyListeners();
  }

  BookInfo? get book {
    for (final b in books) {
      if (b.code == bookCode) return b;
    }
    return null;
  }

  Future<void> _init() async {
    fontScale = _prefs.getDouble('fontScale') ?? 1.0;
    order = _prefs.getString('order') == 'chronological'
        ? BookOrder.chronological
        : BookOrder.canonical;
    final savedId = _prefs.getString('editionId');
    final meta = editions.firstWhere((e) => e.id == savedId,
        orElse: () => editions.first);
    await _openEdition(
        meta, _prefs.getString('bookCode'), _prefs.getInt('chapter') ?? 1);
    final known = editions.map((e) => e.id).toSet();
    favourites = (_prefs.getStringList('favouriteEditions') ?? [meta.id])
        .where(known.contains)
        .toSet();
  }

  Future<void> _openEdition(
      EditionMeta meta, String? wantCode, int wantChapter) async {
    final opened = await _store.open(meta);
    final list = await opened.books();

    BookInfo? target;
    for (final b in list) {
      if (b.code == wantCode) target = b;
    }
    target ??= _firstReadable(list);

    edition = meta;
    db = opened;
    books = list;
    bookCode = target.code;
    chapter = _clampChapter(target, wantChapter);
    highlightVerse = null;
  }

  BookInfo _firstReadable(List<BookInfo> list) {
    final canonical = _canonicalBooks(list);
    return canonical.isNotEmpty ? canonical.first : list.first;
  }

  int _clampChapter(BookInfo b, int wanted) {
    if (b.isPreface) return 0;
    final max = b.chapterCount < 1 ? 1 : b.chapterCount;
    return wanted < 1 ? 1 : (wanted > max ? max : wanted);
  }

  List<BookInfo> _canonicalBooks(List<BookInfo> list) =>
      list.where((b) => !b.isPreface).toList()
        ..sort((a, b) => a.canonOrd.compareTo(b.canonOrd));

  /// Books in the order the picker shows them: front matter first, then
  /// either the standard order or the chronological order.
  List<BookInfo> get orderedBooks {
    final front = books.where((b) => b.isPreface).toList()
      ..sort((a, b) => a.ord.compareTo(b.ord));
    final rest = books.where((b) => !b.isPreface).toList()
      ..sort((a, b) => order == BookOrder.canonical
          ? a.canonOrd.compareTo(b.canonOrd)
          : a.ord.compareTo(b.ord));
    return [...front, ...rest];
  }

  void _save() {
    _prefs.setString('editionId', edition.id);
    _prefs.setString('bookCode', bookCode);
    _prefs.setInt('chapter', chapter);
  }

  Future<void> switchEdition(EditionMeta meta) async {
    if (meta.id == edition.id) return;
    await _openEdition(meta, bookCode, chapter);
    _save();
    notifyListeners();
  }

  void goTo(String code, int newChapter, {int? verse}) {
    final target = books.where((b) => b.code == code).firstOrNull;
    if (target == null) return;
    bookCode = code;
    chapter = _clampChapter(target, newChapter);
    highlightVerse = verse;
    _save();
    notifyListeners();
  }

  /// Called when the user swipes to another chapter of the same book.
  void setChapter(int newChapter) {
    if (newChapter == chapter) return;
    chapter = newChapter;
    highlightVerse = null;
    _save();
    notifyListeners();
  }

  ChapterRef? previousOf(String code, int ch) {
    final list = _canonicalBooks(books);
    final i = list.indexWhere((b) => b.code == code);
    if (i < 0) return null;
    if (ch > 1) return ChapterRef(code, ch - 1);
    if (i == 0) return null;
    final prev = list[i - 1];
    return ChapterRef(prev.code, prev.chapterCount < 1 ? 1 : prev.chapterCount);
  }

  ChapterRef? nextOf(String code, int ch) {
    final list = _canonicalBooks(books);
    final i = list.indexWhere((b) => b.code == code);
    if (i < 0) return null;
    if (ch < list[i].chapterCount) return ChapterRef(code, ch + 1);
    if (i + 1 >= list.length) return null;
    return ChapterRef(list[i + 1].code, 1);
  }

  String bookName(String code) =>
      books.where((b) => b.code == code).firstOrNull?.name ?? code;

  void setFontScale(double value) {
    fontScale = value;
    _prefs.setDouble('fontScale', value);
    notifyListeners();
  }

  void setOrder(BookOrder value) {
    order = value;
    _prefs.setString('order', value.name);
    notifyListeners();
  }
}
