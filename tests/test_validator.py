from pddl_gui.pddl.validator import (
    classify,
    extract_domain_info,
    validate_source,
)

DOMAIN = """(define (domain gripper)
  (:requirements :strips)
  (:predicates (room ?r) (ball ?b) (at ?b ?r) (at-robby ?r) (free ?g))
  (:action move
    :parameters (?from ?to)
    :precondition (and (room ?from) (room ?to) (at-robby ?from))
    :effect (and (at-robby ?to) (not (at-robby ?from))))
  (:action pick
    :parameters (?ball ?room ?gripper)
    :precondition (and (at ?ball ?room) (at-robby ?room) (free ?gripper))
    :effect (and (not (at ?ball ?room)))))
"""

PROBLEM = """(define (problem gripper-1)
  (:domain gripper)
  (:objects rooma roomb ball1 left)
  (:init (at-robby rooma) (at ball1 rooma) (free left))
  (:goal (at ball1 roomb)))
"""


def errors(diagnostics):
    return [d for d in diagnostics if d.severity == "error"]


def warnings(diagnostics):
    return [d for d in diagnostics if d.severity == "warning"]


def test_valid_domain_has_no_errors():
    assert not errors(validate_source(DOMAIN))


def test_valid_problem_against_domain_has_no_errors_or_warnings():
    info = extract_domain_info(DOMAIN)
    assert info is not None
    diagnostics = validate_source(PROBLEM, info)
    assert not errors(diagnostics)
    assert not warnings(diagnostics)


def test_unbalanced_parentheses_is_an_error():
    diagnostics = validate_source("(define (domain d)")
    assert errors(diagnostics)


def test_empty_file_is_an_error():
    diagnostics = validate_source("   \n")
    assert errors(diagnostics)
    assert "empty" in errors(diagnostics)[0].message.lower()


def test_top_level_must_be_define():
    diagnostics = validate_source("(domain d)")
    assert errors(diagnostics)
    assert "define" in errors(diagnostics)[0].message


def test_problem_domain_name_mismatch():
    info = extract_domain_info(DOMAIN)
    problem = PROBLEM.replace("(:domain gripper)", "(:domain other)")
    diagnostics = validate_source(problem, info)
    assert any("names domain 'other'" in d.message for d in errors(diagnostics))


def test_undeclared_predicate_is_a_warning():
    info = extract_domain_info(DOMAIN)
    problem = PROBLEM.replace("(free left)", "(holding ball1)")
    diagnostics = validate_source(problem, info)
    assert any("not declared" in d.message for d in warnings(diagnostics))


def test_predicate_arity_mismatch_is_a_warning():
    info = extract_domain_info(DOMAIN)
    problem = PROBLEM.replace("(at ball1 rooma)", "(at ball1)")
    diagnostics = validate_source(problem, info)
    assert any("expects 2 argument(s)" in d.message for d in warnings(diagnostics))


def test_unknown_action_keyword_is_a_warning():
    domain = DOMAIN.replace(":effect (and (at-robby ?to) (not (at-robby ?from)))",
                            ":effects (and (at-robby ?to))")
    diagnostics = validate_source(domain)
    assert any("Unknown action keyword" in d.message for d in warnings(diagnostics))


def test_parameters_must_be_lists():
    domain = DOMAIN.replace(":parameters (?from ?to)", ":parameters ?from")
    diagnostics = validate_source(domain)
    assert any("parenthesized list" in d.message for d in errors(diagnostics))


def test_line_and_column_are_one_based():
    diagnostics = validate_source("(define (domain d)\n  (:bogus))")
    assert diagnostics
    first = diagnostics[0]
    assert first.line >= 1
    assert first.column >= 1


def test_classify():
    assert classify(DOMAIN) == "domain"
    assert classify(PROBLEM) == "problem"
    assert classify("(foo)") is None
    assert classify("") is None


def test_extract_domain_info():
    info = extract_domain_info(DOMAIN)
    assert info is not None
    assert info.name == "gripper"
    assert info.predicates["at"] == 2
    assert info.predicates["free"] == 1
    assert info.actions == {"move", "pick"}
