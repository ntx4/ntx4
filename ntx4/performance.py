"""Tie chains, spans and the MusicXML divisions value.

No MIDI or XML bytes here: this layer answers "what sounds, when".
"""

import itertools
import math
from fractions import Fraction
from typing import Dict, Iterator, List, Tuple

from .document import Document
from .model import Event, Head, Span
from .modifiers import LEGATO, length_factor, velocity

PPQ = 960


def tick(value: Fraction) -> int:
    return math.floor(value * PPQ)


def lcm(a: int, b: int) -> int:
    return a * b // math.gcd(a, b)


def sound_end(event: Event) -> Fraction:
    if "let" in event.mods:
        return event.bar_start + event.bar_len
    if set(event.mods) & set(LEGATO):
        return event.onset + event.length
    return event.onset + event.length * length_factor(event.mods)


def chain_end(event: Event, head: Head) -> Tuple[Event, Head]:
    current_event, current_head = event, head
    guard = 0
    while current_head.tie_out and guard < 256:
        following = current_event.next_ev
        if following is None:
            break
        match = next((h for h in following.heads
                      if h.midi == current_head.midi), None)
        if match is None:
            break
        current_event, current_head = following, match
        guard += 1
    return current_event, current_head


def collect_spans(track, order: Iterator[int]) -> List[Span]:
    spans: List[Span] = []
    for event in sorted(track.all_events(), key=lambda e: e.onset):
        if event.kind == "rest":
            continue
        for head in event.heads:
            if head.tie_in:
                continue
            last_event, _last_head = chain_end(event, head)
            written_end = last_event.onset + last_event.length
            value = velocity(event.mods, event.dyn,
                            head.legato_in is not None)
            if "trem" in event.mods:
                strokes = max(1, int(event.length // Fraction(1, 8)))
                step = event.length / strokes
                for index in range(strokes):
                    start = event.onset + step * index
                    spans.append(Span(track.channel, head.midi, start,
                                      start + step, written_end, value,
                                      next(order), track.id, event, head))
            else:
                spans.append(Span(track.channel, head.midi, event.onset,
                                  sound_end(last_event), written_end, value,
                                  next(order), track.id, event, head))
    return spans


def resolve_overlaps(spans: List[Span]) -> List[Span]:
    groups: Dict[Tuple[int, int], List[Span]] = {}
    for span in spans:
        groups.setdefault((span.channel, span.midi), []).append(span)
    result: List[Span] = []
    for group in groups.values():
        group.sort(key=lambda s: (s.start, s.order))
        kept: List[Span] = []
        for span in group:
            if kept and kept[-1].start == span.start:
                kept[-1].end = max(kept[-1].end, span.end)
                kept[-1].velocity = max(kept[-1].velocity, span.velocity)
                continue
            if kept and kept[-1].end > span.start:
                kept[-1].end = span.start
            kept.append(span)
        result.extend(kept)
    result.sort(key=lambda s: (s.start, s.order))
    return result


def compute_divisions(document: Document) -> int:
    common = 1
    for track in document.tracks:
        for event in track.all_events():
            common = lcm(common, event.length.denominator)
    return common * math.ceil(480 / common)


class Performance:
    def __init__(self, document: Document):
        self.document = document
        order = itertools.count()
        spans: List[Span] = []
        for track in document.tracks:
            spans.extend(collect_spans(track, order))
        self.spans = resolve_overlaps(spans)
        self.divisions = compute_divisions(document)

    def track_spans(self, track) -> List[Span]:
        return [span for span in self.spans if span.track_id == track.id]
