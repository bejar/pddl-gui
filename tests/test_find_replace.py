import pytest

from pddl_gui.editor import PddlEditor
from pddl_gui.find_replace_dialog import FindReplaceDialog


@pytest.fixture
def editor(qt_app):
    widget = PddlEditor()
    widget.set_text("foo bar Foo foobar\nfoo\n")
    yield widget
    widget.deleteLater()


@pytest.fixture
def dialog(editor):
    widget = FindReplaceDialog(lambda: editor)
    yield widget
    widget.close()
    widget.deleteLater()


def test_find_next_is_case_insensitive_by_default(dialog, editor):
    dialog.search_edit.setText("foo")
    assert dialog.find_next()
    assert editor.selectedText() == "foo"
    assert dialog.find_next()
    assert editor.selectedText() == "Foo"


def test_case_sensitive_search(dialog, editor):
    dialog.case_checkbox.setChecked(True)
    dialog.search_edit.setText("foo")
    assert dialog.find_next()
    assert dialog.find_next()
    assert editor.selectedText() == "foo"


def test_wrap_around(dialog, editor):
    dialog.search_edit.setText("foo")
    last_line = editor.lines() - 1
    editor.setCursorPosition(last_line, editor.lineLength(last_line))
    assert dialog.find_next()
    line_from, index_from, _line_to, _index_to = editor.getSelection()
    assert (line_from, index_from) == (0, 0)


def test_no_matches(dialog):
    dialog.search_edit.setText("zzz")
    assert not dialog.find_next()
    assert "No matches" in dialog.status_label.text()


def test_replace_current(dialog, editor):
    dialog.case_checkbox.setChecked(True)
    dialog.search_edit.setText("Foo")
    dialog.replace_edit.setText("baz")
    assert dialog.find_next()
    assert editor.selectedText() == "Foo"
    dialog.replace_current()
    assert editor.text().startswith("foo bar baz")
    assert "Foo" not in editor.text()


def test_replace_all_does_not_rematch_replacements(dialog, editor):
    editor.set_text("a aa")
    dialog.search_edit.setText("a")
    dialog.replace_edit.setText("aa")
    dialog.replace_all()
    assert editor.text() == "aa aaaa"


def test_regex_replace_all(dialog, editor):
    editor.set_text("x1 x2 x3")
    dialog.regex_checkbox.setChecked(True)
    dialog.search_edit.setText(r"x\d")
    dialog.replace_edit.setText("y")
    dialog.replace_all()
    assert editor.text() == "y y y"


def test_zero_length_regex_replace_all(dialog, editor):
    editor.set_text("ab")
    dialog.regex_checkbox.setChecked(True)
    dialog.search_edit.setText("^")
    dialog.replace_edit.setText(">")
    dialog.replace_all()
    assert editor.text() == ">ab"
