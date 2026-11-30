"""Document validation, bar layout and track assembly."""

import itertools
import math
import re
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .errors import ParseError, Reporter
from .lexer import lex_measure
from .modifiers import DYNAMIC_VELOCITY, LEGATO, MOD_FAMILY
from .model import Bar, Event
from .parsing import parse_voice
from .registry import PRESETS
from .strings import assign_strings
from .theory import MAJOR_KEYS, MINOR_KEYS, key_signature
from .track import CLEFS, Track

TIME_SIGNATURE = re.compile(r"^([1-9]|[12][0-9]|3[0-2])/(2|4|8|16)$")
TRACK_ID = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")

TOP_MEMBERS = {"ntx", "title", "composer", "tempo", "time", "key", "length",
               "tracks", "notation", "changes"}
TRACK_MEMBERS = {"id", "instrument", "name", "gm", "channel", "volume", "pan",
                 "tuning", "capo", "frets", "range", "loop", "clef",
                 "measures", "staves", "kit"}
CHANGE_MEMBERS = {"bar", "section", "tempo", "time", "key"}


class Document:
    def __init__(self, raw: Dict[str, Any], strict: bool = False):
        self.raw = raw
        self.strict = strict
        self.reporter = Reporter()
        self.title = "Untitled"
        self.composer: Optional[str] = None
        self.tempo = 120
        self.time = "4/4"
        self.key = "C"
        self.length = 0
        self.notation = "transposed"
        self.changes: List[Dict[str, Any]] = []
        self.bars: List[Bar] = []
        self.tracks: List[Track] = []
        self._track_specs: List[Tuple[int, Dict[str, Any]]] = []
        self._scan()
        if not self.reporter:
            self._layout()
            self._build()

    # ---------------------------------------------------------- phase 1
    def _scan(self) -> None:
        doc = self.raw
        error = self.reporter.error
        if not isinstance(doc, dict):
            error("V-001", "document is not a JSON object")
            return
        for key in ("ntx", "title", "tempo", "time", "key", "length", "tracks"):
            if key not in doc:
                error("V-001", f"missing required member {key!r}", f"/{key}")
        if doc.get("ntx") != 4:
            error("V-002", f"ntx must be 4, got {doc.get('ntx')!r}", "/ntx")

        tempo = doc.get("tempo")
        if isinstance(tempo, int) and not isinstance(tempo, bool) \
                and 20 <= tempo <= 400:
            self.tempo = tempo
        else:
            error("V-003", "tempo must be an integer in 20..400", "/tempo")

        time = doc.get("time")
        if isinstance(time, str) and TIME_SIGNATURE.match(time):
            self.time = time
        else:
            error("V-004", f"bad time signature {time!r}", "/time")

        key = doc.get("key")
        if key in MAJOR_KEYS or key in MINOR_KEYS:
            self.key = key
        else:
            error("V-005", f"bad key {key!r}", "/key")

        length = doc.get("length")
        if isinstance(length, int) and not isinstance(length, bool) \
                and 1 <= length <= 1024:
            self.length = length
        else:
            error("V-006", "length must be an integer in 1..1024", "/length")

        if isinstance(doc.get("title"), str):
            self.title = doc["title"]
        if isinstance(doc.get("composer"), str):
            self.composer = doc["composer"]

        notation = doc.get("notation", "transposed")
        if notation in ("transposed", "concert"):
            self.notation = notation
        else:
            error("V-010", "notation must be 'transposed' or 'concert'",
                  "/notation")

        if self.strict:
            for key in doc:
                if key not in TOP_MEMBERS and not str(key).startswith("_"):
                    error("V-008", f"unknown member {key!r}", f"/{key}")

        self._scan_changes(doc.get("changes", []))
        self._scan_tracks(doc.get("tracks"))

    def _scan_changes(self, changes: Any) -> None:
        error = self.reporter.error
        if not isinstance(changes, list):
            error("V-012", "changes must be an array", "/changes")
            return
        previous = 0
        valid: List[Dict[str, Any]] = []
        for index, change in enumerate(changes):
            path = f"/changes/{index}"
            if not isinstance(change, dict):
                error("V-012", "change must be an object", path)
                continue
            bar = change.get("bar")
            if not isinstance(bar, int) or isinstance(bar, bool) \
                    or not 1 <= bar <= max(self.length, 1):
                error("V-012", f"bad bar {bar!r}", path)
                continue
            if bar <= previous:
                error("V-014", "changes must be strictly ascending", path)
                continue
            previous = bar
            extras = [k for k in change if k != "bar" and not str(k).startswith("_")]
            if not extras:
                error("V-013", "change has no parameters", path)
            if self.strict:
                for key in change:
                    if key not in CHANGE_MEMBERS and not str(key).startswith("_"):
                        error("V-008", f"unknown change member {key!r}", path)
            if "section" in change and (not isinstance(change["section"], str)
                                        or not change["section"]):
                error("V-015", "section must be a non-empty string", path)
            if "tempo" in change:
                value = change["tempo"]
                if not isinstance(value, int) or not 20 <= value <= 400:
                    error("V-003", "bad tempo in change", path)
            if "time" in change and not TIME_SIGNATURE.match(str(change["time"])):
                error("V-004", "bad time in change", path)
            if "key" in change and change["key"] not in MAJOR_KEYS \
                    and change["key"] not in MINOR_KEYS:
                error("V-005", "bad key in change", path)
            valid.append(change)
        self.changes = valid

    def _scan_tracks(self, tracks: Any) -> None:
        error = self.reporter.error
        if not isinstance(tracks, list) or not 1 <= len(tracks) <= 64:
            error("V-007", "tracks must be an array of 1..64 entries", "/tracks")
            return
        ids: set = set()
        channels: Dict[int, str] = {}
        melodic = 0
        for index, spec in enumerate(tracks):
            path = f"/tracks/{index}"
            if not isinstance(spec, dict):
                error("V-007", "track must be an object", path)
                continue
            track_id = spec.get("id")
            if not isinstance(track_id, str) or not TRACK_ID.match(track_id):
                error("V-020", f"bad track id {track_id!r}", path)
            elif track_id in ids:
                error("V-020", f"duplicate track id {track_id!r}", path)
            else:
                ids.add(track_id)
            instrument = spec.get("instrument")
            if instrument not in PRESETS:
                error("V-021", f"unknown instrument {instrument!r}", path)
                continue
            preset = PRESETS[instrument]
            if self.strict:
                for key in spec:
                    if key not in TRACK_MEMBERS and not str(key).startswith("_"):
                        error("V-008", f"unknown track member {key!r}", path)
            has_measures = "measures" in spec
            has_staves = "staves" in spec
            if has_measures == has_staves:
                error("V-022",
                      "exactly one of 'measures' or 'staves' is required", path)
            if has_measures and (not isinstance(spec["measures"], list)
                                 or not spec["measures"]):
                error("V-011", "measures must be a non-empty array", path)
            if has_staves:
                staves = spec["staves"]
                if not isinstance(staves, list) or not 1 <= len(staves) <= 4:
                    error("V-023", "staves must hold 1..4 entries", path)
                elif preset.family == "drums" and len(staves) != 1:
                    error("V-023", "drum tracks have a single staff", path)
            if preset.family == "drums":
                if "gm" in spec:
                    error("V-026", "'gm' is not allowed on drum tracks", path)
            else:
                melodic += 1
                gm = spec.get("gm", preset.gm)
                if not isinstance(gm, int) or not 1 <= gm <= 128:
                    error("V-026", f"gm must be 1..128, got {gm!r}", path)
            if "volume" in spec and (not isinstance(spec["volume"], int)
                                     or not 0 <= spec["volume"] <= 127):
                error("V-034", "volume must be 0..127", path)
            if "pan" in spec and (not isinstance(spec["pan"], int)
                                  or not -64 <= spec["pan"] <= 63):
                error("V-034", "pan must be -64..63", path)
            channel = spec.get("channel")
            if channel is not None:
                if not isinstance(channel, int) or not 1 <= channel <= 16:
                    error("V-025", f"bad channel {channel!r}", path)
                elif preset.family == "drums" and channel != 10:
                    error("V-025", "drum tracks must use channel 10", path)
                elif preset.family != "drums" and channel == 10:
                    error("V-025", "melodic tracks cannot use channel 10", path)
                else:
                    if channel in channels:
                        error("V-025", f"channel {channel} already used by "
                                       f"{channels[channel]!r}", path)
                    channels[channel] = str(track_id)
            clefs = preset.clefs
            if has_measures:
                clef = spec.get("clef", clefs[0])
                if clef not in CLEFS:
                    error("V-032", f"bad clef {clef!r}", path)
                elif preset.family == "drums" and clef != "percussion":
                    error("V-032", "drum tracks must use the percussion clef",
                          path)
            if has_staves and isinstance(spec["staves"], list):
                for staff_index, staff in enumerate(spec["staves"]):
                    if not isinstance(staff, dict) or "measures" not in staff:
                        error("V-023", f"bad staff {staff_index}", path)
                        continue
                    clef = staff.get("clef",
                                     clefs[min(staff_index, len(clefs) - 1)])
                    if clef not in CLEFS:
                        error("V-032", f"bad clef {clef!r}", path)
            self._track_specs.append((index, spec))
        if melodic > 15:
            error("V-025", "more than 15 melodic tracks", "/tracks")

    # ---------------------------------------------------------- phase 2
    def _layout(self) -> None:
        time_at = [(1, self.time)]
        key_at = [(1, self.key)]
        tempo_at = [(1, self.tempo)]
        sections: Dict[int, str] = {}
        for change in self.changes:
            bar = change["bar"]
            if "time" in change:
                time_at.append((bar, change["time"]))
            if "key" in change:
                key_at.append((bar, change["key"]))
            if "tempo" in change:
                tempo_at.append((bar, change["tempo"]))
            if "section" in change:
                sections[bar] = change["section"]

        def pick(values: Sequence[Tuple[int, Any]], bar: int) -> Any:
            result = values[0][1]
            for at, value in values:
                if at <= bar:
                    result = value
            return result

        start = Fraction(0)
        for number in range(1, self.length + 1):
            signature = pick(time_at, number)
            numerator, denominator = (int(x) for x in signature.split("/"))
            length = Fraction(4 * numerator, denominator)
            self.bars.append(Bar(number, start, length, signature,
                                 pick(key_at, number), pick(tempo_at, number),
                                 sections.get(number)))
            start += length

    # ---------------------------------------------------------- phase 3
    def _build(self) -> None:
        used_channels: set = set()
        for index, spec in self._track_specs:
            track = Track(spec, index, self.reporter)
            track.configure()
            self._assign_channel(track, used_channels)
            self.tracks.append(track)
        if self.reporter:
            return
        for track in self.tracks:
            self._parse_track(track)
        if self.reporter:
            return
        self._link_sequences()
        for track in self.tracks:
            self._resolve_ties(track)
            self._resolve_legato(track)
        if self.reporter:
            return
        for track in self.tracks:
            self._assign_dynamics(track)

    def _assign_channel(self, track: Track, used: set) -> None:
        if track.is_drum:
            track.channel = 10
            return
        explicit = track.spec.get("channel")
        if explicit is not None:
            track.channel = int(explicit)
            used.add(track.channel)
            return
        for candidate in list(range(1, 10)) + list(range(11, 17)):
            if candidate not in used:
                track.channel = candidate
                used.add(candidate)
                return
        track.error("V-025", "no free MIDI channel")

    # ---------------------------------------------------------- measures
    def _parse_track(self, track: Track) -> None:
        staves = track.staves
        counts = {len(staff.get("measures", [])) for staff in staves}
        if len(counts) > 1:
            track.error("V-024", "staves have different measure counts")
        source = len(staves[0].get("measures", [])) if staves else 0
        if track.loop:
            if source == 0 or self.length % source:
                track.error("V-030", f"length {self.length} is not a multiple "
                                     f"of {source} loop measures")
        elif source != self.length:
            track.error("V-030", f"expected {self.length} measures, got {source}")
        track.events = [[[] for _ in staves] for _ in range(self.length)]
        for staff_index, staff in enumerate(staves):
            measures = staff.get("measures", [])
            if not isinstance(measures, list):
                track.error("V-011", "measures must be an array")
                continue
            for bar_index in range(self.length):
                index = bar_index % source if (track.loop and source) else bar_index
                if index >= len(measures):
                    continue
                self._parse_bar(track, measures[index], bar_index, staff_index)

    def _parse_bar(self, track: Track, text: Any, bar_index: int,
                   staff_index: int) -> None:
        bar = self.bars[bar_index]
        where = f"bar {bar.number}, staff {staff_index + 1}"
        try:
            if not isinstance(text, str):
                raise ParseError("V-040", "measure is not a string")
            if not text or text != text.strip() or "  " in text:
                raise ParseError("V-040", "whitespace violation")
            if any(char in text for char in "\t\r\n|"):
                raise ParseError("V-040", "illegal character")
            tokens = lex_measure(text)
            voices: List[List[str]] = [[]]
            for token in tokens:
                if token == "&":
                    voices.append([])
                else:
                    voices[-1].append(token)
            if any(not voice for voice in voices):
                raise ParseError("V-042", "empty voice")
            if len(voices) > 4:
                raise ParseError("V-042", "more than 4 voices")

            fifths, _minor = key_signature(bar.key)
            context = track.context(prefer_flats=fifths < 0)

            parsed: List[List[Event]] = []
            for voice_index, voice_tokens in enumerate(voices):
                events = parse_voice(voice_tokens, context)
                offset = Fraction(0)
                for event in events:
                    event.bar = bar.number
                    event.bar_start = bar.start
                    event.bar_len = bar.length
                    event.onset = bar.start + offset
                    event.staff = staff_index + 1
                    event.voice = voice_index + 1
                    offset += event.length
                    self._check_event(track, event, f"{where}, voice "
                                                    f"{voice_index + 1}")
                if offset != bar.length:
                    raise ParseError(
                        "V-060", f"voice {voice_index + 1} sums to {offset}, "
                                 f"bar is {bar.length}")
                parsed.append(events)
            track.events[bar_index][staff_index] = parsed
        except ParseError as exc:
            self.reporter.error(exc.code, f"{where}: {exc.message}", track.path)

    def _check_event(self, track: Track, event: Event, where: str) -> None:
        if event.kind == "rest":
            return
        if track.is_drum and any(head.tie_out for head in event.heads):
            raise ParseError("V-066", "drums cannot be tied")
        for name in event.mods:
            allowed = MOD_FAMILY.get(name)
            if allowed is None:
                raise ParseError("V-070", f"unknown modifier {name!r}")
            if track.family not in allowed:
                raise ParseError("V-071",
                                 f"modifier {name!r} is not allowed on "
                                 f"{track.family}")
        if (set(event.mods) & set(LEGATO) or "bend" in event.mods) \
                and event.kind != "note":
            raise ParseError("V-072", "legato and bend need a single note")
        if event.kind == "chord":
            values = [head.midi for head in event.heads]
            if len(set(values)) != len(values):
                raise ParseError("V-046", "duplicate pitch in chord")
            forced = [h.forced_string for h in event.heads if h.forced_string]
            if len(set(forced)) != len(forced):
                raise ParseError("V-046", "duplicate string in chord")
            if track.family in ("wind", "voice"):
                raise ParseError("V-047",
                                 f"chords are not allowed on {track.family}")
        if not track.is_drum:
            lo, hi = track.sound_range
            for head in event.heads:
                if not lo <= head.midi <= hi:
                    raise ParseError(
                        "V-049", f"pitch {head.midi} outside {lo}..{hi}")
        if not track.is_drum and track.family in ("fretted", "bowed") \
                and track.tuning:
            assignment = assign_strings(event.heads, track.tuning, track.capo,
                                        track.frets, track.family)
            if assignment is None:
                raise ParseError("V-048",
                                 "chord is not playable on this tuning")
            for head, (string, fret) in zip(event.heads, assignment):
                head.string_hint = string
                head.fret_hint = fret

    # ---------------------------------------------------------- resolve
    def _link_sequences(self) -> None:
        for track in self.tracks:
            for staff_index in range(len(track.staves)):
                for voice_index in range(4):
                    sequence: List[Event] = []
                    for bar in track.events:
                        staff = bar[staff_index]
                        if voice_index < len(staff):
                            sequence.extend(staff[voice_index])
                    for position, event in enumerate(sequence):
                        event.next_ev = (sequence[position + 1]
                                         if position + 1 < len(sequence) else None)

    def _loop_boundary(self, track: Track, event: Event) -> bool:
        if not track.loop or not track.staves:
            return False
        count = len(track.staves[0].get("measures", []))
        return count > 0 and (event.bar - 1) % count == count - 1

    def _resolve_ties(self, track: Track) -> None:
        for event in track.all_events():
            for head in event.heads:
                if not head.tie_out:
                    continue
                target = event.next_ev
                if target is None:
                    track.error("V-064", f"tie at bar {event.bar} has no target")
                    continue
                if self._loop_boundary(track, event):
                    track.error("V-064",
                                f"tie at bar {event.bar} crosses the loop point")
                    continue
                match = next((h for h in target.heads if h.midi == head.midi), None)
                if match is None:
                    track.error("V-064",
                                f"tie at bar {event.bar}: the next event has "
                                f"no head with MIDI {head.midi}")
                    continue
                if head.kind == "pitch" and (head.step, head.alter, head.octave) \
                        != (match.step, match.alter, match.octave):
                    track.error("V-065",
                                f"tie spelling mismatch at bar {event.bar}")
                if head.forced_string and match.forced_string \
                        and head.forced_string != match.forced_string:
                    track.error("V-065",
                                f"tie string mismatch at bar {event.bar}")
                match.tie_in = True

    def _resolve_legato(self, track: Track) -> None:
        for event in track.all_events():
            for name, sign in (("ho", 1), ("po", -1), ("sl", 0)):
                if name not in event.mods:
                    continue
                target = event.next_ev
                if target is None or target.kind == "rest":
                    track.error("V-075", f"{name} at bar {event.bar} has no target")
                    continue
                if target.kind != "note" or len(target.heads) != 1:
                    track.error("V-075", f"{name} target must be a single note")
                    continue
                if event.kind != "note":
                    track.error("V-072", f"{name} source must be a single note")
                    continue
                first, second = event.heads[0].midi, target.heads[0].midi
                if sign > 0 and second <= first:
                    track.error("V-075", f"{name} must ascend")
                elif sign < 0 and second >= first:
                    track.error("V-075", f"{name} must descend")
                elif sign == 0 and first == second:
                    track.error("V-075", f"{name} needs two different pitches")
                from .strings import shared_string
                if track.family == "fretted" and track.tuning \
                        and not shared_string(first, second, track.tuning,
                                              track.capo, track.frets):
                    track.error("V-076", f"{name} pair shares no string")
                target.heads[0].legato_in = name

    def _assign_dynamics(self, track: Track) -> None:
        events = sorted(track.all_events(),
                        key=lambda e: (e.onset, e.staff, e.voice))
        current = 80
        seen: Dict[Fraction, int] = {}
        for event in events:
            name = event.dynamic_name
            if name is not None:
                value = DYNAMIC_VELOCITY[name]
                previous = seen.get(event.onset)
                if previous is not None and previous != value:
                    track.error("V-070", f"conflicting dynamics at {event.onset}")
                seen[event.onset] = value
                current = value
            event.dyn = current

    # ---------------------------------------------------------- helpers
    @property
    def end(self) -> Fraction:
        last = self.bars[-1]
        return last.start + last.length

    def bar_at(self, position: Fraction) -> Bar:
        for bar in self.bars:
            if bar.start <= position < bar.start + bar.length:
                return bar
        return self.bars[-1]
