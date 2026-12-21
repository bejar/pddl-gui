"""QScintilla lexer that styles PDDL using the shared tokenizer."""

from __future__ import annotations

from typing import NamedTuple

from PyQt6.QtGui import QColor, QFont
from PyQt6.Qsci import QsciLexerCustom

from .pddl.sections import TRACKED_SECTIONS, SectionToken, annotate_sections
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

BASE_STYLE_COUNT = 9
SECTION_INDEX = {section: index for index, section in enumerate(TRACKED_SECTIONS)}


class StyleInfo(NamedTuple):
    label: str
    light: str
    dark: str
    bold: bool = False
    italic: bool = False
    section: str | None = None


_BASE_STYLES: dict[int, StyleInfo] = {
    DEFAULT: StyleInfo("Default", "#1f2328", "#dfe1e5"),
    COMMENT: StyleInfo("Comment", "#5c6370", "#9aa0a8", italic=True),
    KEYWORD: StyleInfo("Keyword", "#0550ae", "#6daafc", bold=True),
    SECTION: StyleInfo("Section", "#8250df", "#c792ea", bold=True),
    VARIABLE: StyleInfo("Variable", "#953800", "#ffb86c"),
    TYPE: StyleInfo("Type", "#116329", "#73c991"),
    NUMBER: StyleInfo("Number", "#0550ae", "#6daafc"),
    OPERATOR: StyleInfo("Operator", "#57606a", "#9da0a8"),
    NAME: StyleInfo("Name", "#1f2328", "#dfe1e5"),
}


def _build_style_info() -> dict[int, StyleInfo]:
    styles = dict(_BASE_STYLES)
    for section_index, section in enumerate(TRACKED_SECTIONS):
        for base, info in _BASE_STYLES.items():
            style = BASE_STYLE_COUNT * (section_index + 1) + base
            styles[style] = info._replace(label=f"{section} {info.label}", section=section)
    return styles


STYLE_INFO: dict[int, StyleInfo] = _build_style_info()


def _style_id(base: int, section: str | None) -> int:
    if section in SECTION_INDEX:
        return base + BASE_STYLE_COUNT * (SECTION_INDEX[section] + 1)
    return base


class PddlLexer(QsciLexerCustom):
    def __init__(self, parent=None):
        super().__init__(parent)
        font = QFont("Monospace", 11)
        font.setStyleHint(QFont.StyleHint.TypeWriter)
        self.setDefaultFont(font)
        for style, info in STYLE_INFO.items():
            style_font = QFont(font)
            style_font.setBold(info.bold)
            style_font.setItalic(info.italic)
            self.setFont(style_font, style)
        self._cached_text: str | None = None
        self._cached_tokens: list[SectionToken] = []
        self.apply_theme()

    def apply_theme(self) -> None:
        theme = current_theme()
        background = QColor(theme.editor_background)
        self.setDefaultColor(QColor(theme.editor_foreground))
        self.setDefaultPaper(background)
        for style, info in STYLE_INFO.items():
            self.setColor(QColor(info.dark if theme.dark else info.light), style)
            section_background = (
                theme.section_backgrounds.get(info.section) if info.section else None
            )
            self.setPaper(QColor(section_background) if section_background else background, style)

    def language(self) -> str:
        return "PDDL"

    def description(self, style: int) -> str:
        info = STYLE_INFO.get(style)
        return info.label if info else ""

    def _tokens(self, text: str) -> list[SectionToken]:
        if text != self._cached_text:
            self._cached_text = text
            self._cached_tokens = annotate_sections(tokenize(text))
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
        tokens = self._tokens(editor.text())
        self.startStyling(start)
        position = start
        previous: TokenKind | None = None
        current_section: str | None = None
        for annotated in tokens:
            token = annotated.token
            if token.end <= start:
                if token.kind is not TokenKind.COMMENT:
                    previous = token.kind
                current_section = annotated.section
                continue
            if token.start >= end:
                break
            token_start = max(token.start, start)
            token_end = min(token.end, end)
            if token_start > position:
                self.setStyling(token_start - position, _style_id(DEFAULT, annotated.section))
            base = self._style_for(token, previous)
            self.setStyling(token_end - token_start, _style_id(base, annotated.section))
            position = token_end
            if token.kind is not TokenKind.COMMENT:
                previous = token.kind
            current_section = annotated.section
        if position < end:
            self.setStyling(end - position, _style_id(DEFAULT, current_section))
