import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../data/models.dart';
import '../state/app_state.dart';

/// Settings: choose which Bible versions are favourites (shown in the reader's
/// version menu), and the text size.
class SettingsPage extends StatefulWidget {
  const SettingsPage({super.key});

  @override
  State<SettingsPage> createState() => _SettingsPageState();
}

class _SettingsPageState extends State<SettingsPage> {
  String _filter = '';

  bool _matches(EditionMeta e) {
    if (_filter.isEmpty) return true;
    final q = _filter.toLowerCase();
    return e.name.toLowerCase().contains(q) ||
        e.abbreviation.toLowerCase().contains(q);
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final theme = Theme.of(context);
    final shown = s.editions.where(_matches).toList();

    return Scaffold(
      appBar: AppBar(title: const Text('Settings')),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 780),
          child: ListView(
            children: [
              ListTile(
                title: const Text('Text size'),
                trailing: SegmentedButton<double>(
                  showSelectedIcon: false,
                  segments: const [
                    ButtonSegment(value: 0.85, label: Text('S')),
                    ButtonSegment(value: 1.0, label: Text('M')),
                    ButtonSegment(value: 1.2, label: Text('L')),
                    ButtonSegment(value: 1.45, label: Text('XL')),
                  ],
                  selected: {s.fontScale},
                  emptySelectionAllowed: true,
                  onSelectionChanged: (v) {
                    if (v.isNotEmpty) s.setFontScale(v.first);
                  },
                ),
              ),
              const Divider(),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
                child: Text('Favourite Bible versions',
                    style: theme.textTheme.titleMedium),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
                child: Text(
                  '${s.favourites.length} of ${s.editions.length} selected. '
                  'Favourites appear in the version menu on the Read screen.',
                  style: theme.textTheme.bodySmall,
                ),
              ),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                child: TextField(
                  decoration: const InputDecoration(
                    prefixIcon: Icon(Icons.search),
                    hintText: 'Find a version',
                    border: OutlineInputBorder(),
                    isDense: true,
                  ),
                  onChanged: (v) => setState(() => _filter = v.trim()),
                ),
              ),
              const SizedBox(height: 8),
              for (final e in shown)
                CheckboxListTile(
                  value: s.isFavourite(e),
                  onChanged: (_) => s.toggleFavourite(e),
                  title: Text(e.name),
                  subtitle: e.id == s.edition.id
                      ? const Text('Reading now')
                      : (e.copyright.isEmpty
                          ? null
                          : Text(e.copyright,
                              maxLines: 1, overflow: TextOverflow.ellipsis)),
                ),
              if (shown.isEmpty)
                const Padding(
                  padding: EdgeInsets.all(24),
                  child: Center(child: Text('No versions match')),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
