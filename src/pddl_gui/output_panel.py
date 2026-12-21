"""Docked panel showing raw and formatted planner output, with save support."""

from __future__ import annotations

import json
from pathlib import Path

from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .i18n import _, ngettext
from .pddl.ff_output import PlanResult, parse_ff_output
from .planner import PlannerRun
from .theme import current_theme


class OutputPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._run: PlannerRun | None = None
        self._plan: PlanResult | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        header = QHBoxLayout()
        self.header_label = QLabel(_("Planner output"))
        header.addWidget(self.header_label)
        header.addStretch(1)
        self.save_button = QPushButton(_("Save Output…"))
        header.addWidget(self.save_button)
        layout.addLayout(header)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)

        self.raw_view = QPlainTextEdit()
        self.raw_view.setReadOnly(True)
        self.raw_view.setFont(QFont("Monospace", 10))
        self.tabs.addTab(self.raw_view, _("Raw"))

        formatted = QWidget()
        formatted_layout = QVBoxLayout(formatted)
        formatted_layout.setContentsMargins(4, 4, 4, 4)
        self.status_label = QLabel(_("Run the planner to see output."))
        self.status_label.setWordWrap(True)
        formatted_layout.addWidget(self.status_label)

        self.steps_table = QTableWidget(0, 3)
        self.steps_table.setHorizontalHeaderLabels([_("Step"), _("Action"), _("Arguments")])
        self.steps_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.steps_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.steps_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.steps_table.verticalHeader().setVisible(False)
        self.steps_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        formatted_layout.addWidget(self.steps_table, 1)

        self.messages_view = QPlainTextEdit()
        self.messages_view.setReadOnly(True)
        self.messages_view.setMaximumHeight(110)
        self.messages_view.setPlaceholderText(_("Planner messages"))
        formatted_layout.addWidget(self.messages_view)

        self.tabs.addTab(formatted, _("Formatted"))

    @property
    def plan(self) -> PlanResult | None:
        return self._plan

    def set_run(self, run: PlannerRun) -> None:
        self._run = run
        self.header_label.setText(_("{planner} planner output").format(planner=run.planner_name))
        combined = run.combined_output
        if run.error:
            combined = f"{run.error}\n\n{combined}".strip()
        self.raw_view.setPlainText(combined)
        self._plan = parse_ff_output(run.combined_output)
        self._populate_formatted(run)

    def _populate_formatted(self, run: PlannerRun) -> None:
        plan = self._plan
        assert plan is not None
        theme = current_theme()

        if run.timed_out:
            status, color = _("Planner timed out."), theme.warning
        elif run.error:
            status, color = run.error, theme.error
        elif plan.solved:
            status = ngettext(
                "Plan found: {count} step.",
                "Plan found: {count} steps.",
                len(plan.steps),
            ).format(count=len(plan.steps))
            if plan.time_spent is not None:
                status += " " + _("Time spent: {time} s.").format(time=f"{plan.time_spent:g}")
            color = theme.success
        else:
            status, color = _("No plan found."), theme.error

        self.status_label.setText(status)
        self.status_label.setStyleSheet(f"color: {color}; font-weight: bold;")

        self.steps_table.setRowCount(len(plan.steps))
        for row, step in enumerate(plan.steps):
            self.steps_table.setItem(row, 0, QTableWidgetItem(str(step.index)))
            self.steps_table.setItem(row, 1, QTableWidgetItem(step.action))
            self.steps_table.setItem(row, 2, QTableWidgetItem(" ".join(step.arguments)))

        if plan.messages:
            self.messages_view.setPlainText("\n".join(plan.messages))
        else:
            self.messages_view.clear()

        self.tabs.setCurrentIndex(1 if plan.solved else 0)

    def apply_theme(self) -> None:
        if self._run is not None and self._plan is not None:
            self._populate_formatted(self._run)

    def save_output(self, parent=None) -> bool:
        parent = parent or self
        if self._run is None:
            QMessageBox.information(
                parent, _("Save planner output"), _("Run the planner first.")
            )
            return False

        markdown_filter = _("Markdown (*.md)")
        text_filter = _("Text (*.txt)")
        json_filter = _("JSON (*.json)")
        path, selected_filter = QFileDialog.getSaveFileName(
            parent,
            _("Save planner output"),
            "planner-output.md",
            f"{markdown_filter};;{text_filter};;{json_filter}",
        )
        if not path:
            return False
        if not Path(path).suffix:
            suffix = {markdown_filter: ".md", json_filter: ".json"}.get(selected_filter, ".txt")
            path += suffix

        plan = self._plan
        suffix = Path(path).suffix.lower()
        if suffix == ".json" and plan is not None:
            content = json.dumps(plan.to_dict(), indent=2)
        elif suffix == ".md" and plan is not None:
            content = plan.to_markdown()
        else:
            content = self.raw_view.toPlainText()

        try:
            Path(path).write_text(content, encoding="utf-8")
        except OSError as exc:
            QMessageBox.critical(parent, _("Save failed"), str(exc))
            return False
        return True
