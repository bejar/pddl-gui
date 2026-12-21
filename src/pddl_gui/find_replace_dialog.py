"""Modeless find/replace dialog operating on the current PDDL editor."""

from __future__ import annotations

import re
from collections.abc import Callable

from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)
from PyQt6.Qsci import QsciScintilla

from .editor import PddlEditor
from .i18n import _, ngettext

EditorProvider = Callable[[], PddlEditor | None]


class FindReplaceDialog(QDialog):
    """Find/replace UI; every operation targets the editor returned by *editor_provider*."""

    def __init__(self, editor_provider: EditorProvider, parent=None):
        super().__init__(parent)
        self._editor_provider = editor_provider
        self._last_search: tuple[str, tuple[bool, bool, bool, bool]] | None = None
        self._last_forward = True

        self.setWindowTitle(_("Find and Replace"))
        self.setModal(False)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(_("Search text"))
        self.replace_edit = QLineEdit()
        self.replace_edit.setPlaceholderText(_("Replacement text"))

        search_label = QLabel(_("&Search:"))
        search_label.setBuddy(self.search_edit)
        replace_label = QLabel(_("&Replace:"))
        replace_label.setBuddy(self.replace_edit)

        self.case_checkbox = QCheckBox(_("Case sensitive"))
        self.word_checkbox = QCheckBox(_("Whole words"))
        self.regex_checkbox = QCheckBox(_("Regular expression"))
        self.wrap_checkbox = QCheckBox(_("Wrap around"))
        self.wrap_checkbox.setChecked(True)

        self.find_next_button = QPushButton(_("Find Next"))
        self.find_previous_button = QPushButton(_("Find Previous"))
        self.replace_button = QPushButton(_("Replace"))
        self.replace_all_button = QPushButton(_("Replace All"))
        self.close_button = QPushButton(_("Close"))
        self.status_label = QLabel("")

        form = QGridLayout()
        form.addWidget(search_label, 0, 0)
        form.addWidget(self.search_edit, 0, 1)
        form.addWidget(replace_label, 1, 0)
        form.addWidget(self.replace_edit, 1, 1)

        options = QGridLayout()
        options.addWidget(self.case_checkbox, 0, 0)
        options.addWidget(self.word_checkbox, 0, 1)
        options.addWidget(self.regex_checkbox, 1, 0)
        options.addWidget(self.wrap_checkbox, 1, 1)

        buttons = QHBoxLayout()
        buttons.addWidget(self.find_next_button)
        buttons.addWidget(self.find_previous_button)
        buttons.addWidget(self.replace_button)
        buttons.addWidget(self.replace_all_button)
        buttons.addStretch(1)
        buttons.addWidget(self.close_button)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(options)
        layout.addLayout(buttons)
        layout.addWidget(self.status_label)

        self.search_edit.returnPressed.connect(self.find_next)
        self.replace_edit.returnPressed.connect(self.replace_current)
        self.find_next_button.clicked.connect(self.find_next)
        self.find_previous_button.clicked.connect(self.find_previous)
        self.replace_button.clicked.connect(self.replace_current)
        self.replace_all_button.clicked.connect(self.replace_all)
        self.close_button.clicked.connect(self.close)
        self.search_edit.textChanged.connect(self._reset_search_state)
        for checkbox in (
            self.case_checkbox,
            self.word_checkbox,
            self.regex_checkbox,
            self.wrap_checkbox,
        ):
            checkbox.toggled.connect(self._reset_search_state)

    # -- public API ------------------------------------------------------

    def open_for(self, replace: bool = False) -> None:
        editor = self._editor_provider()
        if editor is not None:
            selection = editor.selectedText()
            if selection and "\n" not in selection:
                self.search_edit.setText(selection)
        self.status_label.clear()
        self.show()
        self.raise_()
        self.activateWindow()
        target = self.replace_edit if replace else self.search_edit
        target.setFocus()
        target.selectAll()

    def find_next(self) -> bool:
        return self._search(forward=True)

    def find_previous(self) -> bool:
        return self._search(forward=False)

    def replace_current(self) -> None:
        editor = self._editor()
        if editor is None:
            return
        if not self.search_edit.text():
            self._warn_empty_search()
            return
        selection = editor.selectedText()
        if selection and self._selection_matches(selection):
            editor.replace(self.replace_edit.text())
            self._last_search = None
            self._search(forward=True)
        else:
            self._search(forward=True)

    def replace_all(self) -> None:
        editor = self._editor()
        if editor is None:
            return
        search = self.search_edit.text()
        if not search:
            self._warn_empty_search()
            return
        replacement = self.replace_edit.text()
        regex, case, word, _wrap = self._options()

        editor.setCursorPosition(0, 0)
        count = 0
        editor.beginUndoAction()
        try:
            while editor.findFirst(search, regex, case, word, False, True):
                start = int(editor.SendScintilla(QsciScintilla.SCI_GETSELECTIONSTART))
                end = int(editor.SendScintilla(QsciScintilla.SCI_GETSELECTIONEND))
                editor.replace(replacement)
                count += 1
                position = start + len(replacement)
                if end == start:
                    # Zero-length regex match: always move forward.
                    position = max(position, start + 1)
                editor.SendScintilla(
                    QsciScintilla.SCI_GOTOPOS,
                    min(position, int(editor.SendScintilla(QsciScintilla.SCI_GETLENGTH))),
                )
        finally:
            editor.endUndoAction()

        self._last_search = None
        if count:
            self.status_label.setText(
                ngettext(
                    "{count} replacement made.",
                    "{count} replacements made.",
                    count,
                ).format(count=count)
            )
        else:
            self.status_label.setText(_("No matches."))

    # -- internals -------------------------------------------------------

    def _editor(self) -> PddlEditor | None:
        editor = self._editor_provider()
        if editor is None:
            self.status_label.setText(_("No editor is open."))
        return editor

    def _options(self) -> tuple[bool, bool, bool, bool]:
        return (
            self.regex_checkbox.isChecked(),
            self.case_checkbox.isChecked(),
            self.word_checkbox.isChecked(),
            self.wrap_checkbox.isChecked(),
        )

    def _reset_search_state(self, *_args) -> None:
        self._last_search = None

    def _warn_empty_search(self) -> None:
        self.status_label.setText(_("Enter something to search for."))
        self.search_edit.setFocus()

    def _search(self, forward: bool) -> bool:
        editor = self._editor()
        if editor is None:
            return False
        search = self.search_edit.text()
        if not search:
            self._warn_empty_search()
            return False

        options = self._options()
        state = (search, options)
        if state == self._last_search and forward == self._last_forward:
            found = editor.findNext()
        else:
            found = editor.findFirst(search, *options, forward)
        self._last_search = state
        self._last_forward = forward
        self.status_label.setText(_("Match found.") if found else _("No matches."))
        return found

    def _selection_matches(self, selection: str) -> bool:
        search = self.search_edit.text()
        regex, case, _word, _wrap = self._options()
        if regex:
            flags = 0 if case else re.IGNORECASE
            try:
                return re.fullmatch(search, selection, flags) is not None
            except re.error:
                return False
        if case:
            return selection == search
        return selection.lower() == search.lower()
