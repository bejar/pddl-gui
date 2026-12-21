from pddl_gui.pddl.sections import annotate_sections
from pddl_gui.pddl.tokenizer import tokenize

DOMAIN = """(define (domain d)
  (:requirements :strips)
  (:predicates (at ?b) (clear))
  (:functions (total-cost))
  (:action move
    :parameters (?b)
    :precondition (holding ?b)
    :effect (and (holding ?b) (clear))))
"""

PROBLEM = """(define (problem p)
  (:domain d)
  (:objects box1 box2)
  (:init (at box1))
  (:goal (at box2))
  (:metric minimize (total-cost)))
"""


def sections_of(source: str, value: str) -> list[str | None]:
    return [
        item.section
        for item in annotate_sections(tokenize(source))
        if item.token.value == value
    ]


def test_domain_sections_are_tagged():
    assert sections_of(DOMAIN, "at") == [":predicates"]
    assert sections_of(DOMAIN, "clear")[0] == ":predicates"
    assert sections_of(DOMAIN, "total-cost") == [":functions"]
    assert sections_of(DOMAIN, ":functions") == [":functions"]
    assert sections_of(DOMAIN, ":parameters") == [":action"]
    assert sections_of(DOMAIN, "holding") == [":action", ":action"]


def test_untracked_sections_have_no_tag():
    assert sections_of(DOMAIN, ":requirements") == [None]
    assert sections_of(DOMAIN, ":strips") == [None]
    assert sections_of(DOMAIN, "define") == [None]
    assert sections_of(DOMAIN, "d") == [None]


def test_problem_sections_are_tagged():
    assert sections_of(PROBLEM, ":objects") == [":objects"]
    assert sections_of(PROBLEM, "box1") == [":objects", ":init"]
    assert sections_of(PROBLEM, ":init") == [":init"]
    assert sections_of(PROBLEM, ":goal") == [None]
    assert sections_of(PROBLEM, "at") == [":init", None]
    assert sections_of(PROBLEM, ":metric") == [":metric"]
    assert sections_of(PROBLEM, "total-cost") == [":metric"]


def test_unclosed_section_keeps_tagging():
    annotated = annotate_sections(tokenize("(:init (at box1)"))
    tail = [item for item in annotated if item.token.value in {"at", "box1"}]
    assert [item.section for item in tail] == [":init", ":init"]
