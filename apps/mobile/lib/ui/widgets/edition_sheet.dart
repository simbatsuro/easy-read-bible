import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../state/app_state.dart';

/// Bottom sheet to choose the Bible version.
Future<void> showEditionSheet(BuildContext context) {
  final state = context.read<AppState>();
  return showModalBottomSheet<void>(
    context: context,
    showDragHandle: true,
    builder: (sheetContext) => SafeArea(
      child: ListView(
        shrinkWrap: true,
        children: [
          const Padding(
            padding: EdgeInsets.fromLTRB(16, 0, 16, 8),
            child: Text('Bible version',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
          ),
          for (final e in state.editions)
            ListTile(
              title: Text('${e.abbreviation}  ·  ${e.name}'),
              subtitle: e.copyright.isEmpty
                  ? null
                  : Text(e.copyright, maxLines: 2, overflow: TextOverflow.ellipsis),
              trailing: e.id == state.edition.id ? const Icon(Icons.check) : null,
              onTap: () async {
                Navigator.of(sheetContext).pop();
                await state.switchEdition(e);
              },
            ),
        ],
      ),
    ),
  );
}
