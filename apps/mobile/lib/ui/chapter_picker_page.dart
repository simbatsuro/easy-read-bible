import 'package:flutter/material.dart';

import '../data/models.dart';
import 'reader_page.dart';

class ChapterPickerPage extends StatelessWidget {
  const ChapterPickerPage({super.key, required this.book});
  final BookInfo book;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(book.name)),
      body: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if ((book.scholarlyDate ?? '').isNotEmpty)
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
              child: Text(book.scholarlyDate!,
                  style: theme.textTheme.bodyMedium
                      ?.copyWith(fontStyle: FontStyle.italic)),
            ),
          Expanded(
            child: GridView.builder(
              padding: const EdgeInsets.all(16),
              gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                maxCrossAxisExtent: 64,
                mainAxisSpacing: 8,
                crossAxisSpacing: 8,
              ),
              itemCount: book.chapterCount,
              itemBuilder: (context, i) {
                final chapter = i + 1;
                return FilledButton.tonal(
                  style: FilledButton.styleFrom(padding: EdgeInsets.zero),
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) =>
                          ReaderPage(book: book, chapter: chapter),
                    ),
                  ),
                  child: Text('$chapter'),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}
