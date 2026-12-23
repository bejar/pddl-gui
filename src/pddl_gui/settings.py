"""Persisted application settings (planner paths, active planner, language, window state)."""

from __future__ import annotations

import json

from PyQt6.QtCore import QByteArray, QSettings

DEFAULT_TIMEOUT_MS = 60_000

PLANNER_FF = "ff"
PLANNER_METRIC_FF = "metric-ff"
PLANNER_KINDS = (PLANNER_FF, PLANNER_METRIC_FF)
PLANNER_LABELS = {PLANNER_FF: "FF", PLANNER_METRIC_FF: "Metric-FF"}
_PLANNER_KEYS = {PLANNER_FF: "planner/ff_path", PLANNER_METRIC_FF: "planner/metric_ff_path"}


class Settings:
    def __init__(self) -> None:
        self._settings = QSettings("pddl-gui", "pddl-gui")

    def planner_path(self, kind: str) -> str:
        key = _PLANNER_KEYS.get(kind, _PLANNER_KEYS[PLANNER_FF])
        return str(self._settings.value(key, "") or "")

    def set_planner_path(self, kind: str, path: str) -> None:
        key = _PLANNER_KEYS.get(kind, _PLANNER_KEYS[PLANNER_FF])
        self._settings.setValue(key, path)
        self._settings.sync()

    @property
    def active_planner(self) -> str:
        value = str(self._settings.value("planner/active", PLANNER_FF) or PLANNER_FF)
        return value if value in PLANNER_KINDS else PLANNER_FF

    @active_planner.setter
    def active_planner(self, kind: str) -> None:
        if kind not in PLANNER_KINDS:
            kind = PLANNER_FF
        self._settings.setValue("planner/active", kind)
        self._settings.sync()

    @property
    def language(self) -> str:
        """Saved UI language: 'system', 'en', 'es' or 'ca'."""
        return str(self._settings.value("ui/language", "system") or "system")

    @language.setter
    def language(self, value: str) -> None:
        self._settings.setValue("ui/language", value)
        self._settings.sync()

    @property
    def theme(self) -> str:
        """Saved UI theme: 'light' or 'dark'."""
        value = str(self._settings.value("ui/theme", "light") or "light")
        return value if value in ("light", "dark") else "light"

    @theme.setter
    def theme(self, value: str) -> None:
        if value not in ("light", "dark"):
            value = "light"
        self._settings.setValue("ui/theme", value)
        self._settings.sync()

    @property
    def autocompletion(self) -> bool:
        """Whether editor autocompletion is enabled."""
        value = self._settings.value("ui/autocompletion", True)
        if isinstance(value, str):
            return value.strip().lower() not in ("false", "0", "")
        return bool(value)

    @autocompletion.setter
    def autocompletion(self, enabled: bool) -> None:
        self._settings.setValue("ui/autocompletion", bool(enabled))
        self._settings.sync()

    @property
    def last_directory(self) -> str:
        """Directory of the last file opened or saved."""
        return str(self._settings.value("files/last_directory", "") or "")

    @last_directory.setter
    def last_directory(self, directory: str) -> None:
        self._settings.setValue("files/last_directory", directory)
        self._settings.sync()

    def save_window_state(self, window) -> None:
        """Persist the window geometry, position and dock layout."""
        self._settings.setValue("window/geometry", window.saveGeometry())
        self._settings.setValue("window/state", window.saveState())
        self._settings.sync()

    def restore_window_state(self, window) -> None:
        geometry = self._settings.value("window/geometry")
        state = self._settings.value("window/state")
        if geometry is not None:
            window.restoreGeometry(QByteArray(geometry))
        if state is not None:
            window.restoreState(QByteArray(state))

    def save_session(self, paths: list[str], active_index: int) -> None:
        """Persist the open file tabs and the active tab index."""
        self._settings.setValue("session/open_files", json.dumps(paths))
        self._settings.setValue("session/active_index", int(active_index))
        self._settings.sync()

    def load_session(self) -> tuple[list[str], int]:
        raw = self._settings.value("session/open_files", "")
        try:
            paths = json.loads(raw) if raw else []
        except (TypeError, ValueError):
            paths = []
        if not isinstance(paths, list):
            paths = []
        paths = [path for path in paths if isinstance(path, str)]
        try:
            active_index = int(self._settings.value("session/active_index", 0))
        except (TypeError, ValueError):
            active_index = 0
        return paths, active_index

    @property
    def ff_path(self) -> str:
        """Backwards-compatible accessor for the non-metric FF path."""
        return self.planner_path(PLANNER_FF)

    @ff_path.setter
    def ff_path(self, path: str) -> None:
        self.set_planner_path(PLANNER_FF, path)

    @property
    def timeout_ms(self) -> int:
        try:
            return int(self._settings.value("planner/timeout_ms", DEFAULT_TIMEOUT_MS))
        except (TypeError, ValueError):
            return DEFAULT_TIMEOUT_MS
