import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../state/app_state.dart';
import 'read_screen.dart';
import 'search_page.dart';

/// Read | Search tabs. The reader is the home screen, like other Bible apps.
class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _tab = 0;

  @override
  Widget build(BuildContext context) {
    final editionId = context.select<AppState, String>((s) => s.edition.id);
    return Scaffold(
      body: IndexedStack(
        index: _tab,
        children: [
          const ReadScreen(),
          // New search state per version, so results never show the wrong text.
          Scaffold(
            appBar: AppBar(title: const Text('Search')),
            body: SearchPage(
              key: ValueKey(editionId),
              onOpenReader: () => setState(() => _tab = 0),
            ),
          ),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.menu_book_outlined), label: 'Read'),
          NavigationDestination(icon: Icon(Icons.search), label: 'Search'),
        ],
      ),
    );
  }
}
