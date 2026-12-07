import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../state/app_state.dart';
import 'read_screen.dart';
import 'search_page.dart';

/// Read | Search. A navigation rail on wide windows (desktop, tablet), a bottom
/// bar on phones. The reader is the home screen, like other Bible apps.
class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _tab = 0;

  void _select(int i) => setState(() => _tab = i);

  @override
  Widget build(BuildContext context) {
    final editionId = context.select<AppState, String>((s) => s.edition.id);

    final pages = IndexedStack(
      index: _tab,
      children: [
        ReadScreen(onSearch: () => _select(1)),
        // New search state per version, so results never show the wrong text.
        Scaffold(
          appBar: AppBar(title: const Text('Search')),
          body: SearchPage(
            key: ValueKey(editionId),
            onOpenReader: () => _select(0),
          ),
        ),
      ],
    );

    return LayoutBuilder(builder: (context, constraints) {
      if (constraints.maxWidth >= 720) {
        return Scaffold(
          body: Row(
            children: [
              NavigationRail(
                selectedIndex: _tab,
                onDestinationSelected: _select,
                labelType: NavigationRailLabelType.all,
                destinations: const [
                  NavigationRailDestination(
                      icon: Icon(Icons.menu_book_outlined), label: Text('Read')),
                  NavigationRailDestination(
                      icon: Icon(Icons.search), label: Text('Search')),
                ],
              ),
              const VerticalDivider(width: 1),
              Expanded(child: pages),
            ],
          ),
        );
      }
      return Scaffold(
        body: pages,
        bottomNavigationBar: NavigationBar(
          selectedIndex: _tab,
          onDestinationSelected: _select,
          destinations: const [
            NavigationDestination(
                icon: Icon(Icons.menu_book_outlined), label: 'Read'),
            NavigationDestination(icon: Icon(Icons.search), label: 'Search'),
          ],
        ),
      );
    });
  }
}
