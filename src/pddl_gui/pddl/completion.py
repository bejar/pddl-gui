"""PDDL vocabulary and helpers used for editor autocompletion."""

from __future__ import annotations

from collections.abc import Iterable

SECTIONS: tuple[str, ...] = (
    ":requirements",
    ":types",
    ":constants",
    ":predicates",
    ":functions",
    ":action",
    ":durative-action",
    ":derived",
    ":objects",
    ":init",
    ":goal",
    ":metric",
    ":constraints",
    ":length",
    ":domain",
    ":parameters",
    ":precondition",
    ":effect",
    ":duration",
    ":condition",
    ":cost",
)

REQUIREMENTS: tuple[str, ...] = (
    ":strips",
    ":typing",
    ":negative-preconditions",
    ":disjunctive-preconditions",
    ":equality",
    ":existential-preconditions",
    ":universal-preconditions",
    ":conditional-effects",
    ":numeric-fluents",
    ":object-fluents",
    ":durative-actions",
    ":duration-inequalities",
    ":continuous-effects",
    ":action-costs",
)

KEYWORDS: tuple[str, ...] = (
    "define",
    "domain",
    "problem",
    "and",
    "or",
    "not",
    "imply",
    "forall",
    "exists",
    "when",
    "assign",
    "increase",
    "decrease",
    "minimize",
    "maximize",
    "total-cost",
)

STATIC_WORDS: tuple[str, ...] = SECTIONS + REQUIREMENTS + KEYWORDS

# Word characters understood by PDDL, including the ':' of section keywords,
# the '?' of variables and the '-' of compound names such as total-cost.
WORD_CHARACTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_:?-"


def static_words() -> list[str]:
    """The built-in PDDL words, sorted and de-duplicated."""
    return sorted(set(STATIC_WORDS))


def matching_words(prefix: str, words: Iterable[str]) -> list[str]:
    """Words starting with *prefix* (case-insensitive), sorted."""
    lowered = prefix.lower()
    return sorted({word for word in words if word.lower().startswith(lowered)})


def word_prefix(text: str, position: int) -> str:
    """The PDDL word ending at *position* in *text*."""
    start = position
    while start > 0 and text[start - 1] in WORD_CHARACTERS:
        start -= 1
    return text[start:position]


def completion_candidates(prefix: str) -> list[str]:
    """Static PDDL words that start with *prefix*."""
    return matching_words(prefix, STATIC_WORDS)
