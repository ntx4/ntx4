"""Standard MIDI File writer: format 1, division 960."""

import itertools
import math
from fractions import Fraction
from typing import List, Sequence, Tuple

from .document import Document
from .model import Span
from .performance import PPQ, Performance, chain_end, tick
from .theory import key_signature

PRIO_META, PRIO_OFF, PRIO_PEDAL_OFF = 0, 1, 2
PRIO_PROGRAM, PRIO_CC, PRIO_PEDAL_ON = 3, 4, 5
PRIO_BEND, PRIO_ON = 6, 7

MidiEvent = Tuple[int, int, int, bytes]


def vlq(value: int) -> bytes:
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(out))


def meta(kind: int, payload: bytes) -> bytes:
    return bytes([0xFF, kind]) + vlq(len(payload)) + payload


def meta_text(kind: int, text: str) -> bytes:
    return meta(kind, text.encode("utf-8"))


def meta_tempo(bpm: int) -> bytes:
    micro = max(1, min(0xFFFFFF, int(60_000_000 / bpm + 0.5)))
    return meta(0x51, micro.to_bytes(3, "big"))


def meta_time(numerator: int, denominator: int) -> bytes:
    exponent = int(round(math.log2(denominator)))
    return meta(0x58, bytes([numerator & 0xFF, exponent, 24, 8]))


def meta_key(fifths: int, minor: int) -> bytes:
    return meta(0x59, bytes([(fifths + 256) % 256, minor]))


def meta_end() -> bytes:
    return meta(0x2F, b"")


def cc(channel: int, controller: int, value: int) -> bytes:
    return bytes([0xB0 | (channel - 1), controller & 0x7F,
                  max(0, min(127, value))])


def program_change(channel: int, gm: int) -> bytes:
    return bytes([0xC0 | (channel - 1), (gm - 1) & 0x7F])


def pitch_wheel(channel: int, value: int) -> bytes:
    raw = max(0, min(16383, value + 8192))
    return bytes([0xE0 | (channel - 1), raw & 0x7F, (raw >> 7) & 0x7F])


def note_message(channel: int, value: int, vel: int, on: bool) -> bytes:
    return bytes([(0x90 if on else 0x80) | (channel - 1), value & 0x7F,
                  max(0, min(127, vel))])


def merge_intervals(intervals: List[Tuple[Fraction, Fraction]]
                    ) -> List[Tuple[Fraction, Fraction]]:
    merged: List[Tuple[Fraction, Fraction]] = []
    for start, stop in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], stop))
        else:
            merged.append((start, stop))
    return merged


def pedal_intervals(track) -> List[Tuple[Fraction, Fraction]]:
    out: List[Tuple[Fraction, Fraction]] = []
    for event in track.all_events():
        if "ped" not in event.mods or event.kind == "rest":
            continue
        if any(head.tie_in for head in event.heads):
            continue
        last, _head = chain_end(event, event.heads[0])
        out.append((event.onset, last.onset + last.length))
    return out


def program_changes(track) -> List[Tuple[Fraction, int]]:
    if track.is_drum:
        return []
    base = int(track.spec.get("gm", track.preset.gm))
    state = base
    out: List[Tuple[Fraction, int]] = []
    for event in sorted(track.all_events(), key=lambda e: e.onset):
        want = None
        if "pizz" in event.mods:
            want = 46
        elif "arco" in event.mods:
            want = base
        if want is None or want == state:
            continue
        state = want
        out.append((event.onset, want))
    return out


def track_events(track, spans: Sequence[Span], end: Fraction
                 ) -> List[MidiEvent]:
    events: List[MidiEvent] = []
    counter = itertools.count()

    def add(at: Fraction, priority: int, payload: bytes) -> None:
        events.append((tick(at), priority, next(counter), payload))

    add(Fraction(0), PRIO_META, meta_text(0x03, track.name))
    if not track.is_drum:
        gm = int(track.spec.get("gm", track.preset.gm))
        add(Fraction(0), PRIO_PROGRAM, program_change(track.channel, gm))
        if track.family == "fretted":
            for controller, value in ((101, 0), (100, 0), (6, 2), (38, 0),
                                      (101, 127), (100, 127)):
                add(Fraction(0), PRIO_CC,
                    cc(track.channel, controller, value))
        if "volume" in track.spec:
            add(Fraction(0), PRIO_CC,
                cc(track.channel, 7, track.spec["volume"]))
        if "pan" in track.spec:
            add(Fraction(0), PRIO_CC,
                cc(track.channel, 10, track.spec["pan"] + 64))

    for span in spans:
        add(span.start, PRIO_ON,
            note_message(track.channel, span.midi, span.velocity, True))
        off_tick = max(tick(span.start) + 1, tick(span.end))
        events.append((off_tick, PRIO_OFF, next(counter),
                       note_message(track.channel, span.midi, 0, False)))
        bend = span.event.mods.get("bend")
        if bend:
            amount = int(max(-8192, min(8191, bend * 4096)))
            hold = max(1, (off_tick - tick(span.start)) // 8)
            events.append((tick(span.start), PRIO_BEND, next(counter),
                           pitch_wheel(track.channel, 0)))
            events.append((tick(span.start) + hold, PRIO_BEND, next(counter),
                           pitch_wheel(track.channel, amount)))
            events.append((off_tick, PRIO_BEND, next(counter),
                           pitch_wheel(track.channel, 0)))

    for start, stop in merge_intervals(pedal_intervals(track)):
        on_tick = tick(start)
        off_tick = max(tick(stop), on_tick + 1)
        events.append((on_tick, PRIO_PEDAL_ON, next(counter),
                       cc(track.channel, 64, 127)))
        events.append((off_tick, PRIO_PEDAL_OFF, next(counter),
                       cc(track.channel, 64, 0)))

    for at, gm in program_changes(track):
        add(at, PRIO_PROGRAM, program_change(track.channel, gm))

    last = max([e[0] for e in events] + [tick(end)])
    events.append((last, PRIO_META, next(counter), meta_end()))
    return events


def conductor_events(document: Document) -> List[MidiEvent]:
    events: List[MidiEvent] = []
    counter = itertools.count()

    def add(at: Fraction, payload: bytes) -> None:
        events.append((tick(at), PRIO_META, next(counter), payload))

    add(Fraction(0), meta_text(0x03, document.title))
    previous = None
    for bar in document.bars:
        state = (bar.time, bar.key, bar.tempo)
        if state != previous:
            numerator, denominator = (int(x) for x in bar.time.split("/"))
            add(bar.start, meta_time(numerator, denominator))
            fifths, minor = key_signature(bar.key)
            add(bar.start, meta_key(fifths, minor))
            add(bar.start, meta_tempo(bar.tempo))
            previous = state
        if bar.section:
            add(bar.start, meta_text(0x06, bar.section))
    add(document.end, meta_end())
    return events


def chunk(events: Sequence[MidiEvent]) -> bytes:
    ordered = sorted(events, key=lambda e: (e[0], e[1], e[2]))
    body = bytearray()
    last = 0
    for at, _priority, _sequence, payload in ordered:
        body += vlq(max(0, at - last))
        body += payload
        last = at
    return b"MTrk" + len(body).to_bytes(4, "big") + bytes(body)


def write_midi(document: Document, performance: Performance,
               path: str) -> None:
    chunks = [conductor_events(document)]
    for track in document.tracks:
        chunks.append(track_events(track, performance.track_spans(track),
                                   document.end))
    header = (b"MThd" + (6).to_bytes(4, "big")
              + (1).to_bytes(2, "big")
              + len(chunks).to_bytes(2, "big")
              + PPQ.to_bytes(2, "big"))
    with open(path, "wb") as handle:
        handle.write(header)
        for events in chunks:
            handle.write(chunk(events))
