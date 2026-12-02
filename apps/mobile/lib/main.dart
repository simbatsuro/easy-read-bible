import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'data/edition_db.dart';
import 'state/reader_state.dart';
import 'ui/home_page.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const BibleApp());
}

class BibleApp extends StatefulWidget {
  const BibleApp({super.key});

  @override
  State<BibleApp> createState() => _BibleAppState();
}

class _BibleAppState extends State<BibleApp> {
  late final Future<(EditionDb, ReaderState)> _boot = _load();

  Future<(EditionDb, ReaderState)> _load() async =>
      (await EditionDb.open(), await ReaderState.load());

  Widget _shell(Widget home) => MaterialApp(
        title: 'Bible',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(colorSchemeSeed: Colors.brown, useMaterial3: true),
        darkTheme: ThemeData(
          colorSchemeSeed: Colors.brown,
          brightness: Brightness.dark,
          useMaterial3: true,
        ),
        home: home,
      );

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<(EditionDb, ReaderState)>(
      future: _boot,
      builder: (context, snapshot) {
        if (snapshot.hasError) {
          return _shell(Scaffold(
            body: Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Text('Could not open the edition.\n${snapshot.error}'),
              ),
            ),
          ));
        }
        if (!snapshot.hasData) {
          return _shell(
              const Scaffold(body: Center(child: CircularProgressIndicator())));
        }
        final (db, state) = snapshot.data!;
        // Providers sit above MaterialApp so every pushed route can see them.
        return MultiProvider(
          providers: [
            Provider<EditionDb>.value(value: db),
            ChangeNotifierProvider<ReaderState>.value(value: state),
          ],
          child: _shell(const HomePage()),
        );
      },
    );
  }
}
