"""Persisted application settings (planner paths, active planner, timeout)."""

from __future__ import annotations

from PyQt6.QtCore import QSettings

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
