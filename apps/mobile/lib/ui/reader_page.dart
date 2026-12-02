import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../data/edition_db.dart';
import '../data/models.dart';
import '../state/reader_state.dart';
import 'widgets/notes_sheet.dart';
import 'widgets/verse_text.dart';

/// Swipe left/right between the chapters of one book.
class ReaderPage extends StatefulWidget {
  const ReaderPage({
    super.key,
    required this.book,
    required this.chapter,
    this.highlightVerse,
  });

  final BookInfo book;
  final int chapter; // 0 for front matter
  final int? highlightVerse;

  @override
  State<ReaderPage> createState() => _ReaderPageState();
}

class _ReaderPageState extends State<ReaderPage> {
  late final PageController _controller;
  late int _chapter;

  BookInfo get _book => widget.book;
  int get _pageCount => _book.isPreface ? 1 : _book.chapterCount;
  int _pageFor(int chapter) => _book.isPreface ? 0 : chapter - 1;
  int _chapterFor(int page) => _book.isPreface ? 0 : page + 1;

  @override
  void initState() {
    super.initState();
    _chapter = widget.chapter;
    _controller = PageController(initialPage: _pageFor(_chapter));
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) {
        context.read<ReaderState>().setPosition(_book.id, _chapter);
      }
    });
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _openSheet({int tab = 0, String? highlight}) async {
    final db = context.read<EditionDb>();
    final notes = await db.notes(_book.id, _chapter);
    if (!mounted) return;
    await showNotesSheet(
      context,
      book: _book,
      chapter: _chapter,
      notes: notes,
      initialTab: tab,
      highlight: highlight,
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(_book.isPreface ? _book.name : '${_book.name} $_chapter'),
        actions: [
          IconButton(
            tooltip: 'Footnotes',
            icon: const Icon(Icons.format_list_numbered),
            onPressed: () => _openSheet(),
          ),
          if (_book.hasDating)
            IconButton(
              tooltip: 'Dating',
              icon: const Icon(Icons.history_edu_outlined),
              onPressed: () => _openSheet(tab: 1),
            ),
          PopupMenuButton<double>(
            tooltip: 'Text size',
            icon: const Icon(Icons.text_fields),
            onSelected: context.read<ReaderState>().setFontScale,
            itemBuilder: (_) => const [
              PopupMenuItem(value: 0.85, child: Text('Small')),
              PopupMenuItem(value: 1.0, child: Text('Medium')),
              PopupMenuItem(value: 1.2, child: Text('Large')),
              PopupMenuItem(value: 1.45, child: Text('Extra large')),
            ],
          ),
        ],
      ),
      body: PageView.builder(
        controller: _controller,
        itemCount: _pageCount,
        onPageChanged: (page) {
          setState(() => _chapter = _chapterFor(page));
          context.read<ReaderState>().setPosition(_book.id, _chapter);
        },
        itemBuilder: (context, page) {
          final chapter = _chapterFor(page);
          return ChapterView(
            key: ValueKey('${_book.id}:$chapter'),
            book: _book,
            chapter: chapter,
            highlightVerse:
                chapter == widget.chapter ? widget.highlightVerse : null,
            onNote: (label) => _openSheet(highlight: label),
          );
        },
      ),
    );
  }
}

class _ChapterData {
  const _ChapterData(this.verses);
  final List<VerseRow> verses;
}

class ChapterView extends StatefulWidget {
  const ChapterView({
    super.key,
    required this.book,
    required this.chapter,
    required this.onNote,
    this.highlightVerse,
  });

  final BookInfo book;
  final int chapter;
  final int? highlightVerse;
  final void Function(String label) onNote;

  @override
  State<ChapterView> createState() => _ChapterViewState();
}

class _ChapterViewState extends State<ChapterView> {
  late final Future<_ChapterData> _future;
  final Map<int, GlobalKey> _verseKeys = {};

  @override
  void initState() {
    super.initState();
    final db = context.read<EditionDb>();
    _future = db
        .verses(widget.book.id, widget.chapter)
        .then(_ChapterData.new)
        .then((data) {
      _scrollToHighlight();
      return data;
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

  @override
  Widget build(BuildContext context) {
    final scale = context.watch<ReaderState>().fontScale;
    final theme = Theme.of(context);
    final base = theme.textTheme.bodyLarge!.copyWith(
      fontSize: 18 * scale,
      height: 1.55,
      fontFamily: 'serif',
    );

    return FutureBuilder<_ChapterData>(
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

        for (final v in snapshot.data!.verses) {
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

        return SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 40),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: children,
          ),
        );
      },
    );
  }
}
