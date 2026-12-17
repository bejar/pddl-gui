"""A small PDDL tokenizer shared by the editor lexer and the validator."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class TokenKind(str, Enum):
    COMMENT = "comment"
    LPAREN = "lparen"
    RPAREN = "rparen"
    KEYWORD = "keyword"  # define, domain, problem
    SECTION = "section"  # :action, :requirements, ...
    VARIABLE = "variable"  # ?x
    NUMBER = "number"
    HYPHEN = "hyphen"
    EQUALS = "equals"
    NAME = "name"


KEYWORDS = {"define", "domain", "problem"}

_WHITESPACE = set(" \t\r\n")
_DELIMITERS = _WHITESPACE | set("();")
_NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?$")


@dataclass(frozen=True)
class Token:
    kind: TokenKind
    value: str
    start: int
    end: int


def _classify(value: str) -> TokenKind:
    if value.startswith(":"):
        return TokenKind.SECTION
    if value.startswith("?"):
        return TokenKind.VARIABLE
    if value == "-":
        return TokenKind.HYPHEN
    if value == "=":
        return TokenKind.EQUALS
    if value.lower() in KEYWORDS:
        return TokenKind.KEYWORD
    if _NUMBER_RE.match(value):
        return TokenKind.NUMBER
    return TokenKind.NAME


def tokenize(source: str) -> list[Token]:
    """Split *source* into tokens. Comments run from ';' to the end of the line."""
    tokens: list[Token] = []
    i, length = 0, len(source)
    while i < length:
        ch = source[i]
        if ch in _WHITESPACE:
            i += 1
            continue
        if ch == ";":
            end = source.find("\n", i)
            if end == -1:
                end = length
            tokens.append(Token(TokenKind.COMMENT, source[i:end], i, end))
            i = end
            continue
        if ch == "(":
            tokens.append(Token(TokenKind.LPAREN, ch, i, i + 1))
            i += 1
            continue
        if ch == ")":
            tokens.append(Token(TokenKind.RPAREN, ch, i, i + 1))
            i += 1
            continue
        start = i
        while i < length and source[i] not in _DELIMITERS:
            i += 1
        value = source[start:i]
        tokens.append(Token(_classify(value), value, start, i))
    return tokens
