"""Main application window: editor tabs, menus, diagnostics and planner output."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PyQt6.QtCore import QProcess, Qt
from PyQt6.QtGui import QAction, QActionGroup, QColor, QKeySequence
from PyQt6.QtWidgets import (
    QApplication,
    QDockWidget,
    QFileDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QTabWidget,
)

from . import __version__
from .editor import PddlEditor
from .find_replace_dialog import FindReplaceDialog
from .i18n import _, ngettext
from .output_panel import OutputPanel
from .pddl.validator import (
    Diagnostic,
    classify,
    extract_domain_info,
    validate_source,
)
from .planner import Planner, PlannerRun
from .settings import (
    PLANNER_FF,
    PLANNER_LABELS,
    PLANNER_METRIC_FF,
    Settings,
)
from .theme import apply_theme, current_theme

LANGUAGE_SYSTEM = "system"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = Settings()
        self.theme = apply_theme(QApplication.instance(), self.settings.theme)
        self.planner = Planner(self)
        self.planner.finished.connect(self._on_planner_finished)

        self.setWindowTitle(f"PDDL GUI {__version__}")
        self.resize(1200, 800)

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self._close_tab)
        self.tabs.currentChanged.connect(self._update_status)
        self.setCentralWidget(self.tabs)

        self._find_dialog: FindReplaceDialog | None = None

        self._create_actions()
        self._create_docks()
        self._create_menus()
        self._create_status_bar()
        self.settings.restore_window_state(self)
        self._restore_session()
        self._update_editor_actions()

    # -- setup ------------------------------------------------------------

    def _create_actions(self) -> None:
        self.new_action = QAction(_("&New"), self)
        self.new_action.setShortcut(QKeySequence.StandardKey.New)
        self.new_action.triggered.connect(lambda: self._new_file())

        self.open_action = QAction(_("&Open…"), self)
        self.open_action.setShortcut(QKeySequence.StandardKey.Open)
        self.open_action.triggered.connect(self._open_file)

        self.save_action = QAction(_("&Save"), self)
        self.save_action.setShortcut(QKeySequence.StandardKey.Save)
        self.save_action.triggered.connect(self._save)

        self.save_as_action = QAction(_("Save &As…"), self)
        self.save_as_action.setShortcut(QKeySequence.StandardKey.SaveAs)
        self.save_as_action.triggered.connect(lambda: self._save_as())

        self.close_tab_action = QAction(_("&Close Tab"), self)
        self.close_tab_action.setShortcut(QKeySequence.StandardKey.Close)
        self.close_tab_action.triggered.connect(self._close_current_tab)

        self.quit_action = QAction(_("&Quit"), self)
        self.quit_action.setShortcut(QKeySequence.StandardKey.Quit)
        self.quit_action.triggered.connect(self.close)

        self.configure_ff_action = QAction(_("Configure &FF Planner Path…"), self)
        self.configure_ff_action.triggered.connect(lambda: self._configure_planner(PLANNER_FF))

        self.configure_metric_ff_action = QAction(_("Configure &Metric-FF Planner Path…"), self)
        self.configure_metric_ff_action.triggered.connect(
            lambda: self._configure_planner(PLANNER_METRIC_FF)
        )

        self.use_ff_action = QAction("&FF", self)
        self.use_ff_action.setCheckable(True)
        self.use_metric_ff_action = QAction("&Metric-FF", self)
        self.use_metric_ff_action.setCheckable(True)
        self.planner_group = QActionGroup(self)
        self.planner_group.setExclusive(True)
        self.planner_group.addAction(self.use_ff_action)
        self.planner_group.addAction(self.use_metric_ff_action)
        active_action = (
            self.use_metric_ff_action
            if self.settings.active_planner == PLANNER_METRIC_FF
            else self.use_ff_action
        )
        active_action.setChecked(True)
        self.use_ff_action.triggered.connect(lambda: self._set_active_planner(PLANNER_FF))
        self.use_metric_ff_action.triggered.connect(
            lambda: self._set_active_planner(PLANNER_METRIC_FF)
        )

        self.run_planner_action = QAction(_("&Run Planner"), self)
        self.run_planner_action.setShortcut(QKeySequence("Ctrl+R"))
        self.run_planner_action.triggered.connect(self._run_planner)

        self.save_output_action = QAction(_("Save Planner &Output…"), self)
        self.save_output_action.setShortcut(QKeySequence("Ctrl+E"))
        self.save_output_action.setEnabled(False)
        self.save_output_action.triggered.connect(lambda: self.output_panel.save_output(self))

        self.find_action = QAction(_("&Find…"), self)
        self.find_action.setShortcut(QKeySequence("Ctrl+F"))
        self.find_action.triggered.connect(lambda: self._show_find_dialog(replace=False))

        self.replace_action = QAction(_("R&eplace…"), self)
        self.replace_action.setShortcut(QKeySequence("Ctrl+H"))
        self.replace_action.triggered.connect(lambda: self._show_find_dialog(replace=True))

        self.find_next_action = QAction(_("Find &Next"), self)
        self.find_next_action.setShortcut(QKeySequence("F3"))
        self.find_next_action.triggered.connect(self._find_next)

        self.find_previous_action = QAction(_("Find Pre&vious"), self)
        self.find_previous_action.setShortcut(QKeySequence("Shift+F3"))
        self.find_previous_action.triggered.connect(self._find_previous)

        self.about_action = QAction(_("&About"), self)
        self.about_action.triggered.connect(self._show_about)

        self.language_group = QActionGroup(self)
        self.language_group.setExclusive(True)
        self.language_actions: dict[str, QAction] = {}
        for code, label in (
            (LANGUAGE_SYSTEM, _("System default")),
            ("en", "English"),
            ("es", "Español"),
            ("ca", "Català"),
        ):
            action = QAction(label, self)
            action.setCheckable(True)
            action.setData(code)
            action.triggered.connect(lambda _checked=False, c=code: self._set_language(c))
            self.language_group.addAction(action)
            self.language_actions[code] = action
        active_language_action = (
            self.language_actions.get(self.settings.language)
            or self.language_actions[LANGUAGE_SYSTEM]
        )
        active_language_action.setChecked(True)

        self.theme_group = QActionGroup(self)
        self.theme_group.setExclusive(True)
        self.theme_actions: dict[str, QAction] = {}
        for code, label in (("light", _("&Light")), ("dark", _("&Dark"))):
            action = QAction(label, self)
            action.setCheckable(True)
            action.setData(code)
            action.triggered.connect(lambda _checked=False, c=code: self._set_theme(c))
            self.theme_group.addAction(action)
            self.theme_actions[code] = action
        active_theme_action = (
            self.theme_actions.get(self.settings.theme) or self.theme_actions["light"]
        )
        active_theme_action.setChecked(True)

        self.autocompletion_action = QAction(_("&Autocompletion"), self)
        self.autocompletion_action.setCheckable(True)
        self.autocompletion_action.setChecked(self.settings.autocompletion)
        self.autocompletion_action.toggled.connect(self._set_autocompletion)

    def _create_menus(self) -> None:
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu(_("&File"))
        file_menu.addAction(self.new_action)
        file_menu.addAction(self.open_action)
        file_menu.addSeparator()
        file_menu.addAction(self.save_action)
        file_menu.addAction(self.save_as_action)
        file_menu.addSeparator()
        file_menu.addAction(self.close_tab_action)
        file_menu.addAction(self.quit_action)

        planner_menu = menu_bar.addMenu(_("&Planner"))
        planner_menu.addAction(self.configure_ff_action)
        planner_menu.addAction(self.configure_metric_ff_action)
        use_menu = planner_menu.addMenu(_("&Use Planner"))
        use_menu.addAction(self.use_ff_action)
        use_menu.addAction(self.use_metric_ff_action)
        planner_menu.addSeparator()
        planner_menu.addAction(self.run_planner_action)
        planner_menu.addAction(self.save_output_action)

        edit_menu = menu_bar.addMenu(_("&Edit"))
        for label, shortcut, method in (
            (_("&Undo"), QKeySequence.StandardKey.Undo, "undo"),
            (_("&Redo"), QKeySequence.StandardKey.Redo, "redo"),
            (_("Cu&t"), QKeySequence.StandardKey.Cut, "cut"),
            (_("&Copy"), QKeySequence.StandardKey.Copy, "copy"),
            (_("&Paste"), QKeySequence.StandardKey.Paste, "paste"),
            (_("Select &All"), QKeySequence.StandardKey.SelectAll, "selectAll"),
        ):
            action = QAction(label, self)
            action.setShortcut(shortcut)
            action.triggered.connect(lambda _checked=False, m=method: self._call_editor(m))
            edit_menu.addAction(action)

        edit_menu.addSeparator()
        edit_menu.addAction(self.find_action)
        edit_menu.addAction(self.replace_action)
        edit_menu.addAction(self.find_next_action)
        edit_menu.addAction(self.find_previous_action)

        view_menu = menu_bar.addMenu(_("&View"))
        view_menu.addAction(self.output_dock.toggleViewAction())
        view_menu.addAction(self.diagnostics_dock.toggleViewAction())
        view_menu.addSeparator()
        view_menu.addAction(self.autocompletion_action)
        theme_menu = view_menu.addMenu(_("&Theme"))
        for action in self.theme_group.actions():
            theme_menu.addAction(action)
        language_menu = view_menu.addMenu(_("&Language"))
        for action in self.language_group.actions():
            language_menu.addAction(action)

        help_menu = menu_bar.addMenu(_("&Help"))
        help_menu.addAction(self.about_action)

    def _create_docks(self) -> None:
        self.output_panel = OutputPanel(self)
        self.output_panel.save_button.clicked.connect(lambda: self.output_panel.save_output(self))
        self.output_dock = QDockWidget(_("Planner Output"), self)
        self.output_dock.setObjectName("planner_output_dock")
        self.output_dock.setWidget(self.output_panel)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.output_dock)

        self.diagnostics_list = QListWidget()
        self.diagnostics_list.itemActivated.connect(self._goto_diagnostic)
        self.diagnostics_dock = QDockWidget(_("Diagnostics"), self)
        self.diagnostics_dock.setObjectName("diagnostics_dock")
        self.diagnostics_dock.setWidget(self.diagnostics_list)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.diagnostics_dock)

        self.tabifyDockWidget(self.output_dock, self.diagnostics_dock)
        self.output_dock.hide()
        self.diagnostics_dock.hide()

    def _create_status_bar(self) -> None:
        self.status_label = QLabel("")
        self.statusBar().addWidget(self.status_label, 1)
        self.planner_path_label = QLabel("")
        self.statusBar().addPermanentWidget(self.planner_path_label)
        self._refresh_planner_path_label()

    def _refresh_planner_path_label(self) -> None:
        kind = self.settings.active_planner
        path = self.settings.planner_path(kind)
        label = PLANNER_LABELS[kind]
        self.planner_path_label.setText(
            f"{label}: {path}" if path else _("{planner}: not configured").format(planner=label)
        )

    @staticmethod
    def _pddl_filter() -> str:
        return _("PDDL files (*.pddl *.PDDL);;All files (*)")

    def _last_directory(self) -> str:
        directory = self.settings.last_directory
        if directory and os.path.isdir(directory):
            return directory
        return os.path.expanduser("~")

    def _remember_directory(self, path: str) -> None:
        directory = os.path.dirname(os.path.abspath(path))
        if os.path.isdir(directory):
            self.settings.last_directory = directory

    # -- documents ---------------------------------------------------------

    def _current_editor(self) -> PddlEditor | None:
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, PddlEditor) else None

    def _call_editor(self, method: str) -> None:
        editor = self._current_editor()
        if editor is not None:
            getattr(editor, method)()

    def _add_editor_tab(self, editor: PddlEditor, title: str) -> None:
        editor.set_autocompletion_enabled(self.settings.autocompletion)
        index = self.tabs.addTab(editor, title)
        self.tabs.setCurrentIndex(index)
        editor.textChanged.connect(lambda e=editor: self._on_editor_changed(e))
        editor.cursorPositionChanged.connect(self._update_status)
        editor.setFocus()
        self._update_editor_actions()

    def _update_editor_actions(self) -> None:
        has_editor = self.tabs.count() > 0
        for action in (
            self.save_action,
            self.save_as_action,
            self.close_tab_action,
            self.find_action,
            self.replace_action,
            self.find_next_action,
            self.find_previous_action,
            self.run_planner_action,
        ):
            action.setEnabled(has_editor)

    def _new_file(self) -> None:
        editor = PddlEditor()
        self._add_editor_tab(editor, "untitled.pddl")

    def _open_file(self) -> None:
        path, _selected = QFileDialog.getOpenFileName(
            self, _("Open PDDL file"), self._last_directory(), self._pddl_filter()
        )
        if not path:
            return
        self._remember_directory(path)
        editor = self._open_editor(path)
        if editor is not None:
            self.tabs.setCurrentWidget(editor)

    def _open_editor(self, path: str, show_diagnostics: bool = True) -> PddlEditor | None:
        """Open *path* in a tab, reusing an existing tab when already open."""
        for index in range(self.tabs.count()):
            editor = self.tabs.widget(index)
            if isinstance(editor, PddlEditor) and editor.file_path == path:
                return editor
        try:
            text = Path(path).read_text(encoding="utf-8")
        except OSError as exc:
            if show_diagnostics:
                QMessageBox.critical(self, _("Open failed"), str(exc))
            return None
        editor = PddlEditor(file_path=path)
        editor.set_text(text)
        self._add_editor_tab(editor, os.path.basename(path))
        if show_diagnostics:
            self._validate_and_show(editor)
        else:
            editor.show_diagnostics(self._validate_editor(editor))
        return editor

    def _restore_session(self) -> None:
        paths, active_index = self.settings.load_session()
        if not paths:
            return
        failed = 0
        opened: set[str] = set()
        for path in paths:
            if path in opened:
                continue
            if not os.path.isfile(path):
                failed += 1
                continue
            if self._open_editor(path, show_diagnostics=False) is not None:
                opened.add(path)
            else:
                failed += 1
        if self.tabs.count():
            self.tabs.setCurrentIndex(max(0, min(active_index, self.tabs.count() - 1)))
        if failed:
            message = ngettext(
                "Could not reopen {count} file from the last session.",
                "Could not reopen {count} files from the last session.",
                failed,
            ).format(count=failed)
            self.statusBar().showMessage(message, 8000)

    def _close_current_tab(self) -> None:
        self._close_tab(self.tabs.currentIndex())

    def _close_tab(self, index: int) -> None:
        editor = self.tabs.widget(index)
        if not isinstance(editor, PddlEditor):
            return
        if editor.is_modified:
            answer = QMessageBox.question(
                self,
                _("Unsaved changes"),
                _("Save changes to {name}?").format(name=self._tab_title(editor).lstrip("*")),
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save,
            )
            if answer == QMessageBox.StandardButton.Cancel:
                return
            if answer == QMessageBox.StandardButton.Save:
                self.tabs.setCurrentIndex(index)
                if not self._save():
                    return
        self.tabs.removeTab(index)
        editor.deleteLater()
        self._update_editor_actions()

    def _tab_title(self, editor: PddlEditor) -> str:
        name = os.path.basename(editor.file_path) if editor.file_path else "untitled.pddl"
        return f"*{name}" if editor.is_modified else name

    def _on_editor_changed(self, editor: PddlEditor) -> None:
        index = self.tabs.indexOf(editor)
        if index != -1:
            self.tabs.setTabText(index, self._tab_title(editor))
        self._update_status()

    def _update_status(self, *_args) -> None:
        editor = self._current_editor()
        if editor is None:
            self.status_label.setText("")
            return
        line, column = editor.getCursorPosition()
        balance = editor.paren_balance()
        if balance == 0:
            balance_text = _("parentheses balanced")
        elif balance > 0:
            balance_text = _("{count} unclosed '('").format(count=balance)
        else:
            balance_text = _("{count} unmatched ')'").format(count=-balance)
        position = _("Ln {line}, Col {column}").format(line=line + 1, column=column + 1)
        self.status_label.setText(f"{position}    {balance_text}")

    # -- saving and validation ---------------------------------------------

    def _find_editor(self, kind: str) -> PddlEditor | None:
        for index in range(self.tabs.count()):
            editor = self.tabs.widget(index)
            if isinstance(editor, PddlEditor) and classify(editor.text()) == kind:
                return editor
        return None

    def _validate_editor(self, editor: PddlEditor) -> list[Diagnostic]:
        source = editor.text()
        domain_info = None
        if classify(source) == "problem":
            domain_editor = self._find_editor("domain")
            if domain_editor is not None:
                domain_info = extract_domain_info(domain_editor.text())
        return validate_source(source, domain_info)

    def _validate_and_show(self, editor: PddlEditor) -> list[Diagnostic]:
        diagnostics = self._validate_editor(editor)
        self._show_diagnostics(editor, diagnostics)
        return diagnostics

    def _show_diagnostics(self, editor: PddlEditor, diagnostics: list[Diagnostic]) -> None:
        editor.show_diagnostics(diagnostics)
        self.diagnostics_list.clear()
        if not diagnostics:
            self.diagnostics_dock.hide()
            return
        for diagnostic in diagnostics:
            item = QListWidgetItem(
                f"{diagnostic.line}:{diagnostic.column}  {diagnostic.severity}: {diagnostic.message}"
            )
            item.setData(
                Qt.ItemDataRole.UserRole,
                (editor, diagnostic.line - 1, diagnostic.column - 1, diagnostic.severity),
            )
            theme = current_theme()
            item.setForeground(
                QColor(theme.error if diagnostic.severity == "error" else theme.warning)
            )
            self.diagnostics_list.addItem(item)
        self.diagnostics_dock.show()
        self.diagnostics_dock.raise_()

    def _goto_diagnostic(self, item: QListWidgetItem) -> None:
        data = item.data(Qt.ItemDataRole.UserRole)
        if not data:
            return
        editor, line, column, _severity = data
        if isinstance(editor, PddlEditor):
            self.tabs.setCurrentWidget(editor)
            editor.goto_position(line, column)

    def _save(self) -> bool:
        editor = self._current_editor()
        if editor is None:
            return False
        diagnostics = self._validate_and_show(editor)
        errors = [diagnostic for diagnostic in diagnostics if diagnostic.severity == "error"]
        if errors:
            file_name = self._tab_title(editor).lstrip("*")
            message = ngettext(
                "{count} error found in {file}.",
                "{count} errors found in {file}.",
                len(errors),
            ).format(count=len(errors), file=file_name)
            box = QMessageBox(
                QMessageBox.Icon.Warning,
                _("Syntax check failed"),
                f"{message}\n\n{_('The file has not been saved yet.')}",
                parent=self,
            )
            save_button = box.addButton(_("Save anyway"), QMessageBox.ButtonRole.AcceptRole)
            box.addButton(_("Cancel"), QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() is not save_button:
                return False
        if editor.file_path is None:
            return self._save_as(editor)
        return self._write_file(editor, editor.file_path)

    def _save_as(self, editor: PddlEditor | None = None) -> bool:
        editor = editor or self._current_editor()
        if editor is None:
            return False
        kind = classify(editor.text())
        if editor.file_path:
            default = editor.file_path
        else:
            name = "problem.pddl" if kind == "problem" else "domain.pddl"
            default = os.path.join(self._last_directory(), name)
        path, _selected = QFileDialog.getSaveFileName(
            self, _("Save PDDL file"), default, self._pddl_filter()
        )
        if not path:
            return False
        if not Path(path).suffix:
            path += ".pddl"
        return self._write_file(editor, path)

    def _write_file(self, editor: PddlEditor, path: str) -> bool:
        try:
            Path(path).write_text(editor.text(), encoding="utf-8")
        except OSError as exc:
            QMessageBox.critical(self, _("Save failed"), str(exc))
            return False
        editor.file_path = path
        editor.is_modified = False
        self._remember_directory(path)
        index = self.tabs.indexOf(editor)
        if index != -1:
            self.tabs.setTabText(index, os.path.basename(path))
        self.statusBar().showMessage(_("Saved {path}").format(path=path), 4000)
        self._update_status()
        return True

    # -- planner ------------------------------------------------------------

    def _set_active_planner(self, kind: str) -> None:
        self.settings.active_planner = kind
        action = self.use_metric_ff_action if kind == PLANNER_METRIC_FF else self.use_ff_action
        if not action.isChecked():
            action.setChecked(True)
        self._refresh_planner_path_label()
        self.statusBar().showMessage(
            _("Using the {planner} planner").format(planner=PLANNER_LABELS[kind]), 4000
        )

    def _configure_planner(self, kind: str) -> None:
        current = self.settings.planner_path(kind)
        start_dir = os.path.dirname(current) if current else os.path.expanduser("~")
        label = PLANNER_LABELS[kind]
        path, _selected = QFileDialog.getOpenFileName(
            self,
            _("Select the {planner} planner executable").format(planner=label),
            start_dir,
            _("All files (*);;Executables (*.exe)"),
        )
        if not path:
            return
        self.settings.set_planner_path(kind, path)
        self._refresh_planner_path_label()
        self.statusBar().showMessage(
            _("{planner} planner path set to {path}").format(planner=label, path=path), 5000
        )

    def _set_language(self, code: str) -> None:
        if code == self.settings.language:
            return
        self.settings.language = code
        box = QMessageBox(
            QMessageBox.Icon.Information,
            _("Language change"),
            _("The language will change after restarting PDDL GUI."),
            parent=self,
        )
        restart_button = box.addButton(_("Restart now"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(_("Later"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is restart_button and self.close():
            QProcess.startDetached(sys.executable, ["-m", "pddl_gui"])

    def _set_autocompletion(self, enabled: bool) -> None:
        self.settings.autocompletion = enabled
        for index in range(self.tabs.count()):
            editor = self.tabs.widget(index)
            if isinstance(editor, PddlEditor):
                editor.set_autocompletion_enabled(enabled)

    def _set_theme(self, name: str) -> None:
        if name == self.settings.theme:
            return
        self.settings.theme = name
        self.theme = apply_theme(QApplication.instance(), name)
        action = self.theme_actions.get(name)
        if action is not None and not action.isChecked():
            action.setChecked(True)
        for index in range(self.tabs.count()):
            editor = self.tabs.widget(index)
            if isinstance(editor, PddlEditor):
                editor.apply_theme()
        self.output_panel.apply_theme()
        self._apply_diagnostics_theme()

    def _apply_diagnostics_theme(self) -> None:
        theme = current_theme()
        for index in range(self.diagnostics_list.count()):
            item = self.diagnostics_list.item(index)
            data = item.data(Qt.ItemDataRole.UserRole)
            if not data:
                continue
            severity = data[3] if len(data) > 3 else "warning"
            item.setForeground(QColor(theme.error if severity == "error" else theme.warning))

    def _run_planner(self) -> None:
        if self.planner.is_running():
            QMessageBox.information(
                self, _("Planner running"), _("The planner is already running.")
            )
            return
        domain_editor = self._find_editor("domain")
        problem_editor = self._find_editor("problem")
        if domain_editor is None or problem_editor is None:
            QMessageBox.warning(
                self,
                _("Cannot run the planner"),
                _("Open a PDDL domain file and a PDDL problem file first."),
            )
            return
        kind = self.settings.active_planner
        label = PLANNER_LABELS[kind]
        planner_path = self.settings.planner_path(kind)
        if not planner_path or not os.path.isfile(planner_path):
            box = QMessageBox(
                QMessageBox.Icon.Information,
                _("{planner} planner not configured").format(planner=label),
                _("The path to the {planner} planner is not configured. Configure it now?").format(
                    planner=label
                ),
                parent=self,
            )
            configure_button = box.addButton(_("Configure…"), QMessageBox.ButtonRole.AcceptRole)
            box.addButton(_("Cancel"), QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() is not configure_button:
                return
            self._configure_planner(kind)
            planner_path = self.settings.planner_path(kind)
            if not planner_path:
                return
        self.statusBar().showMessage(_("Running {planner} planner…").format(planner=label))
        self.output_dock.show()
        self.output_dock.raise_()
        self.planner.run(
            planner_path,
            domain_editor.text(),
            problem_editor.text(),
            self.settings.timeout_ms,
            planner_name=label,
        )

    def _on_planner_finished(self, run: PlannerRun) -> None:
        self.output_panel.set_run(run)
        self.output_dock.show()
        self.output_dock.raise_()
        self.save_output_action.setEnabled(True)
        plan = self.output_panel.plan
        if run.error:
            self.statusBar().showMessage(run.error, 8000)
        elif plan is not None and plan.solved:
            message = ngettext(
                "{planner}: plan found ({count} step)",
                "{planner}: plan found ({count} steps)",
                len(plan.steps),
            ).format(planner=run.planner_name, count=len(plan.steps))
            self.statusBar().showMessage(message, 8000)
        else:
            self.statusBar().showMessage(
                _("{planner}: no plan found.").format(planner=run.planner_name), 8000
            )

    # -- find and replace ---------------------------------------------------

    def _find_replace_dialog(self) -> FindReplaceDialog:
        if self._find_dialog is None:
            self._find_dialog = FindReplaceDialog(self._current_editor, self)
        return self._find_dialog

    def _show_find_dialog(self, replace: bool = False) -> None:
        self._find_replace_dialog().open_for(replace)

    def _find_next(self) -> None:
        dialog = self._find_replace_dialog()
        if dialog.search_edit.text():
            dialog.find_next()
        else:
            dialog.open_for(replace=False)

    def _find_previous(self) -> None:
        dialog = self._find_replace_dialog()
        if dialog.search_edit.text():
            dialog.find_previous()
        else:
            dialog.open_for(replace=False)

    # -- misc ---------------------------------------------------------------

    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            _("About PDDL GUI"),
            f"<b>PDDL GUI</b> {__version__}<br>"
            + _("Edit PDDL domain and problem files, validate them, and run the FF or Metric-FF planner.")
            + "<br><br>"
            + _("Built with PyQt6 and QScintilla."),
        )

    def closeEvent(self, event) -> None:
        modified = [
            self.tabs.widget(index)
            for index in range(self.tabs.count())
            if isinstance(self.tabs.widget(index), PddlEditor) and self.tabs.widget(index).is_modified
        ]
        if modified:
            answer = QMessageBox.question(
                self,
                _("Unsaved changes"),
                ngettext(
                    "{count} file has unsaved changes. Quit anyway?",
                    "{count} files have unsaved changes. Quit anyway?",
                    len(modified),
                ).format(count=len(modified)),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return

        paths: list[str] = []
        active_index = 0
        current_index = self.tabs.currentIndex()
        for index in range(self.tabs.count()):
            editor = self.tabs.widget(index)
            if isinstance(editor, PddlEditor) and editor.file_path:
                if index <= current_index:
                    active_index = len(paths)
                paths.append(editor.file_path)
        self.settings.save_session(paths, active_index)
        self.settings.save_window_state(self)
        event.accept()
