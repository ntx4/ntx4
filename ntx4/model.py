"""Plain data structures shared by the parser and the writers."""

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Dict, List, Optional, Tuple

from .modifiers import DYNAMIC_VELOCITY


@dataclass
class Head:
    kind: str                        # "pitch" | "fret" | "drum"
    midi: int
    step: str = "C"
    alter: int = 0
    octave: int = 4
    forced_string: Optional[int] = None
    fret: Optional[int] = None
    alias: str = ""
    tie_out: bool = False
    tie_in: bool = False
    legato_in: Optional[str] = None   # "ho" | "po" | "sl"
    string_hint: Optional[int] = None
    fret_hint: Optional[int] = None


@dataclass
class Event:
    kind: str                         # "note" | "chord" | "rest"
    heads: List[Head]
    base: str
    dots: int
    length: Fraction
    tie: bool
    mods: Dict[str, Any] = field(default_factory=dict)
    tuplet: Optional[Tuple[int, int]] = None
    bar: int = 0
    bar_start: Fraction = Fraction(0)
    bar_len: Fraction = Fraction(4)
    onset: Fraction = Fraction(0)
    staff: int = 1
    voice: int = 1
    dyn: int = 80
    next_ev: Optional["Event"] = None

    @property
    def dynamic_name(self) -> Optional[str]:
        for name in DYNAMIC_VELOCITY:
            if name in self.mods:
                return name
        return None


@dataclass
class Bar:
    number: int
    start: Fraction
    length: Fraction
    time: str
    key: str
    tempo: int
    section: Optional[str] = None


@dataclass
class Span:
    channel: int
    midi: int
    start: Fraction
    end: Fraction
    written_end: Fraction
    velocity: int
    order: int
    track_id: str
    event: Event
    head: Head
