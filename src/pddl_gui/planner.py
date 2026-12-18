"""Runs an FF-family planner in a temporary directory and captures its output."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QTimer, pyqtSignal

from .i18n import _


@dataclass
class PlannerRun:
    planner_path: str
    exit_code: int | None
    timed_out: bool
    stdout: str
    stderr: str
    error: str | None = None
    planner_name: str = "FF"

    @property
    def combined_output(self) -> str:
        parts = [self.stdout]
        if self.stderr.strip():
            parts.append(self.stderr)
        return "\n".join(part for part in parts if part)


class Planner(QObject):
    """Asynchronous FF-family planner runner built on QProcess so the UI stays responsive."""

    finished = pyqtSignal(object)  # PlannerRun

    def __init__(self, parent=None):
        super().__init__(parent)
        self._process: QProcess | None = None
        self._timer: QTimer | None = None
        self._tmpdir: tempfile.TemporaryDirectory | None = None
        self._planner_path = ""
        self._planner_name = "FF"
        self._timeout_ms = 0
        self._timed_out = False
        self._active = False

    def is_running(self) -> bool:
        return self._active

    def run(
        self,
        planner_path: str,
        domain_text: str,
        problem_text: str,
        timeout_ms: int = 60_000,
        planner_name: str = "FF",
    ) -> None:
        if self._active:
            raise RuntimeError("The planner is already running")
        self._active = True
        self._timed_out = False
        self._planner_path = planner_path
        self._planner_name = planner_name
        self._timeout_ms = timeout_ms

        if not planner_path or not os.path.isfile(planner_path):
            self._finish_error(
                _(
                    "{planner} planner not found at '{path}'. "
                    "Use Planner → Configure Planner Path… to set it."
                ).format(planner=planner_name, path=planner_path or _("(not configured)"))
            )
            return

        self._tmpdir = tempfile.TemporaryDirectory(prefix="pddl-gui-")
        tmp = Path(self._tmpdir.name)
        (tmp / "domain.pddl").write_text(domain_text, encoding="utf-8")
        (tmp / "problem.pddl").write_text(problem_text, encoding="utf-8")

        process = QProcess(self)
        process.setWorkingDirectory(str(tmp))
        process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        process.finished.connect(self._on_finished)
        process.errorOccurred.connect(self._on_error)
        self._process = process

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._on_timeout)
        self._timer.start(timeout_ms)

        process.start(planner_path, ["-o", "domain.pddl", "-f", "problem.pddl"])
        if not process.waitForStarted(3000):
            self._on_error(QProcess.ProcessError.FailedToStart)

    def _on_timeout(self) -> None:
        if self._process is not None and self._active:
            self._timed_out = True
            self._process.kill()

    def _on_error(self, error: QProcess.ProcessError) -> None:
        if not self._active:
            return
        if error == QProcess.ProcessError.FailedToStart:
            self._finish_error(
                _("Could not start the {planner} planner. Check the configured path.").format(
                    planner=self._planner_name
                )
            )

    def _on_finished(self, exit_code: int, exit_status: QProcess.ExitStatus) -> None:
        if not self._active or self._process is None:
            return
        stdout = self._process.readAllStandardOutput().data().decode("utf-8", "replace")
        stderr = ""
        error = None
        if self._timed_out:
            seconds = self._timeout_ms / 1000
            error = _("The planner timed out after {seconds} s and was stopped.").format(
                seconds=f"{seconds:g}"
            )
        elif exit_status == QProcess.ExitStatus.CrashExit:
            error = _("The planner crashed (exit code {code}).").format(code=exit_code)
        self._finish(exit_code, stdout, stderr, error)

    def _finish_error(self, message: str) -> None:
        self._active = False
        self._stop_timer()
        self._cleanup()
        self.finished.emit(
            PlannerRun(
                planner_path=self._planner_path,
                exit_code=None,
                timed_out=False,
                stdout="",
                stderr="",
                error=message,
                planner_name=self._planner_name,
            )
        )

    def _finish(self, exit_code: int | None, stdout: str, stderr: str, error: str | None) -> None:
        self._active = False
        self._stop_timer()
        self._cleanup()
        self.finished.emit(
            PlannerRun(
                planner_path=self._planner_path,
                exit_code=exit_code,
                timed_out=self._timed_out,
                stdout=stdout,
                stderr=stderr,
                error=error,
                planner_name=self._planner_name,
            )
        )

    def _stop_timer(self) -> None:
        if self._timer is not None:
            self._timer.stop()
            self._timer.deleteLater()
            self._timer = None

    def _cleanup(self) -> None:
        if self._process is not None:
            self._process.deleteLater()
            self._process = None
        if self._tmpdir is not None:
            self._tmpdir.cleanup()
            self._tmpdir = None
