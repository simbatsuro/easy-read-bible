import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../data/models.dart';
import '../state/app_state.dart';

/// Go to a passage: Book -> Chapter -> Verse (the usual Bible-app flow).
class PickerPage extends StatefulWidget {
  const PickerPage({super.key});

  @override
  State<PickerPage> createState() => _PickerPageState();
}

class _PickerPageState extends State<PickerPage>
    with SingleTickerProviderStateMixin {
  late final TabController _tabs = TabController(length: 3, vsync: this);
  late String _code;
  late int _chapter;

  @override
  void initState() {
    super.initState();
    final s = context.read<AppState>();
    _code = s.bookCode;
    _chapter = s.chapter < 1 ? 1 : s.chapter;
  }

  @override
  void dispose() {
    _tabs.dispose();
    super.dispose();
  }

  void _finish(String code, int chapter, {int? verse}) {
    context.read<AppState>().goTo(code, chapter, verse: verse);
    Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final book = s.books.where((b) => b.code == _code).firstOrNull;

    return Scaffold(
      appBar: AppBar(
        title: Text('Go to  ·  ${s.edition.name}', overflow: TextOverflow.ellipsis),
        bottom: TabBar(
          controller: _tabs,
          tabs: const [Tab(text: 'Book'), Tab(text: 'Chapter'), Tab(text: 'Verse')],
        ),
      ),
      body: TabBarView(
        controller: _tabs,
        children: [
          _BookTab(
            selected: _code,
            onPick: (b) {
              if (b.isPreface) return _finish(b.code, 0);
              setState(() {
                _code = b.code;
                _chapter = 1;
              });
              _tabs.animateTo(b.chapterCount <= 1 ? 2 : 1);
            },
          ),
          _ChapterTab(
            book: book,
            selected: _chapter,
            onPick: (n) {
              setState(() => _chapter = n);
              _tabs.animateTo(2);
            },
          ),
          _VerseTab(
            key: ValueKey('${s.edition.id}:$_code:$_chapter'),
            book: book,
            chapter: _chapter,
            onWholeChapter: () => _finish(_code, _chapter),
            onVerse: (v) => _finish(_code, _chapter, verse: v),
          ),
        ],
      ),
    );
  }
}

const _groupTitles = {
  'FRONT': 'Front matter',
  'OT': 'Old Testament',
  'NT': 'New Testament',
  'AP': 'Deuterocanonical / Apocrypha',
};

class _BookTab extends StatelessWidget {
  const _BookTab({required this.selected, required this.onPick});
  final String selected;
  final void Function(BookInfo) onPick;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final theme = Theme.of(context);
    final rows = <Widget>[
      Padding(
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
        child: SegmentedButton<BookOrder>(
          segments: const [
            ButtonSegment(value: BookOrder.canonical, label: Text('Standard order')),
            ButtonSegment(value: BookOrder.chronological, label: Text('Chronological')),
          ],
          selected: {s.order},
          onSelectionChanged: (set) => s.setOrder(set.first),
        ),
      ),
    ];

    String? group;
    for (final b in s.orderedBooks) {
      final title = b.isPreface
          ? 'Front matter'
          : (s.order == BookOrder.canonical
              ? (_groupTitles[b.testament] ?? 'Other books')
              : (b.period ?? 'Other books'));
      if (title != group) {
        group = title;
        rows.add(Padding(
          padding: const EdgeInsets.fromLTRB(16, 18, 16, 4),
          child: Text(title,
              style: theme.textTheme.titleSmall
                  ?.copyWith(color: theme.colorScheme.primary)),
        ));
      }
      rows.add(ListTile(
        dense: true,
        selected: b.code == selected,
        title: Text(b.name),
        subtitle: s.order == BookOrder.chronological &&
                (b.scholarlyDate ?? '').isNotEmpty
            ? Text(b.scholarlyDate!)
            : null,
        onTap: () => onPick(b),
      ));
    }
    return ListView(children: rows);
  }
}

class _ChapterTab extends StatelessWidget {
  const _ChapterTab(
      {required this.book, required this.selected, required this.onPick});
  final BookInfo? book;
  final int selected;
  final void Function(int) onPick;

  @override
  Widget build(BuildContext context) {
    final b = book;
    if (b == null || b.isPreface) {
      return const Center(child: Text('Choose a book first'));
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
          child: Text(b.name, style: Theme.of(context).textTheme.titleMedium),
        ),
        Expanded(
          child: GridView.builder(
            padding: const EdgeInsets.all(16),
            gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
              maxCrossAxisExtent: 64,
              mainAxisSpacing: 8,
              crossAxisSpacing: 8,
            ),
            itemCount: b.chapterCount,
            itemBuilder: (context, i) {
              final n = i + 1;
              final style = FilledButton.styleFrom(padding: EdgeInsets.zero);
              return n == selected
                  ? FilledButton(
                      style: style,
                      onPressed: () => onPick(n),
                      child: Text('$n'),
                    )
                  : FilledButton.tonal(
                      style: style,
                      onPressed: () => onPick(n),
                      child: Text('$n'),
                    );
            },
          ),
        ),
      ],
    );
  }
}

class _VerseTab extends StatefulWidget {
  const _VerseTab({
    super.key,
    required this.book,
    required this.chapter,
    required this.onWholeChapter,
    required this.onVerse,
  });

  final BookInfo? book;
  final int chapter;
  final VoidCallback onWholeChapter;
  final void Function(int) onVerse;

  @override
  State<_VerseTab> createState() => _VerseTabState();
}

class _VerseTabState extends State<_VerseTab> {
  Future<List<int>>? _future;

  @override
  void initState() {
    super.initState();
    final b = widget.book;
    if (b != null && !b.isPreface) {
      _future = context.read<AppState>().db.verseNumbers(b.id, widget.chapter);
    }
  }

  @override
  Widget build(BuildContext context) {
    final b = widget.book;
    if (b == null || b.isPreface || _future == null) {
      return const Center(child: Text('Choose a book and chapter first'));
    }
    return FutureBuilder<List<int>>(
      future: _future,
      builder: (context, snapshot) {
        final verses = snapshot.data ?? const <int>[];
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
              child: Row(
                children: [
                  Expanded(
                    child: Text('${b.name} ${widget.chapter}',
                        style: Theme.of(context).textTheme.titleMedium),
                  ),
                  FilledButton(
                    onPressed: widget.onWholeChapter,
                    child: const Text('Read chapter'),
                  ),
                ],
              ),
            ),
            Expanded(
              child: GridView.builder(
                padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                  maxCrossAxisExtent: 64,
                  mainAxisSpacing: 8,
                  crossAxisSpacing: 8,
                ),
                itemCount: verses.length,
                itemBuilder: (context, i) => FilledButton.tonal(
                  style: FilledButton.styleFrom(padding: EdgeInsets.zero),
                  onPressed: () => widget.onVerse(verses[i]),
                  child: Text('${verses[i]}'),
                ),
              ),
            ),
          ],
        );
      },
    );
  }
}
