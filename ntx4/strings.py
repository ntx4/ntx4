"""String and fret assignment for fretted and bowed instruments."""

from typing import List, Optional, Sequence, Tuple

from .model import Head


def candidates(head: Head, tuning: Sequence[int], capo: int, frets: int,
               family: str) -> List[Tuple[int, int]]:
    options: List[Tuple[int, int]] = []
    for index, open_value in enumerate(tuning, start=1):
        if head.forced_string and index != head.forced_string:
            continue
        if family == "fretted":
            fret = head.midi - (open_value + capo)
            if 0 <= fret <= frets - capo:
                options.append((index, fret))
        elif head.midi >= open_value:
            options.append((index, head.midi - open_value))
    return options


def assign_strings(heads: Sequence[Head], tuning: Sequence[int], capo: int,
                   frets: int, family: str) -> Optional[List[Tuple[int, int]]]:
    """Deterministic assignment minimising (hand span, sum of frets).

    Returns None when the chord cannot be played.
    """
    pool = [candidates(h, tuning, capo, frets, family) for h in heads]
    if any(not options for options in pool):
        return None

    best: Optional[Tuple[Tuple[int, int, Tuple[int, ...]], List[Tuple[int, int]]]] = None

    def walk(index: int, used: frozenset, acc: List[Tuple[int, int]]) -> None:
        nonlocal best
        if index == len(pool):
            frets_used = [f for _s, f in acc]
            key = (max(frets_used) - min(frets_used), sum(frets_used),
                   tuple(s for s, _f in acc))
            if best is None or key < best[0]:
                best = (key, list(acc))
            return
        for string, fret in pool[index]:
            if string in used:
                continue
            acc.append((string, fret))
            walk(index + 1, used | {string}, acc)
            acc.pop()

    walk(0, frozenset(), [])
    return best[1] if best else None


def shared_string(a: int, b: int, tuning: Sequence[int], capo: int,
                  frets: int) -> bool:
    for open_value in tuning:
        first = a - (open_value + capo)
        second = b - (open_value + capo)
        if 0 <= first <= frets - capo and 0 <= second <= frets - capo:
            return True
    return False
