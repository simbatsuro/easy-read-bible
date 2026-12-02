import 'package:bible_reader/ui/markup.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('tokenizes italics and footnote markers', () {
    expect(tokenize('a <i>b</i>[[fn:c]] d'), [
      const MarkupToken(TokenKind.text, 'a '),
      const MarkupToken(TokenKind.italicOn),
      const MarkupToken(TokenKind.text, 'b'),
      const MarkupToken(TokenKind.italicOff),
      const MarkupToken(TokenKind.note, 'c'),
      const MarkupToken(TokenKind.text, ' d'),
    ]);
  });

  test('plain text is one token', () {
    expect(tokenize('hello'), [const MarkupToken(TokenKind.text, 'hello')]);
  });
}
