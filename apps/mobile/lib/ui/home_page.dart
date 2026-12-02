import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../data/edition_db.dart';
import '../data/models.dart';
import '../state/reader_state.dart';
import 'chapter_picker_page.dart';
import 'reader_page.dart';
import 'search_page.dart';

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  int _tab = 0;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(_tab == 0 ? 'Books' : 'Search')),
      body: IndexedStack(
        index: _tab,
        children: const [_BooksTab(), SearchPage()],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.menu_book_outlined), label: 'Books'),
          NavigationDestination(icon: Icon(Icons.search), label: 'Search'),
        ],
      ),
    );
  }
}

class _BooksTab extends StatefulWidget {
  const _BooksTab();

  @override
  State<_BooksTab> createState() => _BooksTabState();
}

class _BooksTabState extends State<_BooksTab> {
  late final Future<List<BookInfo>> _books;

  @override
  void initState() {
    super.initState();
    _books = context.read<EditionDb>().books();
  }

  void _openBook(BookInfo book) {
    final single = book.isPreface || book.chapterCount <= 1;
    Navigator.of(context).push(MaterialPageRoute<void>(
      builder: (_) => single
          ? ReaderPage(book: book, chapter: book.isPreface ? 0 : 1)
          : ChapterPickerPage(book: book),
    ));
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return FutureBuilder<List<BookInfo>>(
      future: _books,
      builder: (context, snapshot) {
        if (snapshot.hasError) {
          return Center(child: Text('Could not load books: ${snapshot.error}'));
        }
        if (!snapshot.hasData) {
          return const Center(child: CircularProgressIndicator());
        }
        final books = snapshot.data!;
        final state = context.watch<ReaderState>();
        final last = books.where((b) => b.id == state.bookId).firstOrNull;

        final rows = <Widget>[];
        if (last != null) {
          rows.add(Card(
            margin: const EdgeInsets.fromLTRB(12, 12, 12, 4),
            child: ListTile(
              leading: const Icon(Icons.play_circle_outline),
              title: Text(last.isPreface
                  ? 'Continue: ${last.name}'
                  : 'Continue: ${last.name} ${state.chapter}'),
              onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(
                builder: (_) => ReaderPage(
                    book: last, chapter: last.isPreface ? 0 : state.chapter),
              )),
            ),
          ));
        }

        String? group;
        for (final book in books) {
          final name = book.period ?? 'Front matter';
          if (name != group) {
            group = name;
            rows.add(Padding(
              padding: const EdgeInsets.fromLTRB(16, 20, 16, 4),
              child: Text(name,
                  style: theme.textTheme.titleSmall
                      ?.copyWith(color: theme.colorScheme.primary)),
            ));
          }
          rows.add(ListTile(
            title: Text(book.name),
            subtitle: (book.scholarlyDate ?? '').isEmpty
                ? null
                : Text(book.scholarlyDate!),
            onTap: () => _openBook(book),
          ));
        }
        return ListView(children: rows);
      },
    );
  }
}
