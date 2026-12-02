import 'package:flutter/material.dart';

import '../../data/models.dart';
import 'verse_text.dart';

/// Bottom sheet with two tabs: the chapter's footnotes, and the book's dating.
Future<void> showNotesSheet(
  BuildContext context, {
  required BookInfo book,
  required int chapter,
  required List<NoteRow> notes,
  int initialTab = 0,
  String? highlight,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    builder: (context) => DraggableScrollableSheet(
      expand: false,
      initialChildSize: 0.6,
      minChildSize: 0.3,
      maxChildSize: 0.95,
      builder: (context, scroll) => DefaultTabController(
        length: 2,
        initialIndex: initialTab,
        child: Column(
          children: [
            const TabBar(tabs: [Tab(text: 'Footnotes'), Tab(text: 'Dating')]),
            Expanded(
              child: TabBarView(
                children: [
                  _FootnotesTab(
                      notes: notes, controller: scroll, highlight: highlight),
                  _DatingTab(book: book),
                ],
              ),
            ),
          ],
        ),
      ),
    ),
  );
}

class _FootnotesTab extends StatelessWidget {
  const _FootnotesTab(
      {required this.notes, required this.controller, this.highlight});

  final List<NoteRow> notes;
  final ScrollController controller;
  final String? highlight;

  @override
  Widget build(BuildContext context) {
    if (notes.isEmpty) {
      return ListView(
        controller: controller,
        padding: const EdgeInsets.all(24),
        children: const [Text('No footnotes in this chapter.')],
      );
    }
    final theme = Theme.of(context);
    final base = theme.textTheme.bodyMedium!;
    return ListView.builder(
      controller: controller,
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      itemCount: notes.length,
      itemBuilder: (context, i) {
        final n = notes[i];
        final selected = n.label == highlight;
        return Container(
          margin: const EdgeInsets.only(bottom: 8),
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            color:
                selected ? theme.colorScheme.secondaryContainer : null,
            borderRadius: BorderRadius.circular(8),
          ),
          child: Text.rich(TextSpan(children: [
            TextSpan(
                text: '${n.label}.  ${n.reference}  ',
                style: base.copyWith(fontWeight: FontWeight.bold)),
            ...markupSpans(n.text, base),
          ])),
        );
      },
    );
  }
}

class _DatingTab extends StatelessWidget {
  const _DatingTab({required this.book});
  final BookInfo book;

  @override
  Widget build(BuildContext context) {
    if (!book.hasDating) {
      return const Padding(
        padding: EdgeInsets.all(24),
        child: Text('No dating information for this book.'),
      );
    }
    final theme = Theme.of(context);
    Widget label(String text) => Padding(
          padding: const EdgeInsets.only(top: 16, bottom: 4),
          child: Text(text,
              style: theme.textTheme.labelLarge
                  ?.copyWith(color: theme.colorScheme.primary)),
        );

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
      children: [
        if (book.period != null) label(book.period!),
        label('Scholarly dating'),
        if ((book.datingSummary ?? '').isNotEmpty)
          Text(book.datingSummary!, style: theme.textTheme.titleMedium),
        if ((book.datingNote ?? '').isNotEmpty) ...[
          const SizedBox(height: 6),
          Text(book.datingNote!),
        ],
        if ((book.earliestManuscript ?? '').isNotEmpty) ...[
          label('Earliest manuscript'),
          Text(book.earliestManuscript!),
        ],
        if ((book.traditionalDate ?? '').isNotEmpty) ...[
          label('Traditional dating (counter-argument)'),
          Text(book.traditionalDate!),
        ],
        const SizedBox(height: 16),
        Text(
          'Scholarly notes summarised from Wikipedia, "Dating the Bible" (CC BY-SA).',
          style: theme.textTheme.bodySmall,
        ),
      ],
    );
  }
}
