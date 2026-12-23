import os

import pytest
from PyQt6.QtCore import QSettings

from pddl_gui.main_window import MainWindow
from pddl_gui.theme import apply_theme


@pytest.fixture
def isolated_settings(monkeypatch, tmp_path):
    """Point every Settings() instance at a throw-away ini file."""
    ini_path = tmp_path / "settings.ini"
    monkeypatch.setattr(
        "pddl_gui.settings.QSettings",
        lambda *args, **kwargs: QSettings(str(ini_path), QSettings.Format.IniFormat),
    )
    return ini_path


def test_window_geometry_persists(qt_app, isolated_settings):
    window = MainWindow()
    window.resize(640, 480)
    window.move(100, 50)
    expected = window.geometry()
    window.close()

    restored = MainWindow()
    assert restored.size() == expected.size()
    assert restored.pos() == expected.topLeft()
    restored.close()


def test_last_directory_persists(qt_app, isolated_settings, tmp_path):
    target = tmp_path / "pddl_files"
    target.mkdir()

    window = MainWindow()
    window._remember_directory(str(target / "domain.pddl"))
    assert window._last_directory() == str(target)
    window.close()

    restored = MainWindow()
    assert restored._last_directory() == str(target)
    restored.close()


def test_invalid_last_directory_falls_back_to_home(qt_app, isolated_settings, tmp_path):
    window = MainWindow()
    window.settings.last_directory = str(tmp_path / "does-not-exist")
    assert window._last_directory() == os.path.expanduser("~")
    window.close()


def test_no_untitled_tab_at_startup(qt_app, isolated_settings):
    window = MainWindow()
    assert window.tabs.count() == 0
    assert not window.save_action.isEnabled()
    window.close()


def test_closing_last_tab_leaves_empty_workspace(qt_app, isolated_settings):
    window = MainWindow()
    window._new_file()
    assert window.tabs.count() == 1
    assert window.save_action.isEnabled()
    window._close_tab(0)
    assert window.tabs.count() == 0
    assert not window.save_action.isEnabled()
    window.close()


def test_new_action_adds_untitled_tab(qt_app, isolated_settings):
    window = MainWindow()
    window.new_action.trigger()
    assert window.tabs.count() == 1
    assert window.tabs.tabText(0) == "untitled.pddl"
    window.close()


def test_session_restores_open_tabs(qt_app, isolated_settings, tmp_path):
    first = tmp_path / "a.pddl"
    second = tmp_path / "b.pddl"
    first.write_text("(define (domain a))", encoding="utf-8")
    second.write_text("(define (domain b))", encoding="utf-8")

    window = MainWindow()
    window._open_editor(str(first))
    window._open_editor(str(second))
    window.tabs.setCurrentIndex(1)
    window.close()

    restored = MainWindow()
    assert restored.tabs.count() == 2
    assert [restored.tabs.widget(i).file_path for i in range(2)] == [
        str(first),
        str(second),
    ]
    assert restored.tabs.currentIndex() == 1
    restored.close()


def test_session_skips_missing_files(qt_app, isolated_settings, tmp_path):
    existing = tmp_path / "a.pddl"
    missing = tmp_path / "gone.pddl"
    existing.write_text("(define (domain a))", encoding="utf-8")
    missing.write_text("(define (domain b))", encoding="utf-8")

    window = MainWindow()
    window._open_editor(str(existing))
    window._open_editor(str(missing))
    window.close()
    missing.unlink()

    restored = MainWindow()
    assert restored.tabs.count() == 1
    assert restored.tabs.widget(0).file_path == str(existing)
    restored.close()


def test_untitled_tabs_are_not_restored(qt_app, isolated_settings):
    window = MainWindow()
    window.new_action.trigger()
    window.close()

    restored = MainWindow()
    assert restored.tabs.count() == 0
    restored.close()


def test_autocompletion_toggle_persists(qt_app, isolated_settings):
    window = MainWindow()
    assert window.settings.autocompletion is True
    assert window.autocompletion_action.isChecked()

    window.autocompletion_action.setChecked(False)
    assert window.settings.autocompletion is False
    window._new_file()
    assert not window.tabs.widget(0).autocompletion_enabled
    window.close()

    restored = MainWindow()
    assert restored.settings.autocompletion is False
    assert not restored.autocompletion_action.isChecked()
    restored._new_file()
    assert not restored.tabs.widget(0).autocompletion_enabled
    restored.close()


def test_theme_persists_between_sessions(qt_app, isolated_settings):
    window = MainWindow()
    assert window.settings.theme == "light"
    assert window.theme_actions["light"].isChecked()

    window._set_theme("dark")
    assert window.settings.theme == "dark"
    assert window.theme_actions["dark"].isChecked()
    window._new_file()
    assert window.tabs.widget(0).lexer().paper(0).name() == "#1e1f22"
    window.close()

    restored = MainWindow()
    assert restored.settings.theme == "dark"
    assert restored.theme_actions["dark"].isChecked()
    restored.close()
    apply_theme(qt_app, "light")
