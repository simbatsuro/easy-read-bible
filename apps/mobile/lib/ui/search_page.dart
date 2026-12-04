import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../data/models.dart';
import '../state/app_state.dart';

class SearchPage extends StatefulWidget {
  const SearchPage({super.key, required this.onOpenReader});

  /// Called after a result is tapped, so the shell can switch to the Read tab.
  final VoidCallback onOpenReader;

  @override
  State<SearchPage> createState() => _SearchPageState();
}

class _SearchPageState extends State<SearchPage> {
  final _controller = TextEditingController();
  Timer? _debounce;
  List<SearchHit> _hits = const [];
  bool _busy = false;
  String _lastQuery = '';

  @override
  void dispose() {
    _debounce?.cancel();
    _controller.dispose();
    super.dispose();
  }

  void _onChanged(String text) {
    setState(() {}); // refresh the clear button
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 300), () => _run(text));
  }

  Future<void> _run(String text) async {
    final query = text.trim();
    if (query.isEmpty) {
      setState(() {
        _hits = const [];
        _lastQuery = '';
      });
      return;
    }
    final db = context.read<AppState>().db;
    setState(() => _busy = true);
    final hits = await db.search(query);
    if (!mounted) return;
    setState(() {
      _hits = hits;
      _lastQuery = query;
      _busy = false;
    });
  }

  TextSpan _snippet(String snippet) {
    final parts = <TextSpan>[];
    var pos = 0;
    for (final m in RegExp('\u0001(.*?)\u0002').allMatches(snippet)) {
      if (m.start > pos) parts.add(TextSpan(text: snippet.substring(pos, m.start)));
      parts.add(TextSpan(
          text: m.group(1), style: const TextStyle(fontWeight: FontWeight.bold)));
      pos = m.end;
    }
    if (pos < snippet.length) parts.add(TextSpan(text: snippet.substring(pos)));
    return TextSpan(children: parts);
  }

  void _open(SearchHit hit) {
    context
        .read<AppState>()
        .goTo(hit.code, hit.chapter, verse: hit.chapter == 0 ? null : hit.number);
    widget.onOpenReader();
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.all(12),
          child: TextField(
            controller: _controller,
            textInputAction: TextInputAction.search,
            onChanged: _onChanged,
            onSubmitted: _run,
            decoration: InputDecoration(
              hintText: 'Search ${context.watch<AppState>().edition.abbreviation}',
              prefixIcon: const Icon(Icons.search),
              border: const OutlineInputBorder(),
              suffixIcon: _controller.text.isEmpty
                  ? null
                  : IconButton(
                      icon: const Icon(Icons.clear),
                      onPressed: () {
                        _controller.clear();
                        _run('');
                      },
                    ),
            ),
          ),
        ),
        if (_busy) const LinearProgressIndicator(),
        Expanded(
          child: _hits.isEmpty
              ? Center(
                  child: Text(_lastQuery.isEmpty
                      ? 'Type a word or phrase'
                      : 'No results for "$_lastQuery"'),
                )
              : ListView.separated(
                  itemCount: _hits.length,
                  separatorBuilder: (_, __) => const Divider(height: 1),
                  itemBuilder: (context, i) {
                    final hit = _hits[i];
                    final ref = hit.chapter == 0
                        ? hit.bookName
                        : '${hit.bookName} ${hit.chapter}:${hit.label}';
                    return ListTile(
                      title: Text(ref),
                      subtitle: Text.rich(_snippet(hit.snippet),
                          maxLines: 3, overflow: TextOverflow.ellipsis),
                      onTap: () => _open(hit),
                    );
                  },
                ),
        ),
      ],
    );
  }
}
