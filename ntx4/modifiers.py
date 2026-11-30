"""Modifier vocabulary and the performance numbers derived from it."""

import math
from fractions import Fraction
from typing import Any, Dict

DYNAMIC_VELOCITY = {"ppp": 16, "pp": 32, "p": 48, "mp": 64,
                    "mf": 80, "f": 96, "ff": 112, "fff": 127}

FAMILIES = ("fretted", "bowed", "keyboard", "mallets", "wind", "voice", "drums")
ALL = frozenset(FAMILIES)
NO_DRUMS = ALL - {"drums"}

MOD_FAMILY: Dict[str, frozenset] = {
    "acc": ALL, "marc": ALL, "ferm": ALL, "v": ALL,
    "st": NO_DRUMS, "ten": NO_DRUMS,
    "ghost": frozenset({"fretted", "drums"}),
    "pm": frozenset({"fretted"}),
    "let": frozenset({"fretted", "keyboard", "mallets"}),
    "ho": frozenset({"fretted"}),
    "po": frozenset({"fretted"}),
    "sl": frozenset({"fretted", "bowed"}),
    "bend": frozenset({"fretted"}),
    "harm": frozenset({"fretted", "bowed"}),
    "trem": frozenset({"fretted", "bowed", "keyboard", "mallets", "drums"}),
    "pizz": frozenset({"bowed"}),
    "arco": frozenset({"bowed"}),
    "ped": frozenset({"keyboard", "mallets"}),
    "breath": frozenset({"wind", "voice"}),
}
for _name in DYNAMIC_VELOCITY:
    MOD_FAMILY[_name] = ALL

CONFLICTS = (
    frozenset({"ho", "po"}), frozenset({"ho", "sl"}), frozenset({"po", "sl"}),
    frozenset({"pm", "let"}), frozenset({"st", "ten"}),
    frozenset({"acc", "marc"}), frozenset({"pizz", "arco"}),
    frozenset({"let", "st"}), frozenset({"let", "ho"}),
    frozenset({"let", "po"}), frozenset({"let", "sl"}),
    frozenset({"trem", "let"}), frozenset({"trem", "ho"}),
    frozenset({"trem", "po"}), frozenset({"trem", "sl"}),
    frozenset({"trem", "bend"}),
)
TIE_FORBIDDEN = frozenset({"st", "let", "ho", "po", "sl", "trem"})
LEGATO = ("ho", "po", "sl")

DEFAULT_LENGTH_FACTOR = Fraction(9, 10)
LENGTH_FACTORS = {"ten": Fraction(1), "pm": Fraction(3, 5), "st": Fraction(1, 2)}


def length_factor(mods: Dict[str, Any]) -> Fraction:
    present = [f for name, f in LENGTH_FACTORS.items() if name in mods]
    return min(present) if present else DEFAULT_LENGTH_FACTOR


def velocity(mods: Dict[str, Any], base: int, legato_target: bool) -> int:
    if "v" in mods:
        return max(1, min(127, int(mods["v"])))
    value = Fraction(base)
    if "pm" in mods:
        value *= Fraction(7, 10)
    if "ghost" in mods:
        value *= Fraction(1, 2)
    if "acc" in mods:
        value += 16
    if "marc" in mods:
        value += 24
    result = math.floor(value)
    if legato_target:
        result = result * 17 // 20
    return max(1, min(127, result))
