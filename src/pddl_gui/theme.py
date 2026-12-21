"""Light and dark color themes for the Qt UI and the PDDL editors."""

from __future__ import annotations

from dataclasses import dataclass

from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication


@dataclass(frozen=True)
class Theme:
    name: str
    dark: bool
    editor_background: str
    editor_foreground: str
    margin_background: str
    margin_foreground: str
    caret_line: str
    selection_background: str
    selection_foreground: str
    match_brace_background: str
    match_brace_foreground: str
    unmatched_brace_foreground: str
    error: str
    warning: str
    success: str
    section_backgrounds: dict[str, str]


LIGHT = Theme(
    name="light",
    dark=False,
    editor_background="#ffffff",
    editor_foreground="#1f2328",
    margin_background="#f6f8fa",
    margin_foreground="#57606a",
    caret_line="#f6f8fa",
    selection_background="#b6d7ff",
    selection_foreground="#1f2328",
    match_brace_background="#ddf4ff",
    match_brace_foreground="#0550ae",
    unmatched_brace_foreground="#d1242f",
    error="#d1242f",
    warning="#bf8700",
    success="#116329",
    section_backgrounds={
        ":predicates": "#eef4ff",
        ":functions": "#eef9fb",
        ":action": "#f3edff",
        ":objects": "#eefbf1",
        ":init": "#fff6e5",
        ":metric": "#fdeef0",
    },
)

DARK = Theme(
    name="dark",
    dark=True,
    editor_background="#1e1f22",
    editor_foreground="#dfe1e5",
    margin_background="#26282b",
    margin_foreground="#9da0a8",
    caret_line="#26282b",
    selection_background="#2f5b9e",
    selection_foreground="#ffffff",
    match_brace_background="#2f4a6b",
    match_brace_foreground="#6daafc",
    unmatched_brace_foreground="#ff6b6b",
    error="#ff6b6b",
    warning="#e3b341",
    success="#73c991",
    section_backgrounds={
        ":predicates": "#1c2b3a",
        ":functions": "#1a2f33",
        ":action": "#2a2238",
        ":objects": "#1c3024",
        ":init": "#332b1a",
        ":metric": "#352227",
    },
)

THEMES = {LIGHT.name: LIGHT, DARK.name: DARK}
_current = LIGHT


def get_theme(name: str) -> Theme:
    return THEMES.get(name, LIGHT)


def current_theme() -> Theme:
    return _current


def set_current_theme(name: str) -> Theme:
    global _current
    _current = get_theme(name)
    return _current


def _dark_palette() -> QPalette:
    palette = QPalette()
    text = QColor("#dfe1e5")
    palette.setColor(QPalette.ColorRole.Window, QColor("#1e1f22"))
    palette.setColor(QPalette.ColorRole.WindowText, text)
    palette.setColor(QPalette.ColorRole.Base, QColor("#2b2d30"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#26282b"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#2b2d30"))
    palette.setColor(QPalette.ColorRole.ToolTipText, text)
    palette.setColor(QPalette.ColorRole.Text, text)
    palette.setColor(QPalette.ColorRole.Button, QColor("#2b2d30"))
    palette.setColor(QPalette.ColorRole.ButtonText, text)
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#ff6b6b"))
    palette.setColor(QPalette.ColorRole.Link, QColor("#6daafc"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#3574f0"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#8c8f94"))
    palette.setColor(QPalette.ColorRole.Light, QColor("#3a3d41"))
    palette.setColor(QPalette.ColorRole.Midlight, QColor("#313438"))
    palette.setColor(QPalette.ColorRole.Mid, QColor("#26282b"))
    palette.setColor(QPalette.ColorRole.Dark, QColor("#151619"))
    palette.setColor(QPalette.ColorRole.Shadow, QColor("#0f1012"))
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
    ):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#6f737a"))
    return palette


def build_palette(theme: Theme, app: QApplication | None = None) -> QPalette:
    if theme.dark:
        return _dark_palette()
    app = app or QApplication.instance()
    return app.style().standardPalette() if app is not None else QPalette()


def apply_theme(app: QApplication | None, name: str) -> Theme:
    """Activate *name* globally and return the theme object."""
    theme = set_current_theme(name)
    if app is not None:
        if app.style().objectName().lower() != "fusion":
            app.setStyle("Fusion")
        app.setPalette(build_palette(theme, app))
    return theme
