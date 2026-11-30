"""Token to Head/Event. Knows the syntax and the modifier vocabulary."""

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence

from .errors import ParseError
from .lexer import (ALIAS_RE, DRUM_DIRECT_RE, HEAD_FRET_RE, HEAD_PITCH_RE,
                    TAIL_RE, TUPLET_RE, find_duration_colon, split_top)
from .modifiers import CONFLICTS, DYNAMIC_VELOCITY, LEGATO, MOD_FAMILY, \
    TIE_FORBIDDEN
from .model import Event, Head
from .registry import KitEntry
from .theory import (DOT_FACTOR, DURATION_BASE, default_tuplet_normal,
                     midi_of, spell)

MOD_NAMES = frozenset(
    {"acc", "marc", "ferm", "st", "ten", "ghost", "pm", "let", "ho", "po",
     "sl", "harm", "trem", "pizz", "arco", "ped", "breath"}
) | frozenset(DYNAMIC_VELOCITY)


@dataclass
class Context:
    """Everything the parser needs to know about one track."""

    family: str
    is_drum: bool
    tuning: List[int] = field(default_factory=list)
    capo: int = 0
    frets: int = 24
    kit: Dict[str, KitEntry] = field(default_factory=dict)
    prefer_flats: bool = False

    @property
    def strings(self) -> int:
        return len(self.tuning)


def parse_modifiers(text: str) -> Dict[str, Any]:
    mods: Dict[str, Any] = {}
    if not text.strip():
        raise ParseError("V-070", "empty modifier list")
    for raw in text.split(","):
        token = raw.strip()
        if not token:
            raise ParseError("V-070", "empty modifier")
        if token in DYNAMIC_VELOCITY:
            if any(name in DYNAMIC_VELOCITY for name in mods):
                raise ParseError("V-070", "two dynamics on one event")
            mods[token] = True
        elif token.startswith("v="):
            try:
                value = int(token[2:])
            except ValueError:
                raise ParseError("V-077", f"bad velocity {token!r}")
            if not 1 <= value <= 127:
                raise ParseError("V-077", "v= must be 1..127")
            mods["v"] = value
        elif token.startswith("bend="):
            try:
                amount = Fraction(token[5:])
            except (ValueError, ZeroDivisionError):
                raise ParseError("V-077", f"bad bend {token!r}")
            if amount not in (Fraction(1, 2), Fraction(1),
                              Fraction(3, 2), Fraction(2)):
                raise ParseError("V-077", "bend must be 0.5, 1, 1.5 or 2")
            mods["bend"] = amount
        elif token in MOD_NAMES:
            if token in mods:
                raise ParseError("V-070", f"duplicate modifier {token!r}")
            mods[token] = True
        else:
            raise ParseError("V-070", f"unknown modifier {token!r}")

    keys = set(mods)
    for group in CONFLICTS:
        if group <= keys:
            raise ParseError("V-073",
                             f"conflicting modifiers {sorted(group)}")
    return mods


def parse_head(text: str, ctx: Context) -> Head:
    if ctx.is_drum:
        direct = DRUM_DIRECT_RE.match(text)
        if direct:
            value = int(direct.group(1))
            if not 0 <= value <= 127:
                raise ParseError("V-031", f"dN out of range: {text}")
            step, alter, octave = spell(value, False)
            return Head("drum", value, step, alter, octave, alias=text)
        if not ALIAS_RE.match(text):
            raise ParseError("V-031", f"bad drum alias {text!r}")
        entry = ctx.kit.get(text)
        if entry is None:
            raise ParseError("V-031", f"unknown drum alias {text!r}")
        return Head("drum", entry.note, entry.step, 0, entry.octave, alias=text)

    fret = HEAD_FRET_RE.match(text)
    if fret:
        string, number = int(fret.group(1)), int(fret.group(2))
        if not ctx.tuning:
            raise ParseError("V-045", f"fret notation without strings: {text}")
        if not 1 <= string <= ctx.strings:
            raise ParseError("V-044", f"string {string} out of range")
        if number > ctx.frets - ctx.capo:
            raise ParseError("V-045",
                             f"fret {number} exceeds {ctx.frets - ctx.capo}")
        value = ctx.tuning[string - 1] + ctx.capo + number
        step, alter, octave = spell(value, ctx.prefer_flats)
        return Head("fret", value, step, alter, octave, string, number)

    match = HEAD_PITCH_RE.match(text)
    if not match:
        raise ParseError("V-043", f"bad head {text!r}")
    step = match.group(1)
    accidental = match.group(2) or ""
    alter = accidental.count("#") - accidental.count("b")
    octave = int(match.group(3))
    forced = int(match.group(4)) if match.group(4) else None
    value = midi_of(step, alter, octave)
    if not 0 <= value <= 127:
        raise ParseError("V-043", f"MIDI value out of range in {text!r}")
    if forced is not None and ctx.tuning:
        if not 1 <= forced <= ctx.strings:
            raise ParseError("V-044", f"string {forced} out of range")
    return Head("pitch", value, step, alter, octave, forced)


def parse_event(text: str, ctx: Context) -> Event:
    cut = find_duration_colon(text)
    if cut < 0:
        raise ParseError("V-041", f"no duration in {text!r}")
    head_text, tail = text[:cut], text[cut + 1:]

    match = TAIL_RE.match(tail)
    if not match:
        raise ParseError("V-041", f"bad duration tail {tail!r}")
    base, dots_text, tilde, mod_text = match.groups()
    dots = len(dots_text) if dots_text else 0
    length = DURATION_BASE[base] * DOT_FACTOR[dots]
    mods = parse_modifiers(mod_text) if mod_text is not None else {}
    tie = bool(tilde)

    if head_text == "r":
        if tie:
            raise ParseError("V-050", "a rest cannot be tied")
        if any(name not in DYNAMIC_VELOCITY for name in mods):
            raise ParseError("V-050", "a rest accepts only a dynamic")
        return Event("rest", [], base, dots, length, False, mods)

    if head_text.startswith("[") and head_text.endswith("]"):
        inner = head_text[1:-1]
        if not inner.strip():
            raise ParseError("V-046", "empty chord")
        heads: List[Head] = []
        per_head_tie = False
        for part in split_top(inner):
            part = part.strip()
            if not part:
                raise ParseError("V-046", "empty chord head")
            head_tie = part.endswith("~")
            if head_tie:
                per_head_tie = True
                part = part[:-1]
            head = parse_head(part, ctx)
            head.tie_out = head_tie
            heads.append(head)
        if per_head_tie and tie:
            raise ParseError("V-051", "chord tie and per-head tie together")
        event = Event("chord", heads, base, dots, length, tie, mods)
    else:
        event = Event("note", [parse_head(head_text, ctx)], base, dots,
                      length, tie, mods)

    if tie:
        for head in event.heads:
            head.tie_out = True
    if any(head.tie_out for head in event.heads):
        bad = TIE_FORBIDDEN & set(mods)
        if bad:
            raise ParseError("V-074", f"tied note carries {sorted(bad)}")
    return event


def parse_voice(tokens: Sequence[str], ctx: Context) -> List[Event]:
    events: List[Event] = []
    for token in tokens:
        match = TUPLET_RE.match(token)
        if not match:
            events.append(parse_event(token, ctx))
            continue
        actual = int(match.group(1))
        normal = int(match.group(2)) if match.group(2) else \
            default_tuplet_normal(actual)
        if not 2 <= actual <= 16:
            raise ParseError("V-061", f"tuplet N out of range: {actual}")
        if not 1 <= normal <= 16 or normal == actual:
            raise ParseError("V-061", f"tuplet ratio {actual}:{normal} invalid")
        members = [m.strip() for m in split_top(match.group(3), ", ")]
        members = [m for m in members if m]
        if not members:
            raise ParseError("V-061", "empty tuplet")
        for member in members:
            if TUPLET_RE.match(member):
                raise ParseError("V-061", "nested tuplets")
            event = parse_event(member, ctx)
            event.length = event.length * Fraction(normal, actual)
            event.tuplet = (actual, normal)
            events.append(event)
    return events
