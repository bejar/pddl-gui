"""PDDL editor widget: syntax highlighting, brace matching, diagnostics."""

from __future__ import annotations

from PyQt6.QtGui import QColor
from PyQt6.Qsci import QsciScintilla

from .lexer import PddlLexer
from .pddl.tokenizer import TokenKind, tokenize
from .pddl.validator import Diagnostic

ERROR_MARKER = 1
WARNING_MARKER = 2
ERROR_INDICATOR = 8
WARNING_INDICATOR = 9


class PddlEditor(QsciScintilla):
    def __init__(self, file_path: str | None = None, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.is_modified = False

        self.setUtf8(True)
        self.setMarginType(0, QsciScintilla.MarginType.NumberMargin)
        self.setMarginWidth(0, "0000")
        self.setMarginType(1, QsciScintilla.MarginType.SymbolMargin)
        self.setMarginWidth(1, 16)
        self.setMarginSensitivity(1, False)
        self.setBraceMatching(QsciScintilla.BraceMatch.SloppyBraceMatch)
        self.setMatchedBraceForegroundColor(QColor("#0550ae"))
        self.setMatchedBraceBackgroundColor(QColor("#ddf4ff"))
        self.setUnmatchedBraceForegroundColor(QColor("#d1242f"))
        self.setIndentationsUseTabs(False)
        self.setTabWidth(2)
        self.setIndentationGuides(True)
        self.setAutoIndent(True)
        self.setBackspaceUnindents(True)
        self.setCaretLineVisible(True)
        self.setCaretLineBackgroundColor(QColor("#f6f8fa"))
        self.setMarginsBackgroundColor(QColor("#f6f8fa"))
        self.setMarginsForegroundColor(QColor("#57606a"))

        self._lexer = PddlLexer(self)
        self.setLexer(self._lexer)

        self.markerDefine(QsciScintilla.MarkerSymbol.Circle, ERROR_MARKER)
        self.setMarkerBackgroundColor(QColor("#d1242f"), ERROR_MARKER)
        self.markerDefine(QsciScintilla.MarkerSymbol.Circle, WARNING_MARKER)
        self.setMarkerBackgroundColor(QColor("#bf8700"), WARNING_MARKER)

        self.indicatorDefine(QsciScintilla.IndicatorStyle.SquiggleIndicator, ERROR_INDICATOR)
        self.setIndicatorForegroundColor(QColor("#d1242f"), ERROR_INDICATOR)
        self.indicatorDefine(QsciScintilla.IndicatorStyle.SquiggleIndicator, WARNING_INDICATOR)
        self.setIndicatorForegroundColor(QColor("#bf8700"), WARNING_INDICATOR)

        self.textChanged.connect(self._on_text_changed)

    def _on_text_changed(self) -> None:
        self.is_modified = True

    def keyPressEvent(self, event) -> None:
        if event.text() == "(" and not self.hasSelectedText():
            line, index = self.getCursorPosition()
            self.insert("()")
            self.setCursorPosition(line, index + 1)
            return
        super().keyPressEvent(event)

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
