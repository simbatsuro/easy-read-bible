import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import 'platform.dart';
import 'state/app_state.dart';
import 'ui/home_shell.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  if (usesSqfliteFfi) {
    // Linux (and Windows) have no native sqflite plugin: use SQLite via FFI.
    sqfliteFfiInit();
    databaseFactory = databaseFactoryFfi;
  }
  runApp(const BibleApp());
}

/// Lets a trackpad or stylus drag the chapter pager and scroll views, as a
/// finger would on a phone. A mouse drag is left to text selection; with a
/// mouse, change chapter with the arrow keys or the app bar buttons.
class _AppScrollBehavior extends MaterialScrollBehavior {
  const _AppScrollBehavior();

  @override
  Set<PointerDeviceKind> get dragDevices => {
        PointerDeviceKind.touch,
        PointerDeviceKind.stylus,
        PointerDeviceKind.trackpad,
      };
}

class BibleApp extends StatefulWidget {
  const BibleApp({super.key});

  @override
  State<BibleApp> createState() => _BibleAppState();
}

class _BibleAppState extends State<BibleApp> {
  late final Future<AppState> _boot = AppState.load();

  Widget _shell(Widget home) => MaterialApp(
        title: 'Easy Read Bible',
        debugShowCheckedModeBanner: false,
        scrollBehavior: const _AppScrollBehavior(),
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
    return FutureBuilder<AppState>(
      future: _boot,
      builder: (context, snapshot) {
        if (snapshot.hasError) {
          return _shell(Scaffold(
            body: Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Text('Could not open the editions.\n${snapshot.error}'),
              ),
            ),
          ));
        }
        if (!snapshot.hasData) {
          return _shell(const Scaffold(
            body: Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text('Easy Read Bible',
                      style: TextStyle(fontSize: 22, fontWeight: FontWeight.w600)),
                  SizedBox(height: 16),
                  CircularProgressIndicator(),
                ],
              ),
            ),
          ));
        }
        // The provider sits above MaterialApp so every pushed route can see it.
        return ChangeNotifierProvider<AppState>.value(
          value: snapshot.data!,
          child: _shell(const HomeShell()),
        );
      },
    );
  }
}
