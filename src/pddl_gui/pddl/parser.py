"""S-expression parser for PDDL files."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..i18n import _
from .tokenizer import Token, TokenKind, tokenize


@dataclass(frozen=True)
class Atom:
    value: str
    start: int
    end: int
    kind: TokenKind


@dataclass
class ListExpr:
    items: list["Expr"]
    start: int
    end: int


Expr = Atom | ListExpr


@dataclass(frozen=True)
class ParseIssue:
    message: str
    start: int
    end: int


@dataclass
class ParseResult:
    expressions: list[Expr] = field(default_factory=list)
    issues: list[ParseIssue] = field(default_factory=list)


def parse(source: str) -> ParseResult:
    """Parse *source* into top-level S-expressions, collecting errors instead of raising."""
    tokens = [token for token in tokenize(source) if token.kind is not TokenKind.COMMENT]
    result = ParseResult()
    stack: list[tuple[ListExpr, Token]] = []

    for token in tokens:
        if token.kind is TokenKind.LPAREN:
            stack.append((ListExpr([], token.start, token.end), token))
        elif token.kind is TokenKind.RPAREN:
            if not stack:
                result.issues.append(ParseIssue(_("Unmatched ')'"), token.start, token.end))
                continue
            node, _open = stack.pop()
            node.end = token.end
            if stack:
                stack[-1][0].items.append(node)
            else:
                result.expressions.append(node)
        else:
            atom = Atom(token.value, token.start, token.end, token.kind)
            if stack:
                stack[-1][0].items.append(atom)
            else:
                result.expressions.append(atom)

    for _open, open_token in stack:
        result.issues.append(ParseIssue(_("Unclosed '(' opened here"), open_token.start, open_token.end))

    return result


def is_atom(expr: Expr) -> bool:
    return isinstance(expr, Atom)


def atom_value(expr: Expr) -> str | None:
    return expr.value if isinstance(expr, Atom) else None


def head(expr: Expr) -> str | None:
    """Lower-cased head atom of a list expression, if it has one."""
    if isinstance(expr, ListExpr) and expr.items and isinstance(expr.items[0], Atom):
        return expr.items[0].value.lower()
    return None
