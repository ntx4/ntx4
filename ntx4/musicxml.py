"""MusicXML 4.0 writer."""

import datetime
import xml.etree.ElementTree as ET
from fractions import Fraction
from typing import Any, Dict, List, Optional, Tuple

from .document import Document
from .errors import Diag
from .model import Event, Head
from .performance import PPQ, Performance, chain_end
from .theory import (NOTE_TYPE, STEPS, key_alters, key_signature, midi_of)
from .track import CLEFS

SOFTWARE = "ntx4.py"
VERSION = "4.0.0"

ACCIDENTAL_NAME = {-2: "flat-flat", -1: "flat", 0: "natural",
                   1: "sharp", 2: "double-sharp"}


def sub(parent: ET.Element, tag: str, text: Optional[Any] = None,
        **attrs: Any) -> ET.Element:
    element = ET.SubElement(parent, tag, {k: str(v) for k, v in attrs.items()})
    if text is not None:
        element.text = str(text)
    return element


def written_pitch(head: Head, transpose: Tuple[int, int, int],
                  mode: str) -> Tuple[str, int, int]:
    """Sounding head -> written spelling.

    MusicXML: sounding = written + chromatic + 12 * octave_change, and the
    diatonic step shifts by `diatonic` plus 7 * octave_change.
    """
    diatonic, chromatic, octave_change = transpose
    if mode == "concert" or transpose == (0, 0, 0):
        return head.step, head.alter, head.octave
    value = head.midi - chromatic - 12 * octave_change
    index = (7 * head.octave + STEPS.index(head.step)
             - diatonic - 7 * octave_change)
    step = STEPS[index % 7]
    octave = index // 7
    alter = value - midi_of(step, 0, octave)
    return step, alter, octave


class Writer:
    def __init__(self, document: Document, performance: Performance):
        self.document = document
        self.performance = performance
        self.divisions = performance.divisions
        self.warnings: List[Diag] = []

    # ---------------------------------------------------------- document
    def build(self) -> ET.ElementTree:
        root = ET.Element("score-partwise", {"version": "4.0"})
        sub(sub(root, "work"), "work-title", self.document.title)

        identification = sub(root, "identification")
        if self.document.composer:
            sub(identification, "creator", self.document.composer,
                type="composer")
        encoding = sub(identification, "encoding")
        sub(encoding, "software", f"{SOFTWARE} {VERSION}")
        sub(encoding, "encoding-date", datetime.date.today().isoformat())
        sub(encoding, "supports", element="accidental", type="yes")

        part_list = sub(root, "part-list")
        for index, track in enumerate(self.document.tracks, start=1):
            self._part_list_entry(part_list, track, f"P{index}")

        for index, track in enumerate(self.document.tracks, start=1):
            part = sub(root, "part", id=f"P{index}")
            self._part(part, track, f"P{index}", index == 1)

        tree = ET.ElementTree(root)
        ET.indent(tree, space="  ")
        return tree

    def _part_list_entry(self, part_list: ET.Element, track, pid: str) -> None:
        score_part = sub(part_list, "score-part", id=pid)
        sub(score_part, "part-name", track.name)

        if track.is_drum:
            for value in track.used_drum_notes():
                instrument_id = f"{pid}-I{value}"
                entry = sub(score_part, "score-instrument", id=instrument_id)
                label = next((e.name for e in track.kit.values()
                              if e.note == value), f"Percussion {value}")
                sub(entry, "instrument-name", label)
            for value in track.used_drum_notes():
                instrument_id = f"{pid}-I{value}"
                midi_instrument = sub(score_part, "midi-instrument",
                                      id=instrument_id)
                sub(midi_instrument, "midi-channel", 10)
                sub(midi_instrument, "midi-unpitched", value + 1)
            return

        instrument_id = f"{pid}-I1"
        entry = sub(score_part, "score-instrument", id=instrument_id)
        sub(entry, "instrument-name", track.name)
        midi_instrument = sub(score_part, "midi-instrument", id=instrument_id)
        sub(midi_instrument, "midi-channel", track.channel)
        sub(midi_instrument, "midi-program",
            int(track.spec.get("gm", track.preset.gm)))
        if "volume" in track.spec:
            sub(midi_instrument, "volume",
                round(track.spec["volume"] * 100 / 127, 2))
        if "pan" in track.spec:
            sub(midi_instrument, "pan",
                round(track.spec["pan"] * 90 / 64, 2))

    # ---------------------------------------------------------- part
    def _attributes(self, measure: ET.Element, track, bar, bar_index: int,
                    fifths: int, minor: int, state: Dict[str, Any]) -> None:
        staves = track.staves
        attributes = sub(measure, "attributes")
        if bar_index == 0:
            sub(attributes, "divisions", self.divisions)
        if bar_index == 0 or bar.key != state["key"]:
            key_element = sub(attributes, "key")
            sub(key_element, "fifths", fifths)
            sub(key_element, "mode", "minor" if minor else "major")
        if bar_index == 0 or bar.time != state["time"]:
            numerator, denominator = (int(x) for x in bar.time.split("/"))
            time_element = sub(attributes, "time")
            sub(time_element, "beats", numerator)
            sub(time_element, "beat-type", denominator)
        if bar_index == 0:
            if len(staves) > 1:
                sub(attributes, "staves", len(staves))
            for staff_index, staff in enumerate(staves, start=1):
                default = track.preset.clefs[
                    min(staff_index - 1, len(track.preset.clefs) - 1)]
                sign, line, octave_change = CLEFS[staff.get("clef", default)]
                attrs = {"number": staff_index} if len(staves) > 1 else {}
                clef = sub(attributes, "clef", **attrs)
                sub(clef, "sign", sign)
                sub(clef, "line", line)
                if octave_change:
                    sub(clef, "clef-octave-change", octave_change)
            if self.document.notation == "transposed" and not track.is_drum:
                diatonic, chromatic, octave_change = track.preset.transpose
                if (diatonic, chromatic, octave_change) != (0, 0, 0):
                    transpose = sub(attributes, "transpose")
                    if diatonic:
                        sub(transpose, "diatonic", diatonic)
                    sub(transpose, "chromatic", chromatic)
                    if octave_change:
                        sub(transpose, "octave-change", octave_change)

    def _part(self, part: ET.Element, track, pid: str, is_first: bool) -> None:
        staves = track.staves
        state: Dict[str, Any] = {"key": None, "time": None}
        dynamic_state: Optional[int] = None
        pedal_open = False
        pedal_stop_bar: Optional[int] = None
        bars = self.document.bars

        for bar_index, bar in enumerate(bars):
            measure = sub(part, "measure", number=bar.number)
            fifths, minor = key_signature(bar.key)
            if self.document.notation == "transposed" and not track.is_drum:
                fifths += track.preset.key_shift
            while fifths > 7:
                fifths -= 12
            while fifths < -7:
                fifths += 12
            accidentals = {"expected": key_alters(fifths), "seen": {}}

            if bar_index == 0 or bar.key != state["key"] \
                    or bar.time != state["time"]:
                self._attributes(measure, track, bar, bar_index, fifths,
                                 minor, state)
                state["key"], state["time"] = bar.key, bar.time

            if is_first and bar.section:
                direction = sub(measure, "direction", placement="above")
                sub(sub(direction, "direction-type"), "rehearsal", bar.section)
            if is_first and (bar_index == 0
                             or bar.tempo != bars[bar_index - 1].tempo):
                direction = sub(measure, "direction", placement="above")
                metronome = sub(sub(direction, "direction-type"), "metronome")
                sub(metronome, "beat-unit", "quarter")
                sub(metronome, "per-minute", bar.tempo)
                sub(direction, "sound", tempo=bar.tempo)

            bar_units = int(bar.length * self.divisions)

            for staff_index in range(1, len(staves) + 1):
                if staff_index > 1:
                    sub(sub(measure, "backup"), "duration", bar_units)
                voices: List[List[Event]] = []
                if bar_index < len(track.events) \
                        and staff_index - 1 < len(track.events[bar_index]):
                    voices = track.events[bar_index][staff_index - 1]
                multi_voice = len(voices) > 1

                for voice_index, events in enumerate(voices, start=1):
                    if voice_index > 1:
                        sub(sub(measure, "backup"), "duration", bar_units)
                    for event in events:
                        name = event.dynamic_name
                        if name is not None and dynamic_state != event.dyn:
                            dynamic_state = event.dyn
                            direction = sub(measure, "direction",
                                            placement="below")
                            dynamics = sub(sub(direction, "direction-type"),
                                           "dynamics")
                            sub(dynamics, name)
                            sub(direction, "sound", dynamics=event.dyn)

                        if "pizz" in event.mods or "arco" in event.mods:
                            is_pizz = "pizz" in event.mods
                            direction = sub(measure, "direction",
                                            placement="above")
                            sub(sub(direction, "direction-type"), "words",
                                "pizz." if is_pizz else "arco")
                            sound = sub(direction, "sound")
                            midi_element = sub(sound, "midi-instrument",
                                               id=f"{pid}-I1")
                            sub(midi_element, "midi-program",
                                46 if is_pizz else
                                int(track.spec.get("gm", track.preset.gm)))

                        if "ped" in event.mods and event.kind != "rest" \
                                and not pedal_open \
                                and not any(h.tie_in for h in event.heads):
                            direction = sub(measure, "direction",
                                            placement="below")
                            sub(sub(direction, "direction-type"), "pedal",
                                type="start", line="yes")
                            pedal_open = True
                            last, _head = chain_end(event, event.heads[0])
                            end_point = last.onset + last.length \
                                - Fraction(1, PPQ)
                            pedal_stop_bar = self.document.bar_at(
                                max(end_point, last.onset)).number

                        self._note(measure, event, track, staff_index,
                                   voice_index, multi_voice, pid,
                                   len(staves), accidentals)

            if pedal_open and pedal_stop_bar == bar.number:
                direction = sub(measure, "direction", placement="below")
                sub(sub(direction, "direction-type"), "pedal", type="stop")
                pedal_open = False
                pedal_stop_bar = None

    # ---------------------------------------------------------- one event
    def _note(self, measure: ET.Element, event: Event, track, staff: int,
              voice: int, multi_voice: bool, pid: str, staff_count: int,
              accidentals: dict) -> None:
        duration = int(event.length * self.divisions)

        if event.kind == "rest":
            element = sub(measure, "note")
            sub(element, "rest")
            sub(element, "duration", duration)
            if multi_voice:
                sub(element, "voice", voice)
            sub(element, "type", NOTE_TYPE[event.base])
            for _ in range(event.dots):
                sub(element, "dot")
            if event.tuplet:
                self._time_modification(element, event.tuplet)
            if staff_count > 1:
                sub(element, "staff", staff)
            return

        for position, head in enumerate(event.heads):
            element = sub(measure, "note")
            if position > 0:
                sub(element, "chord")

            if track.is_drum:
                display_step, display_octave, shape = \
                    track.drum_display(head.midi)
                unpitched = sub(element, "unpitched")
                sub(unpitched, "display-step", display_step)
                sub(unpitched, "display-octave", display_octave)
                sub(element, "duration", duration)
                self._ties(element, head)
                sub(element, "instrument", id=f"{pid}-I{head.midi}")
                if multi_voice:
                    sub(element, "voice", voice)
                sub(element, "type", NOTE_TYPE[event.base])
                for _ in range(event.dots):
                    sub(element, "dot")
                if event.tuplet:
                    self._time_modification(element, event.tuplet)
                if shape != "normal":
                    sub(element, "notehead", shape)
                if staff_count > 1:
                    sub(element, "staff", staff)
                self._notations(element, event, head, track)
                continue

            if self.document.notation == "transposed":
                step, alter, octave = written_pitch(
                    head, track.preset.transpose, "transposed")
                if abs(alter) > 2:
                    step, alter, octave = head.step, head.alter, head.octave
                    self.warnings.append(Diag(
                        "W-013",
                        f"bar {event.bar}: unrepresentable spelling for "
                        f"{track.instrument}", track.path, "warning"))
            else:
                step, alter, octave = head.step, head.alter, head.octave

            pitch_element = sub(element, "pitch")
            sub(pitch_element, "step", step)
            if alter:
                sub(pitch_element, "alter", alter)
            sub(pitch_element, "octave", octave)
            sub(element, "duration", duration)
            self._ties(element, head)

            if multi_voice:
                sub(element, "voice", voice)
            sub(element, "type", NOTE_TYPE[event.base])
            for _ in range(event.dots):
                sub(element, "dot")

            key = (staff, step, octave)
            current = accidentals["seen"].get(
                key, accidentals["expected"].get(step, 0))
            if alter != current:
                name = ACCIDENTAL_NAME.get(alter)
                if name:
                    sub(element, "accidental", name)
                accidentals["seen"][key] = alter

            if event.tuplet:
                self._time_modification(element, event.tuplet)
            if "ghost" in event.mods:
                shape_element = sub(element, "notehead", "normal")
                shape_element.set("parentheses", "yes")
            if staff_count > 1:
                sub(element, "staff", staff)
            self._notations(element, event, head, track)

    @staticmethod
    def _time_modification(element: ET.Element,
                           tuplet: Tuple[int, int]) -> None:
        actual, normal = tuplet
        modification = sub(element, "time-modification")
        sub(modification, "actual-notes", actual)
        sub(modification, "normal-notes", normal)

    @staticmethod
    def _ties(element: ET.Element, head: Head) -> None:
        if head.tie_in:
            sub(element, "tie", type="stop")
        if head.tie_out:
            sub(element, "tie", type="start")

    def _notations(self, element: ET.Element, event: Event, head: Head,
                   track) -> None:
        holder: Dict[str, Optional[ET.Element]] = {
            "root": None, "technical": None, "articulations": None}

        def root() -> ET.Element:
            if holder["root"] is None:
                holder["root"] = sub(element, "notations")
            return holder["root"]  # type: ignore[return-value]

        def technical() -> ET.Element:
            if holder["technical"] is None:
                holder["technical"] = sub(root(), "technical")
            return holder["technical"]  # type: ignore[return-value]

        def articulations() -> ET.Element:
            if holder["articulations"] is None:
                holder["articulations"] = sub(root(), "articulations")
            return holder["articulations"]  # type: ignore[return-value]

        if head.tie_in:
            sub(root(), "tied", type="stop")
        if head.tie_out:
            sub(root(), "tied", type="start")
        if "let" in event.mods and not head.tie_out:
            sub(root(), "tied", type="let-ring")

        if "sl" in event.mods:
            sub(root(), "slide", type="start", number="1")
        if head.legato_in == "sl":
            sub(root(), "slide", type="stop", number="1")

        if not track.is_drum and head.string_hint is not None:
            if track.family == "fretted":
                sub(technical(), "fret", head.fret_hint)
                sub(technical(), "string", head.string_hint)
            elif track.family == "bowed":
                sub(technical(), "string", head.string_hint)

        if "ho" in event.mods:
            sub(technical(), "hammer-on", "H", type="start", number="1")
        if head.legato_in == "ho":
            sub(technical(), "hammer-on", "H", type="stop", number="1")
        if "po" in event.mods:
            sub(technical(), "pull-off", "P", type="start", number="1")
        if head.legato_in == "po":
            sub(technical(), "pull-off", "P", type="stop", number="1")
        if "bend" in event.mods:
            bend = sub(technical(), "bend")
            sub(bend, "bend-alter", float(event.mods["bend"]))
        if "harm" in event.mods:
            sub(sub(technical(), "harmonic"), "natural")
        if "pm" in event.mods:
            sub(technical(), "other-technical", "P.M.")

        if "acc" in event.mods:
            sub(articulations(), "accent")
        if "marc" in event.mods:
            sub(articulations(), "strong-accent", type="up")
        if "st" in event.mods:
            sub(articulations(), "staccato")
        if "ten" in event.mods:
            sub(articulations(), "tenuto")
        if "breath" in event.mods:
            sub(articulations(), "breath-mark")

        if "trem" in event.mods:
            ornaments = sub(root(), "ornaments")
            sub(ornaments, "tremolo", 3, type="single")
        if "ferm" in event.mods:
            sub(root(), "fermata", type="upright")


def write_musicxml(document: Document, performance: Performance,
                   path: str) -> List[Diag]:
    writer = Writer(document, performance)
    writer.build().write(path, encoding="UTF-8", xml_declaration=True)
    return writer.warnings
