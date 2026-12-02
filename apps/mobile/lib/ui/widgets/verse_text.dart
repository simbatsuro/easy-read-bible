import 'package:flutter/material.dart';

import '../markup.dart';

/// Turns inline markup into spans: italics for <i>, tappable letters for notes.
List<InlineSpan> markupSpans(
  String text,
  TextStyle base, {
  void Function(String label)? onNote,
  Color? noteColor,
  Color? background,
}) {
  final spans = <InlineSpan>[];
  var italic = false;
  final small = (base.fontSize ?? 16) * 0.68;

  for (final token in tokenize(text)) {
    switch (token.kind) {
      case TokenKind.italicOn:
        italic = true;
      case TokenKind.italicOff:
        italic = false;
      case TokenKind.text:
        spans.add(TextSpan(
          text: token.value,
          style: base.copyWith(
            fontStyle: italic ? FontStyle.italic : FontStyle.normal,
            backgroundColor: background,
          ),
        ));
      case TokenKind.note:
        spans.add(WidgetSpan(
          alignment: PlaceholderAlignment.top,
          child: GestureDetector(
            behavior: HitTestBehavior.opaque,
            onTap: onNote == null ? null : () => onNote(token.value),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 2),
              child: Text(
                token.value,
                style: TextStyle(
                  fontSize: small,
                  fontWeight: FontWeight.bold,
                  color: noteColor,
                ),
              ),
            ),
          ),
        ));
    }
  }
  return spans;
}
