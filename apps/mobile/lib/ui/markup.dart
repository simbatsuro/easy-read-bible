/// Inline markup written by core/parser/usfm.py:
///   <i>…</i>     italic (words added by the translators)
///   [[fn:a]]     footnote marker
/// Pure Dart (no Flutter imports) so it is easy to unit-test.
enum TokenKind { text, italicOn, italicOff, note }

class MarkupToken {
  const MarkupToken(this.kind, [this.value = '']);
  final TokenKind kind;
  final String value;

  @override
  bool operator ==(Object other) =>
      other is MarkupToken && other.kind == kind && other.value == value;

  @override
  int get hashCode => Object.hash(kind, value);

  @override
  String toString() => 'MarkupToken($kind, "$value")';
}

final RegExp _tokenRe = RegExp(r'<i>|</i>|\[\[fn:([a-z]+)\]\]');

List<MarkupToken> tokenize(String input) {
  final out = <MarkupToken>[];
  var pos = 0;
  for (final m in _tokenRe.allMatches(input)) {
    if (m.start > pos) {
      out.add(MarkupToken(TokenKind.text, input.substring(pos, m.start)));
    }
    final g = m.group(0)!;
    if (g == '<i>') {
      out.add(const MarkupToken(TokenKind.italicOn));
    } else if (g == '</i>') {
      out.add(const MarkupToken(TokenKind.italicOff));
    } else {
      out.add(MarkupToken(TokenKind.note, m.group(1)!));
    }
    pos = m.end;
  }
  if (pos < input.length) {
    out.add(MarkupToken(TokenKind.text, input.substring(pos)));
  }
  return out;
}
