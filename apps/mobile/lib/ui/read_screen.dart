import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../data/edition_db.dart';
import '../data/models.dart';
import '../state/app_state.dart';
import 'picker_page.dart';
import 'widgets/edition_sheet.dart';
import 'widgets/notes_sheet.dart';
import 'widgets/verse_text.dart';

/// The main screen: [ John 3 v ] [ LEB v ] in the app bar, chapters you swipe.
///
/// On a desktop: Left/Right arrows change chapter, Ctrl/Cmd+F opens Search, the
/// chapter is kept to a readable width, and the app bar has previous/next buttons.
class ReadScreen extends StatelessWidget {
  const ReadScreen({super.key, this.onSearch, this.onSettings});

  /// Switches the shell to the Search tab (Ctrl/Cmd+F).
  final VoidCallback? onSearch;

  /// Switches the shell to the Settings tab (to choose favourite versions).
  final VoidCallback? onSettings;

  Future<void> _openSheet(BuildContext context, AppState s,
      {int tab = 0, String? highlight}) async {
    final book = s.book;
    if (book == null) return;
    final notes = await s.db.notes(book.id, s.chapter);
    if (!context.mounted) return;
    await showNotesSheet(
      context,
      book: book,
      chapter: s.chapter,
      notes: notes,
      initialTab: tab,
      highlight: highlight,
    );
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final book = s.book;
    if (book == null) {
      return const Scaffold(body: Center(child: Text('No books in this edition')));
    }
    final reference = book.isPreface ? book.name : '${book.name} ${s.chapter}';

    final wide = MediaQuery.sizeOf(context).width >= 720;
    final previous = s.previousOf(book.code, s.chapter);
    final next = s.nextOf(book.code, s.chapter);
    void step(ChapterRef? ref) {
      if (ref != null) s.goTo(ref.code, ref.chapter);
    }

    Widget pager = ChapterPager(
      key: ValueKey('${s.edition.id}:${book.code}'),
      db: s.db,
      book: book,
      chapter: s.chapter,
      highlightVerse: s.highlightVerse,
      onNote: (label) => _openSheet(context, s, highlight: label),
    );
    if (wide) {
      pager = Center(
        child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 780), child: pager),
      );
    }

    final scaffold = Scaffold(
      appBar: AppBar(
        titleSpacing: 8,
        title: Row(
          children: [
            Flexible(
              child: FilledButton.tonal(
                style:
                    FilledButton.styleFrom(visualDensity: VisualDensity.compact),
                onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(builder: (_) => const PickerPage())),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Flexible(
                        child: Text(reference, overflow: TextOverflow.ellipsis)),
                    const Icon(Icons.arrow_drop_down, size: 20),
                  ],
                ),
              ),
            ),
            const SizedBox(width: 8),
            Flexible(
              child: Tooltip(
                message: s.edition.name,
                child: FilledButton.tonal(
                  style: FilledButton.styleFrom(
                      visualDensity: VisualDensity.compact),
                  onPressed: () =>
                      showEditionSheet(context, onManage: onSettings),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Flexible(
                          child: Text(s.edition.name,
                              overflow: TextOverflow.ellipsis)),
                      const Icon(Icons.arrow_drop_down, size: 20),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
        actions: [
          if (wide) ...[
            IconButton(
              tooltip: 'Previous chapter',
              icon: const Icon(Icons.chevron_left),
              onPressed: previous == null ? null : () => step(previous),
            ),
            IconButton(
              tooltip: 'Next chapter',
              icon: const Icon(Icons.chevron_right),
              onPressed: next == null ? null : () => step(next),
            ),
          ],
          IconButton(
            tooltip: 'Footnotes',
            icon: const Icon(Icons.format_list_numbered),
            onPressed: () => _openSheet(context, s),
          ),
          if (book.hasDating)
            IconButton(
              tooltip: 'Dating',
              icon: const Icon(Icons.history_edu_outlined),
              onPressed: () => _openSheet(context, s, tab: 1),
            ),
          PopupMenuButton<double>(
            tooltip: 'Text size',
            icon: const Icon(Icons.text_fields),
            onSelected: s.setFontScale,
            itemBuilder: (_) => const [
              PopupMenuItem(value: 0.85, child: Text('Small')),
              PopupMenuItem(value: 1.0, child: Text('Medium')),
              PopupMenuItem(value: 1.2, child: Text('Large')),
              PopupMenuItem(value: 1.45, child: Text('Extra large')),
            ],
          ),
        ],
      ),
      body: pager,
    );

    return CallbackShortcuts(
      bindings: {
        const SingleActivator(LogicalKeyboardKey.arrowLeft): () => step(previous),
        const SingleActivator(LogicalKeyboardKey.arrowRight): () => step(next),
        if (onSearch != null) ...{
          const SingleActivator(LogicalKeyboardKey.keyF, control: true): onSearch!,
          const SingleActivator(LogicalKeyboardKey.keyF, meta: true): onSearch!,
        },
      },
      child: Focus(autofocus: true, child: scaffold),
    );
  }
}

/// Swipe between the chapters of one book. Recreated when the book or the
/// version changes (see the key above).
class ChapterPager extends StatefulWidget {
  const ChapterPager({
    super.key,
    required this.db,
    required this.book,
    required this.chapter,
    required this.onNote,
    this.highlightVerse,
  });

  final EditionDb db;
  final BookInfo book;
  final int chapter;
  final int? highlightVerse;
  final void Function(String label) onNote;

  @override
  State<ChapterPager> createState() => _ChapterPagerState();
}

class _ChapterPagerState extends State<ChapterPager> {
  late final PageController _controller =
      PageController(initialPage: _pageFor(widget.chapter));

  int get _pageCount => widget.book.isPreface
      ? 1
      : (widget.book.chapterCount < 1 ? 1 : widget.book.chapterCount);
  int _pageFor(int chapter) => widget.book.isPreface ? 0 : chapter - 1;
  int _chapterFor(int page) => widget.book.isPreface ? 0 : page + 1;

  @override
  void didUpdateWidget(ChapterPager old) {
    super.didUpdateWidget(old);
    // The picker (or a footer button) moved us to another chapter of this book.
    if (old.chapter != widget.chapter) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        final page = _pageFor(widget.chapter);
        if (_controller.hasClients && _controller.page?.round() != page) {
          _controller.jumpToPage(page);
        }
      });
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    return PageView.builder(
      controller: _controller,
      itemCount: _pageCount,
      onPageChanged: (page) => state.setChapter(_chapterFor(page)),
      itemBuilder: (context, page) {
        final chapter = _chapterFor(page);
        return ChapterView(
          key: ValueKey('${widget.book.id}:$chapter'),
          db: widget.db,
          book: widget.book,
          chapter: chapter,
          highlightVerse:
              chapter == widget.chapter ? widget.highlightVerse : null,
          onNote: widget.onNote,
          previous: state.previousOf(widget.book.code, chapter),
          next: state.nextOf(widget.book.code, chapter),
          onNavigate: (ref) => state.goTo(ref.code, ref.chapter),
          nameOf: state.bookName,
        );
      },
    );
  }
}

class ChapterView extends StatefulWidget {
  const ChapterView({
    super.key,
    required this.db,
    required this.book,
    required this.chapter,
    required this.onNote,
    required this.onNavigate,
    required this.nameOf,
    this.previous,
    this.next,
    this.highlightVerse,
  });

  final EditionDb db;
  final BookInfo book;
  final int chapter;
  final int? highlightVerse;
  final void Function(String label) onNote;
  final void Function(ChapterRef) onNavigate;
  final String Function(String code) nameOf;
  final ChapterRef? previous;
  final ChapterRef? next;

  @override
  State<ChapterView> createState() => _ChapterViewState();
}

class _ChapterViewState extends State<ChapterView> {
  late final Future<List<VerseRow>> _future;
  final Map<int, GlobalKey> _verseKeys = {};

  @override
  void initState() {
    super.initState();
    _future = widget.db.verses(widget.book.id, widget.chapter).then((rows) {
      _scrollToHighlight();
      return rows;
    });
  }

  void _scrollToHighlight() {
    final target = widget.highlightVerse;
    if (target == null) return;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final ctx = _verseKeys[target]?.currentContext;
      if (ctx != null) {
        Scrollable.ensureVisible(
          ctx,
          alignment: 0.2,
          duration: const Duration(milliseconds: 300),
        );
      }
    });
  }

  Widget _footer() {
    String label(ChapterRef r) => '${widget.nameOf(r.code)} ${r.chapter}';
    final prev = widget.previous;
    final next = widget.next;
    return Padding(
      padding: const EdgeInsets.only(top: 16),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          if (prev != null)
            TextButton.icon(
              onPressed: () => widget.onNavigate(prev),
              icon: const Icon(Icons.chevron_left),
              label: Text(label(prev)),
            )
          else
            const SizedBox.shrink(),
          if (next != null)
            TextButton(
              onPressed: () => widget.onNavigate(next),
              child: Row(children: [Text(label(next)), const Icon(Icons.chevron_right)]),
            ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final scale = context.watch<AppState>().fontScale;
    final theme = Theme.of(context);
    final base = theme.textTheme.bodyLarge!.copyWith(
      fontSize: 18 * scale,
      height: 1.55,
      fontFamily: 'serif',
    );

    return FutureBuilder<List<VerseRow>>(
      future: _future,
      builder: (context, snapshot) {
        if (snapshot.hasError) {
          return Center(child: Text('Could not load: ${snapshot.error}'));
        }
        if (!snapshot.hasData) {
          return const Center(child: CircularProgressIndicator());
        }

        final children = <Widget>[];
        var paragraph = <InlineSpan>[];

        void flush() {
          if (paragraph.isEmpty) return;
          children.add(Padding(
            padding: EdgeInsets.only(bottom: 10 * scale),
            child: Text.rich(TextSpan(children: paragraph), style: base),
          ));
          paragraph = <InlineSpan>[];
        }

        for (final v in snapshot.data!) {
          final heading = v.heading;
          if (heading != null && heading.isNotEmpty) {
            flush();
            children.add(Padding(
              padding: EdgeInsets.only(top: 8 * scale, bottom: 6 * scale),
              child: Text(
                heading,
                style: base.copyWith(
                    fontSize: 16 * scale, fontWeight: FontWeight.w700),
              ),
            ));
          }

          final highlighted = v.number == widget.highlightVerse;
          final spans = <InlineSpan>[
            if (v.label.isNotEmpty)
              WidgetSpan(
                alignment: PlaceholderAlignment.top,
                child: Padding(
                  key: _verseKeys.putIfAbsent(v.number, () => GlobalKey()),
                  padding: const EdgeInsets.only(right: 3),
                  child: Text(
                    v.label,
                    style: TextStyle(
                      fontSize: 11 * scale,
                      fontWeight: FontWeight.bold,
                      color: theme.colorScheme.primary,
                    ),
                  ),
                ),
              ),
            ...markupSpans(
              v.text,
              base,
              onNote: widget.onNote,
              noteColor: theme.colorScheme.primary,
              background:
                  highlighted ? theme.colorScheme.secondaryContainer : null,
            ),
          ];

          if (widget.book.isPreface) {
            flush();
            children.add(Padding(
              padding: EdgeInsets.only(bottom: 12 * scale),
              child: Text.rich(TextSpan(children: spans), style: base),
            ));
          } else if (v.poetry) {
            flush();
            children.add(Padding(
              padding: EdgeInsets.only(left: 20, bottom: 4 * scale),
              child: Text.rich(TextSpan(children: spans), style: base),
            ));
          } else {
            if (v.paraStart) flush();
            paragraph.addAll(spans);
            paragraph.add(const TextSpan(text: ' '));
          }
        }
        flush();
        if (!widget.book.isPreface) children.add(_footer());

        // SelectionArea: drag (mouse) or long-press (touch) to select text,
        // then Copy from the menu or Ctrl/Cmd+C.
        return SelectionArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(20, 12, 20, 40),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: children,
            ),
          ),
        );
      },
    );
  }
}
