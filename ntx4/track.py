"""Per-track configuration: tuning, kit, range, staves.

Structural validation that needs the whole document (unique ids and
channels, track count) lives in `document.py`.
"""

from typing import Any, Dict, List, Optional, Tuple

from .errors import Reporter
from .parsing import Context
from .registry import KIT, NAMED_TUNINGS, PERCUSSION_BASE, PRESETS, KitEntry, Preset
from .theory import parse_pitch_name, pitch

CLEFS = {
    "treble": ("G", 2, None), "bass": ("F", 4, None),
    "alto": ("C", 3, None), "tenor": ("C", 4, None),
    "percussion": ("percussion", 2, None),
    "treble8": ("G", 2, -1), "bass8": ("F", 4, -1),
}


class Track:
    def __init__(self, spec: Dict[str, Any], index: int, reporter: Reporter):
        self.spec = spec
        self.index = index
        self.reporter = reporter
        self.id: str = str(spec.get("id", f"track{index}"))
        self.instrument: str = str(spec.get("instrument", ""))
        self.preset: Preset = PRESETS[self.instrument]
        self.family: str = self.preset.family
        self.is_drum: bool = self.family == "drums"
        self.name: str = str(spec.get("name") or self.preset.family.title())
        self.channel: int = 10 if self.is_drum else 1
        self.loop: bool = bool(spec.get("loop", False))
        self.capo: int = 0
        self.frets: int = self.preset.frets
        self.tuning: List[int] = []
        self.kit: Dict[str, KitEntry] = {}
        self.sound_range: Tuple[int, int] = (self.preset.lo, self.preset.hi)
        self.staves: List[Dict[str, Any]] = []
        self.events: List[Any] = []

    @property
    def path(self) -> str:
        return f"/tracks/{self.index}"

    def error(self, code: str, message: str, path: str = "") -> None:
        self.reporter.error(code, message, path or self.path)

    def configure(self) -> None:
        self._configure_tuning()
        self._configure_kit()
        self._configure_range()
        spec = self.spec
        if "staves" in spec:
            self.staves = list(spec["staves"])
        else:
            self.staves = [{"clef": spec.get("clef", self.preset.clefs[0]),
                            "measures": spec.get("measures", [])}]

    def _configure_tuning(self) -> None:
        spec = self.spec
        if self.is_drum:
            if "tuning" in spec:
                self.error("V-027", "drum tracks have no tuning")
            return
        if self.family not in ("fretted", "bowed"):
            if "tuning" in spec:
                self.error("V-027", f"'tuning' is not allowed on {self.family}")
            return

        raw = spec.get("tuning")
        if raw is None:
            self.tuning = [pitch(name) for name in self.preset.tuning]
        elif isinstance(raw, str):
            known = NAMED_TUNINGS.get((raw, self.preset.strings))
            if known is None:
                self.error("V-027", f"unknown tuning {raw!r} for "
                                    f"{self.preset.strings} strings")
                known = self.preset.tuning
            self.tuning = [pitch(name) for name in known]
        elif isinstance(raw, list):
            if len(raw) != self.preset.strings:
                self.error("V-027", f"tuning has {len(raw)} strings, "
                                    f"preset has {self.preset.strings}")
            try:
                self.tuning = [pitch(str(name)) for name in raw]
            except ValueError as exc:
                self.error("V-027", str(exc))
                self.tuning = [pitch(name) for name in self.preset.tuning]
        else:
            self.error("V-027", "tuning must be a string or an array")
            return

        self.capo = int(spec.get("capo", 0))
        if "capo" in spec and self.family != "fretted":
            self.error("V-028", "capo is only valid for fretted instruments")
        if not 0 <= self.capo <= 12:
            self.error("V-028", "capo must be 0..12")
        self.frets = int(spec.get("frets", self.preset.frets))
        if not 1 <= self.frets <= 36:
            self.error("V-029", "frets must be 1..36")
        elif self.frets - self.capo < 1:
            self.error("V-029", "the capo consumes every fret")
        if len(set(self.tuning)) != len(self.tuning):
            self.error("V-027", "open strings must be distinct")

    def _configure_kit(self) -> None:
        if not self.is_drum:
            if "kit" in self.spec:
                self.error("V-033", "'kit' is only valid on drum tracks")
            return
        base = (KIT if self.instrument == "drums"
                else {k: v for k, v in KIT.items() if k in PERCUSSION_BASE})
        self.kit = dict(base)
        custom = self.spec.get("kit") or {}
        if not isinstance(custom, dict):
            self.error("V-033", "kit must be an object")
            return
        seen = {(e.step, e.octave, e.head) for e in base.values()}
        for alias, entry in custom.items():
            if not isinstance(entry, dict) or "note" not in entry:
                self.error("V-033", f"bad kit entry {alias!r}")
                continue
            note = entry["note"]
            if not isinstance(note, int) or not 0 <= note <= 127:
                self.error("V-033", f"kit note out of range in {alias!r}")
                continue
            try:
                step, _alter, octave = parse_pitch_name(
                    str(entry.get("display", "C5")))
            except ValueError:
                self.error("V-033", f"bad display in {alias!r}")
                continue
            head = str(entry.get("head", "normal"))
            if (step, octave, head) in seen:
                self.error("V-033", f"display/head collision for {alias!r}")
            seen.add((step, octave, head))
            self.kit[alias] = KitEntry(note, step, octave, head,
                                       str(entry.get("name", alias)), "custom")

    def _configure_range(self) -> None:
        if self.is_drum:
            return
        raw = self.spec.get("range")
        if raw is None:
            if self.family == "fretted" and self.tuning:
                self.sound_range = (min(self.tuning) + self.capo,
                                    max(self.tuning) + self.frets)
            return
        if not isinstance(raw, list) or len(raw) != 2:
            self.error("V-031", "range must be [low, high]")
            return
        try:
            lo, hi = pitch(str(raw[0])), pitch(str(raw[1]))
        except ValueError as exc:
            self.error("V-031", str(exc))
            return
        if lo > hi:
            self.error("V-031", "range low exceeds high")
        self.sound_range = (lo, hi)

    def context(self, prefer_flats: bool) -> Context:
        return Context(self.family, self.is_drum, list(self.tuning),
                       self.capo, self.frets, self.kit, prefer_flats)

    def all_events(self):
        out = []
        for bar in self.events:
            for staff in bar:
                for voice in staff:
                    out.extend(voice)
        return out

    def drum_display(self, value: int) -> Tuple[str, int, str]:
        for entry in self.kit.values():
            if entry.note == value:
                return entry.step, entry.octave, entry.head
        from .theory import spell
        step, _alter, octave = spell(value, False)
        return step, octave, "normal"

    def used_drum_notes(self) -> List[int]:
        return sorted({head.midi for event in self.all_events()
                       for head in event.heads})
