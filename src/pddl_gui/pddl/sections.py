"""Annotate PDDL tokens with the section they belong to."""

from __future__ import annotations

from dataclasses import dataclass

from .tokenizer import Token, TokenKind

TRACKED_SECTIONS = (":predicates", ":functions", ":action", ":objects", ":init", ":metric")
_TRACKED = frozenset(TRACKED_SECTIONS)


@dataclass(frozen=True)
class SectionToken:
    token: Token
    section: str | None  # e.g. ":init" while inside that section


@dataclass
class _Frame:
    section: str | None
    expect_head: bool = True


def annotate_sections(tokens: list[Token]) -> list[SectionToken]:
    """Tag every token with the tracked section it belongs to, if any.

    Nested lists inherit the section, so an action's ``:parameters``,
    ``:precondition`` and ``:effect`` all belong to ``:action``.
    """
    annotated: list[SectionToken] = []
    stack: list[_Frame] = []

    for token in tokens:
        if token.kind is TokenKind.LPAREN:
            if stack:
                stack[-1].expect_head = False
            inherited = stack[-1].section if stack else None
            annotated.append(SectionToken(token, inherited))
            stack.append(_Frame(inherited))
        elif token.kind is TokenKind.RPAREN:
            frame = stack.pop() if stack else _Frame(None)
            annotated.append(SectionToken(token, frame.section))
        else:
            if stack:
                frame = stack[-1]
                if frame.expect_head and token.kind is not TokenKind.COMMENT:
                    frame.expect_head = False
                    if token.kind is TokenKind.SECTION and token.value.lower() in _TRACKED:
                        frame.section = token.value.lower()
                section = frame.section
            else:
                section = None
            annotated.append(SectionToken(token, section))

    return annotated
