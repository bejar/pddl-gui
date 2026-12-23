from pddl_gui.editor import PddlEditor
from pddl_gui.pddl.completion import (
    KEYWORDS,
    REQUIREMENTS,
    SECTIONS,
    WORD_CHARACTERS,
    completion_candidates,
    matching_words,
    static_words,
    word_prefix,
)


def test_static_words_are_sorted_and_unique():
    words = static_words()
    assert words == sorted(set(words))
    assert ":init" in words
    assert ":strips" in words
    assert ":precondition" in words
    assert ":effect" in words
    assert "forall" in words


def test_section_and_requirement_words_are_colon_prefixed():
    assert all(word.startswith(":") for word in SECTIONS + REQUIREMENTS)
    assert all(not word.startswith(":") for word in KEYWORDS)


def test_matching_words_is_case_insensitive_and_prefix_only():
    words = [":init", ":invented", ":goal", "init", "forall", "Forall"]
    assert matching_words(":INI", words) == [":init"]
    assert matching_words(":INV", words) == [":invented"]
    assert matching_words("FO", words) == ["Forall", "forall"]
    assert matching_words("", [":goal", ":init"]) == [":goal", ":init"]
    assert matching_words("zzz", words) == []


def test_word_characters_cover_pddl_tokens():
    for character in "aZ0_:?-":
        assert character in WORD_CHARACTERS


def test_word_prefix_uses_pddl_word_characters():
    text = "(:init (at ?x - block) (total-cost))"
    position = text.index(":init") + len(":init")
    assert word_prefix(text, position) == ":init"
    position = text.index("?x") + len("?x")
    assert word_prefix(text, position) == "?x"
    position = text.index("total-cost") + len("total-c")
    assert word_prefix(text, position) == "total-c"


def test_completion_candidates_contains_only_static_words():
    assert ":objects" in completion_candidates(":ob")
    assert ":object-fluents" in completion_candidates(":ob")
    assert completion_candidates("box") == []
    assert completion_candidates("zzz") == []


def test_editor_shows_completion_for_a_single_match(qt_app):
    editor = PddlEditor()
    editor.show()
    editor.set_text("(:go")
    editor.setCursorPosition(0, 4)
    editor._show_completion()
    assert editor.isListActive()
    editor.cancelList()
    editor.deleteLater()


def test_editor_does_not_complete_names_already_in_the_document(qt_app):
    editor = PddlEditor()
    editor.show()
    editor.set_text("(:objects box1)\n(bo")
    line = editor.lines() - 1
    editor.setCursorPosition(line, editor.lineLength(line))
    editor._show_completion()
    assert not editor.isListActive()
    editor.deleteLater()


def test_editor_does_not_complete_inside_comments(qt_app):
    editor = PddlEditor()
    editor.show()
    editor.set_text("; :go")
    editor.setCursorPosition(0, 5)
    editor._show_completion()
    assert not editor.isListActive()
    editor.deleteLater()


def test_editor_autocompletion_can_be_disabled(qt_app):
    editor = PddlEditor()
    editor.show()
    editor.set_text("(:go")
    editor.setCursorPosition(0, 4)
    editor.set_autocompletion_enabled(False)
    editor._show_completion(force=True)
    assert not editor.isListActive()

    editor.set_autocompletion_enabled(True)
    editor._show_completion()
    assert editor.isListActive()
    editor.cancelList()
    editor.deleteLater()
