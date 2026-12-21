from pathlib import Path

import pytest

from pddl_gui.i18n import resolve_language


@pytest.mark.parametrize(
    ("setting", "system_locale", "expected"),
    [
        ("system", "es_ES.UTF-8", "es"),
        ("system", "ca_ES.UTF-8", "ca"),
        ("system", "en_US.UTF-8", "en"),
        ("system", "de_DE", "en"),
        ("en", "ca_ES", "en"),
        ("es", "ca_ES", "es"),
        ("ca", "es_ES", "ca"),
        ("es_MX", "en_US", "es"),
        (None, "ca_ES@valencia", "ca"),
        ("bogus", "fr_FR", "en"),
        ("", "", "en"),
    ],
)
def test_resolve_language(setting, system_locale, expected):
    assert resolve_language(setting, system_locale) == expected


def _is_translated(message) -> bool:
    if message.fuzzy:
        return False
    if isinstance(message.string, tuple):
        return bool(message.string) and all(part.strip() for part in message.string)
    return bool(message.string and message.string.strip())


def test_catalogs_are_complete():
    from babel.messages.pofile import read_po

    locale_dir = Path(__file__).resolve().parents[1] / "src" / "pddl_gui" / "locale"
    with (locale_dir / "pddl_gui.pot").open("rb") as fh:
        template = read_po(fh)
    template_ids = {message.id for message in template if message.id}

    for language in ("es", "ca"):
        with (locale_dir / language / "LC_MESSAGES" / "pddl_gui.po").open("rb") as fh:
            catalog = read_po(fh)
        translated = {
            message.id for message in catalog if message.id and _is_translated(message)
        }
        assert template_ids - translated == set(), language
