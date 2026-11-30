"""Pitch, key and duration arithmetic. Every duration is a Fraction."""

import re
from fractions import Fraction
from typing import Dict, Tuple

STEP_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
STEPS = "CDEFGAB"

_SHARP = {0: ("C", 0), 1: ("C", 1), 2: ("D", 0), 3: ("D", 1),
          4: ("E", 0), 5: ("F", 0), 6: ("F", 1), 7: ("G", 0),
          8: ("G", 1), 9: ("A", 0), 10: ("A", 1), 11: ("B", 0)}
_FLAT = {0: ("C", 0), 1: ("D", -1), 2: ("D", 0), 3: ("E", -1),
         4: ("E", 0), 5: ("F", 0), 6: ("G", -1), 7: ("G", 0),
         8: ("A", -1), 9: ("A", 0), 10: ("B", -1), 11: ("B", 0)}

MAJOR_KEYS = {"Cb": -7, "Gb": -6, "Db": -5, "Ab": -4, "Eb": -3, "Bb": -2,
              "F": -1, "C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5,
              "F#": 6, "C#": 7}
MINOR_KEYS = {"Abm": -7, "Ebm": -6, "Bbm": -5, "Fm": -4, "Cm": -3, "Gm": -2,
              "Dm": -1, "Am": 0, "Em": 1, "Bm": 2, "F#m": 3, "C#m": 4,
              "G#m": 5, "D#m": 6, "A#m": 7}

_SHARP_ORDER = "FCGDAEB"
_FLAT_ORDER = "BEADGCF"

PITCH_NAME = re.compile(r"^([A-G])(#{1,2}|b{1,2})?(-1|[0-9])$")

DURATION_BASE = {"w": Fraction(4), "h": Fraction(2), "q": Fraction(1),
                 "e": Fraction(1, 2), "s": Fraction(1, 4),
                 "t": Fraction(1, 8), "x": Fraction(1, 16)}
DOT_FACTOR = {0: Fraction(1), 1: Fraction(3, 2), 2: Fraction(7, 4)}
NOTE_TYPE = {"w": "whole", "h": "half", "q": "quarter", "e": "eighth",
             "s": "16th", "t": "32nd", "x": "64th"}

_TUPLET_NORMAL = {2: 3, 4: 3, 8: 6, 16: 12}


def midi_of(step: str, alter: int, octave: int) -> int:
    return 12 * (octave + 1) + STEP_PC[step] + alter


def spell(value: int, prefer_flats: bool) -> Tuple[str, int, int]:
    """Best-effort spelling of a MIDI number."""
    step, alter = (_FLAT if prefer_flats else _SHARP)[value % 12]
    return step, alter, value // 12 - 1


def key_signature(name: str) -> Tuple[int, int]:
    """(fifths, minor flag) for a key name from the specification."""
    if name in MINOR_KEYS:
        return MINOR_KEYS[name], 1
    return MAJOR_KEYS[name], 0


def key_alters(fifths: int) -> Dict[str, int]:
    alters = {step: 0 for step in STEPS}
    if fifths > 0:
        for step in _SHARP_ORDER[:fifths]:
            alters[step] = 1
    elif fifths < 0:
        for step in _FLAT_ORDER[:-fifths]:
            alters[step] = -1
    return alters


def parse_pitch_name(name: str) -> Tuple[str, int, int]:
    match = PITCH_NAME.match(name)
    if not match:
        raise ValueError(f"bad pitch name {name!r}")
    accidental = match.group(2) or ""
    return (match.group(1), accidental.count("#") - accidental.count("b"),
            int(match.group(3)))


def pitch(name: str) -> int:
    return midi_of(*parse_pitch_name(name))


def default_tuplet_normal(actual: int) -> int:
    if actual in _TUPLET_NORMAL:
        return _TUPLET_NORMAL[actual]
    power = 1
    while power * 2 < actual:
        power *= 2
    return power
