"""QScintilla lexer that styles PDDL using the shared tokenizer."""

from __future__ import annotations

from PyQt6.QtGui import QColor, QFont
from PyQt6.Qsci import QsciLexerCustom

from .pddl.tokenizer import Token, TokenKind, tokenize
from .theme import current_theme

DEFAULT = 0
COMMENT = 1
KEYWORD = 2
SECTION = 3
VARIABLE = 4
TYPE = 5
NUMBER = 6
OPERATOR = 7
NAME = 8

STYLE_INFO: dict[int, tuple[str, str, str, bool, bool]] = {
    DEFAULT: ("Default", "#1f2328", "#dfe1e5", False, False),
    COMMENT: ("Comment", "#6e7781", "#7a7f87", False, True),
    KEYWORD: ("Keyword", "#0550ae", "#6daafc", True, False),
    SECTION: ("Section", "#8250df", "#c792ea", True, False),
    VARIABLE: ("Variable", "#953800", "#ffb86c", False, False),
    TYPE: ("Type", "#116329", "#73c991", False, False),
    NUMBER: ("Number", "#0550ae", "#6daafc", False, False),
    OPERATOR: ("Operator", "#57606a", "#9da0a8", False, False),
    NAME: ("Name", "#1f2328", "#dfe1e5", False, False),
}


class PddlLexer(QsciLexerCustom):
    def __init__(self, parent=None):
        super().__init__(parent)
        font = QFont("Monospace", 11)
        font.setStyleHint(QFont.StyleHint.TypeWriter)
        self.setDefaultFont(font)
        for style, (_, _light, _dark, bold, italic) in STYLE_INFO.items():
            style_font = QFont(font)
            style_font.setBold(bold)
            style_font.setItalic(italic)
            self.setFont(style_font, style)
        self._cached_text: str | None = None
        self._cached_tokens: list[Token] = []
        self.apply_theme()

    def apply_theme(self) -> None:
        theme = current_theme()
        background = QColor(theme.editor_background)
        self.setDefaultColor(QColor(theme.editor_foreground))
        self.setDefaultPaper(background)
        for style, (_, light, dark, _bold, _italic) in STYLE_INFO.items():
            self.setColor(QColor(dark if theme.dark else light), style)
            self.setPaper(background, style)

    def language(self) -> str:
        return "PDDL"

    def description(self, style: int) -> str:
        return STYLE_INFO.get(style, ("", "", "", False, False))[0]

    def _tokens(self, text: str) -> list[Token]:
        if text != self._cached_text:
            self._cached_text = text
            self._cached_tokens = tokenize(text)
        return self._cached_tokens

    @staticmethod
    def _style_for(token: Token, previous: TokenKind | None) -> int:
        kind = token.kind
        if kind is TokenKind.COMMENT:
            return COMMENT
        if kind is TokenKind.KEYWORD:
            return KEYWORD
        if kind is TokenKind.SECTION:
            return SECTION
        if kind is TokenKind.VARIABLE:
            return VARIABLE
        if kind is TokenKind.NUMBER:
            return NUMBER
        if kind in (TokenKind.LPAREN, TokenKind.RPAREN, TokenKind.HYPHEN, TokenKind.EQUALS):
            return OPERATOR
        if kind is TokenKind.NAME and previous is TokenKind.HYPHEN:
            return TYPE
        return NAME

    def styleText(self, start: int, end: int) -> None:
        editor = self.editor()
        if editor is None:
            return
        source = editor.text()
        tokens = self._tokens(source)
        self.startStyling(start)
        position = start
        previous: TokenKind | None = None
        for token in tokens:
            if token.end <= start:
                if token.kind is not TokenKind.COMMENT:
                    previous = token.kind
                continue
            if token.start >= end:
                break
            token_start = max(token.start, start)
            token_end = min(token.end, end)
            if token_start > position:
                self.setStyling(token_start - position, DEFAULT)
            self.setStyling(token_end - token_start, self._style_for(token, previous))
            position = token_end
            if token.kind is not TokenKind.COMMENT:
                previous = token.kind
        if position < end:
            self.setStyling(end - position, DEFAULT)
