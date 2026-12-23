"""PDDL editor widget: syntax highlighting, brace matching, diagnostics."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QKeySequence, QShortcut
from PyQt6.Qsci import QsciScintilla

from .lexer import PddlLexer
from .pddl.completion import (
    WORD_CHARACTERS,
    completion_candidates,
    word_prefix,
)
from .pddl.tokenizer import TokenKind, tokenize
from .pddl.validator import Diagnostic
from .theme import current_theme

ERROR_MARKER = 1
WARNING_MARKER = 2
ERROR_INDICATOR = 8
WARNING_INDICATOR = 9


class PddlEditor(QsciScintilla):
    def __init__(self, file_path: str | None = None, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.is_modified = False
        self.autocompletion_enabled = True

        self.setUtf8(True)
        self.SendScintilla(QsciScintilla.SCI_SETSTYLEBITS, 8)
        self.setMarginType(0, QsciScintilla.MarginType.NumberMargin)
        self.setMarginWidth(0, "0000")
        self.setMarginType(1, QsciScintilla.MarginType.SymbolMargin)
        self.setMarginWidth(1, 16)
        self.setMarginSensitivity(1, False)
        self.setBraceMatching(QsciScintilla.BraceMatch.SloppyBraceMatch)
        self.setIndentationsUseTabs(False)
        self.setTabWidth(2)
        self.setIndentationGuides(True)
        self.setAutoIndent(True)
        self.setBackspaceUnindents(True)
        self.setCaretLineVisible(True)

        self._lexer = PddlLexer(self)
        self.setLexer(self._lexer)
        self._setup_autocompletion()

        self.markerDefine(QsciScintilla.MarkerSymbol.Circle, ERROR_MARKER)
        self.markerDefine(QsciScintilla.MarkerSymbol.Circle, WARNING_MARKER)

        self.indicatorDefine(QsciScintilla.IndicatorStyle.SquiggleIndicator, ERROR_INDICATOR)
        self.indicatorDefine(QsciScintilla.IndicatorStyle.SquiggleIndicator, WARNING_INDICATOR)

        self.textChanged.connect(self._on_text_changed)
        self.apply_theme()

    def apply_theme(self) -> None:
        theme = current_theme()
        self.setPaper(QColor(theme.editor_background))
        self.setColor(QColor(theme.editor_foreground))
        self.setCaretForegroundColor(QColor(theme.editor_foreground))
        self.setCaretLineBackgroundColor(QColor(theme.caret_line))
        self.setMarginsBackgroundColor(QColor(theme.margin_background))
        self.setMarginsForegroundColor(QColor(theme.margin_foreground))
        self.setSelectionBackgroundColor(QColor(theme.selection_background))
        self.setSelectionForegroundColor(QColor(theme.selection_foreground))
        self.setMatchedBraceForegroundColor(QColor(theme.match_brace_foreground))
        self.setMatchedBraceBackgroundColor(QColor(theme.match_brace_background))
        self.setUnmatchedBraceForegroundColor(QColor(theme.unmatched_brace_foreground))
        self.setMarkerBackgroundColor(QColor(theme.error), ERROR_MARKER)
        self.setMarkerBackgroundColor(QColor(theme.warning), WARNING_MARKER)
        self.setIndicatorForegroundColor(QColor(theme.error), ERROR_INDICATOR)
        self.setIndicatorForegroundColor(QColor(theme.warning), WARNING_INDICATOR)
        self._lexer.apply_theme()
        self.recolor()

    def _setup_autocompletion(self) -> None:
        self.SendScintilla(QsciScintilla.SCI_SETWORDCHARS, WORD_CHARACTERS.encode("ascii"))
        self.SendScintilla(QsciScintilla.SCI_AUTOCSETIGNORECASE, True)
        self._completion_shortcut = QShortcut(QKeySequence("Ctrl+Space"), self)
        self._completion_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self._completion_shortcut.activated.connect(lambda: self._show_completion(force=True))

    def _caret_in_comment(self) -> bool:
        line, index = self.getCursorPosition()
        return ";" in self.text(line)[:index]

    def _show_completion(self, force: bool = False) -> None:
        if not self.autocompletion_enabled:
            return
        if self._caret_in_comment():
            self.cancelList()
            return
        if self.isListActive():
            if not force:
                return
            self.cancelList()
        position = self.SendScintilla(QsciScintilla.SCI_GETCURRENTPOS)
        prefix = word_prefix(self.text(), position)
        if not force and len(prefix) < 2:
            return
        candidates = completion_candidates(prefix)
        if not candidates:
            return
        self.SendScintilla(
            QsciScintilla.SCI_AUTOCSHOW,
            len(prefix),
            " ".join(candidates).encode("utf-8"),
        )

    def set_autocompletion_enabled(self, enabled: bool) -> None:
        """Turn autocompletion on or off for this editor."""
        self.autocompletion_enabled = enabled
        if not enabled:
            self.cancelList()

    def _on_text_changed(self) -> None:
        self.is_modified = True

    def keyPressEvent(self, event) -> None:
        if event.text() == "(" and not self.hasSelectedText():
            line, index = self.getCursorPosition()
            self.insert("()")
            self.setCursorPosition(line, index + 1)
            return
        super().keyPressEvent(event)
        text = event.text()
        if len(text) != 1 or not text.isprintable():
            return
        if self.isListActive():
            if self._caret_in_comment():
                self.cancelList()
            return
        self._show_completion()

    def set_text(self, text: str) -> None:
        self.setText(text)
        self.is_modified = False
        self.setModified(False)

    def paren_balance(self) -> int:
        balance = 0
        for token in tokenize(self.text()):
            if token.kind is TokenKind.LPAREN:
                balance += 1
            elif token.kind is TokenKind.RPAREN:
                balance -= 1
        return balance

    def clear_diagnostics(self) -> None:
        self.markerDeleteAll(ERROR_MARKER)
        self.markerDeleteAll(WARNING_MARKER)
        for line in range(self.lines()):
            length = self.lineLength(line)
            if length:
                self.clearIndicatorRange(line, 0, line, length, ERROR_INDICATOR)
                self.clearIndicatorRange(line, 0, line, length, WARNING_INDICATOR)

    def show_diagnostics(self, diagnostics: list[Diagnostic]) -> None:
        self.clear_diagnostics()
        for diagnostic in diagnostics:
            line = max(diagnostic.line - 1, 0)
            if diagnostic.severity == "error":
                self.markerAdd(line, ERROR_MARKER)
                self._underline(line, diagnostic, ERROR_INDICATOR)
            elif diagnostic.severity == "warning":
                self.markerAdd(line, WARNING_MARKER)
                self._underline(line, diagnostic, WARNING_INDICATOR)

    def _underline(self, line: int, diagnostic: Diagnostic, indicator: int) -> None:
        line_length = self.lineLength(line)
        start = max(diagnostic.column - 1, 0)
        if start >= line_length:
            start = max(line_length - 1, 0)
        span = max(min(diagnostic.end - diagnostic.start, line_length - start), 1)
        self.fillIndicatorRange(line, start, line, start + span, indicator)

    def goto_position(self, line: int, column: int) -> None:
        self.setCursorPosition(line, column)
        self.ensureLineVisible(line)
        self.setFocus()
