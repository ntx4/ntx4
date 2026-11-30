"""Splitting one measure string into tokens. No musical knowledge here."""

import re
from typing import List

TAIL_RE = re.compile(r"^([whqestx])(\.\.|\.)?(~)?(?:\(([^()]*)\))?$")
TUPLET_RE = re.compile(r"^(\d{1,2})(?::(\d{1,2}))?\{(.*)\}$")
DRUM_DIRECT_RE = re.compile(r"^d(\d{1,3})$")
HEAD_PITCH_RE = re.compile(r"^([A-G])(#{1,2}|b{1,2})?(-1|[0-9])(?:\^(\d{1,2}))?$")
HEAD_FRET_RE = re.compile(r"^t(\d{1,2})\.(\d{1,2})$")
ALIAS_RE = re.compile(r"^[A-Z][A-Za-z0-9]{0,11}$")


def lex_measure(text: str) -> List[str]:
    """Split on spaces at bracket depth zero."""
    tokens: List[str] = []
    buffer: List[str] = []
    depth = 0
    for char in text:
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        if char == " " and depth == 0:
            if buffer:
                tokens.append("".join(buffer))
                buffer = []
        else:
            buffer.append(char)
    if buffer:
        tokens.append("".join(buffer))
    return tokens


def split_top(text: str, separators: str = ",") -> List[str]:
    """Split on any of `separators` at bracket depth zero."""
    parts: List[str] = []
    buffer: List[str] = []
    depth = 0
    for char in text:
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        if depth == 0 and char in separators:
            parts.append("".join(buffer))
            buffer = []
        else:
            buffer.append(char)
    parts.append("".join(buffer))
    return parts


def find_duration_colon(token: str) -> int:
    """Index of the depth-zero colon that separates heads from duration."""
    depth = 0
    for index in range(len(token) - 1, -1, -1):
        char = token[index]
        if char in ")]}":
            depth += 1
        elif char in "([{":
            depth -= 1
        elif char == ":" and depth == 0:
            return index
    return -1
