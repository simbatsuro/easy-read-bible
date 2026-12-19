import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../state/app_state.dart';

/// Bottom sheet to switch between the favourite Bible versions (chosen in
/// Settings), listed by their full names.
Future<void> showEditionSheet(BuildContext context, {VoidCallback? onManage}) {
  final state = context.read<AppState>();
  return showModalBottomSheet<void>(
    context: context,
    showDragHandle: true,
    isScrollControlled: true,
    builder: (sheetContext) => SafeArea(
      child: ConstrainedBox(
        constraints: BoxConstraints(
            maxHeight: MediaQuery.sizeOf(sheetContext).height * 0.75),
        child: ListView(
          shrinkWrap: true,
          children: [
            const Padding(
              padding: EdgeInsets.fromLTRB(16, 0, 16, 8),
              child: Text('Bible version',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
            ),
            for (final e in state.menuEditions)
              ListTile(
                title: Text(e.name),
                subtitle: e.copyright.isEmpty
                    ? null
                    : Text(e.copyright,
                        maxLines: 2, overflow: TextOverflow.ellipsis),
                trailing:
                    e.id == state.edition.id ? const Icon(Icons.check) : null,
                onTap: () async {
                  Navigator.of(sheetContext).pop();
                  await state.switchEdition(e);
                },
              ),
            if (onManage != null) ...[
              const Divider(),
              ListTile(
                leading: const Icon(Icons.star_outline),
                title: const Text('Choose favourite versions…'),
                onTap: () {
                  Navigator.of(sheetContext).pop();
                  onManage();
                },
              ),
            ],
          ],
        ),
      ),
    ),
  );
}
