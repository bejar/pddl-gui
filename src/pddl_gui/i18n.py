"""Gettext helpers shared by the Qt UI and the Qt-free PDDL modules."""

from __future__ import annotations

import gettext
from pathlib import Path

LOCALE_DIR = Path(__file__).resolve().parent / "locale"
DOMAIN = "pddl_gui"
SUPPORTED_LANGUAGES = ("en", "es", "ca")
DEFAULT_LANGUAGE = "en"

_translation: gettext.NullTranslations = gettext.NullTranslations()
_current_language = DEFAULT_LANGUAGE


def _base_language(name: str | None) -> str:
    if not name:
        return ""
    return name.replace("-", "_").split(".")[0].split("_")[0].lower()


def resolve_language(setting: str | None, system_locale: str | None) -> str:
    """Resolve a saved setting ('system', 'en', 'es', 'ca') and the system locale.

    Any regional variant maps to the generic catalog: ``es_ES``/``es_MX`` -> ``es``,
    ``ca_ES`` -> ``ca``. Unsupported locales fall back to English.
    """
    if setting and setting != "system":
        candidate = _base_language(setting)
        if candidate in SUPPORTED_LANGUAGES:
            return candidate
    candidate = _base_language(system_locale)
    if candidate in SUPPORTED_LANGUAGES:
        return candidate
    return DEFAULT_LANGUAGE


def install_language(language: str) -> None:
    """Load the gettext catalog for *language* (falls back to English)."""
    global _translation, _current_language
    if language not in SUPPORTED_LANGUAGES:
        language = DEFAULT_LANGUAGE
    _current_language = language
    _translation = gettext.translation(
        DOMAIN,
        localedir=str(LOCALE_DIR),
        languages=[language],
        fallback=True,
    )


def current_language() -> str:
    return _current_language


def _(message: str) -> str:
    return _translation.gettext(message)


def ngettext(singular: str, plural: str, count: int) -> str:
    return _translation.ngettext(singular, plural, count)
