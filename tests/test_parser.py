from pddl_gui.pddl.parser import ListExpr, parse


def test_parses_nested_expression():
    result = parse("(define (domain d) (:predicates (p ?x)))")
    assert not result.issues
    assert len(result.expressions) == 1
    root = result.expressions[0]
    assert isinstance(root, ListExpr)
    assert len(root.items) == 3
    predicates = root.items[2]
    assert isinstance(predicates, ListExpr)


def test_comments_are_ignored():
    result = parse("; comment with (unbalanced\n(define (domain d))")
    assert not result.issues
    assert len(result.expressions) == 1


def test_unmatched_closing_paren():
    result = parse("(define (domain d)))")
    assert len(result.issues) == 1
    assert result.issues[0].message == "Unmatched ')'"


def test_unclosed_open_paren():
    result = parse("(define (domain d)")
    assert result.issues
    assert "Unclosed '('" in result.issues[0].message


def test_positions_are_offsets_into_source():
    source = "(foo bar)"
    result = parse(source)
    root = result.expressions[0]
    assert isinstance(root, ListExpr)
    assert root.start == 0
    assert root.end == len(source)
