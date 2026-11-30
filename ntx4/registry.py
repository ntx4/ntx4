"""Instrument presets, named tunings and drum kits."""

from dataclasses import dataclass
from typing import Dict, Sequence, Tuple

from .theory import parse_pitch_name, pitch


@dataclass(frozen=True)
class Preset:
    family: str
    gm: int
    clefs: Tuple[str, ...]
    lo: int
    hi: int
    transpose: Tuple[int, int, int] = (0, 0, 0)
    key_shift: int = 0
    tuning: Tuple[str, ...] = ()
    frets: int = 24

    @property
    def strings(self) -> int:
        return len(self.tuning)


@dataclass(frozen=True)
class KitEntry:
    note: int
    step: str
    octave: int
    head: str
    name: str
    group: str = "kit"


PRESETS: Dict[str, Preset] = {}
TREBLE = ("treble",)
BASS = ("bass",)
GRAND = ("treble", "bass")
_TREBLE8 = ("treble8",)
_BASS8 = ("bass8",)
_OCT = (0, 0, -1)
_G6 = ("E4", "B3", "G3", "D3", "A2", "E2")
_B4 = ("G2", "D2", "A1", "E1")


def _reg(name, family, gm, clefs, lo, hi, transpose=(0, 0, 0), key_shift=0,
         tuning=(), frets=24):
    PRESETS[name] = Preset(family, gm, tuple(clefs), pitch(lo), pitch(hi),
                           tuple(transpose), key_shift, tuple(tuning), frets)


for _name, _gm in (("guitar", 30), ("guitar-nylon", 25),
                   ("guitar-acoustic", 26), ("guitar-jazz", 27),
                   ("guitar-muted", 29), ("guitar-harmonics", 32),
                   ("guitar-12", 26)):
    _reg(_name, "fretted", _gm, _TREBLE8, "E2", "E6", _OCT, 0, _G6)
_reg("guitar-7", "fretted", 30, _TREBLE8, "B1", "E6", _OCT, 0, _G6 + ("B1",))
_reg("guitar-baritone", "fretted", 30, _TREBLE8, "B1", "E5", _OCT, 0,
     ("B3", "F#3", "D3", "A2", "E2", "B1"), 22)
for _name, _gm in (("bass", 34), ("bass-pick", 35),
                   ("bass-fretless", 36), ("bass-acoustic", 33)):
    _reg(_name, "fretted", _gm, _BASS8, "E1", "G4", _OCT, 0, _B4)
_reg("bass-5", "fretted", 34, _BASS8, "B0", "G4", _OCT, 0, _B4 + ("B0",))
_reg("bass-6", "fretted", 34, _BASS8, "B0", "C5", _OCT, 0,
     ("C3", "G2", "D2", "A1", "E1", "B0"))
_reg("ukulele", "fretted", 25, _TREBLE8, "C4", "A5", _OCT, 0,
     ("A4", "E4", "C4", "G4"), 15)
_reg("ukulele-low-g", "fretted", 25, _TREBLE8, "G3", "A5", _OCT, 0,
     ("A4", "E4", "C4", "G3"), 15)
_reg("banjo", "fretted", 106, _TREBLE8, "D3", "A5", _OCT, 0,
     ("D4", "B3", "G3", "D3", "G4"), 22)
_reg("mandolin", "fretted", 25, _TREBLE8, "G3", "E6", _OCT, 0,
     ("E5", "A4", "D4", "G3"))

_reg("violin", "bowed", 41, TREBLE, "G3", "A7", tuning=("E5", "A4", "D4", "G3"))
_reg("viola", "bowed", 42, ("alto",), "C3", "E6", tuning=("A4", "D4", "G3", "C3"))
_reg("cello", "bowed", 43, BASS, "C2", "A5", tuning=("A3", "D3", "G2", "C2"))
_reg("contrabass", "bowed", 44, _BASS8, "E1", "G4", _OCT, 0, _B4)
_reg("fiddle", "bowed", 111, TREBLE, "G3", "A7", tuning=("E5", "A4", "D4", "G3"))
_reg("strings", "bowed", 49, GRAND, "C2", "C7")
_reg("strings-solo", "bowed", 44, GRAND, "C2", "C7")

for _name, _gm, _clefs, _lo, _hi in (
    ("piano", 1, GRAND, "A0", "C8"), ("piano-bright", 2, GRAND, "A0", "C8"),
    ("epiano", 5, GRAND, "E1", "G7"), ("harpsichord", 7, GRAND, "C2", "C7"),
    ("clavinet", 8, GRAND, "C2", "C7"), ("celesta", 9, TREBLE, "C3", "C7"),
    ("organ", 17, GRAND, "C2", "C7"), ("organ-church", 20, GRAND, "C2", "C7"),
    ("accordion", 22, TREBLE, "C3", "C7"), ("harmonica", 23, TREBLE, "C4", "C7"),
    ("harp", 47, GRAND, "C1", "G7"), ("synth-lead", 81, TREBLE, "C2", "C6"),
    ("synth-pad", 90, GRAND, "C1", "C7"), ("synth-bass", 39, BASS, "E1", "E4"),
):
    _reg(_name, "keyboard", _gm, _clefs, _lo, _hi)

for _name, _gm, _clefs, _lo, _hi in (
    ("vibraphone", 12, TREBLE, "F3", "F6"), ("marimba", 13, GRAND, "C2", "C7"),
    ("xylophone", 14, TREBLE, "F4", "C8"),
    ("glockenspiel", 10, TREBLE, "G5", "C8"),
    ("tubular-bells", 15, TREBLE, "C4", "F6"),
    ("timpani", 48, BASS, "D2", "A3"),
    ("steel-drums", 115, TREBLE, "D3", "F5"),
):
    _reg(_name, "mallets", _gm, _clefs, _lo, _hi)

for _name, _gm, _clefs, _lo, _hi, _tp, _ks in (
    ("flute", 74, TREBLE, "C4", "D7", (0, 0, 0), 0),
    ("flute-alto", 74, TREBLE, "G3", "G6", (0, 0, 0), 0),
    ("piccolo", 73, TREBLE, "C5", "C8", (0, 0, 1), 0),
    ("recorder", 75, TREBLE, "C5", "D7", (0, 0, 0), 0),
    ("pan-flute", 76, TREBLE, "C4", "C7", (0, 0, 0), 0),
    ("shakuhachi", 78, TREBLE, "C4", "C7", (0, 0, 0), 0),
    ("ocarina", 79, TREBLE, "C5", "F6", (0, 0, 0), 0),
    ("oboe", 69, TREBLE, "Bb3", "A6", (0, 0, 0), 0),
    ("english-horn", 70, TREBLE, "E3", "B5", (-4, -7, 0), 1),
    ("bassoon", 71, BASS, "Bb1", "E5", (0, 0, 0), 0),
    ("contrabassoon", 71, _BASS8, "Bb0", "E4", _OCT, 0),
    ("clarinet", 72, TREBLE, "D3", "Bb6", (-1, -2, 0), 2),
    ("clarinet-bass", 72, BASS, "D2", "Bb4", (-1, -2, -1), 2),
    ("sax-soprano", 65, TREBLE, "Ab3", "E6", (-1, -2, 0), 2),
    ("sax-alto", 66, TREBLE, "Db3", "Ab5", (-5, -9, 0), 3),
    ("sax-tenor", 67, TREBLE, "Ab2", "E5", (-1, -2, -1), 2),
    ("sax-baritone", 68, TREBLE, "Db2", "Ab4", (-5, -9, -1), 3),
    ("trumpet", 57, TREBLE, "E3", "C6", (-1, -2, 0), 2),
    ("trumpet-c", 57, TREBLE, "E3", "C6", (0, 0, 0), 0),
    ("flugelhorn", 57, TREBLE, "E3", "Bb5", (-1, -2, 0), 2),
    ("muted-trumpet", 60, TREBLE, "E3", "C6", (-1, -2, 0), 2),
    ("trombone", 58, BASS, "E2", "Bb4", (0, 0, 0), 0),
    ("trombone-bass", 58, BASS, "Bb1", "Bb4", (0, 0, 0), 0),
    ("tuba", 59, BASS, "D1", "F4", (0, 0, 0), 0),
    ("horn", 61, TREBLE, "B1", "F5", (-4, -7, 0), 1),
    ("brass-section", 62, GRAND, "E2", "Bb5", (0, 0, 0), 0),
):
    _reg(_name, "wind", _gm, _clefs, _lo, _hi, _tp, _ks)

for _name, _gm, _clefs, _lo, _hi in (
    ("voice-soprano", 53, TREBLE, "C4", "C6"),
    ("voice-alto", 53, TREBLE, "G3", "G5"),
    ("voice-tenor", 53, _TREBLE8, "C3", "C5"),
    ("voice-bass", 53, BASS, "E2", "E4"),
    ("voice-choir", 53, GRAND, "G2", "A5"),
    ("voice-oohs", 54, TREBLE, "G3", "A5"),
    ("voice-synth", 55, TREBLE, "C3", "C6"),
):
    _reg(_name, "voice", _gm, _clefs, _lo, _hi)

_reg("drums", "drums", 0, ("percussion",), "C1", "C8")
_reg("percussion", "drums", 0, ("percussion",), "C1", "C8")

NAMED_TUNINGS: Dict[Tuple[str, int], Tuple[str, ...]] = {
    ("standard", 4): _B4, ("standard", 5): _B4 + ("B0",),
    ("standard", 6): _G6,
    ("dropD", 4): ("G2", "D2", "A1", "D1"),
    ("dropD", 6): ("E4", "B3", "G3", "D3", "A2", "D2"),
    ("dropC", 6): ("D4", "A3", "F3", "C3", "G2", "C2"),
    ("halfStepDown", 6): ("D#4", "A#3", "F#3", "C#3", "G#2", "D#2"),
    ("openG", 6): ("D4", "B3", "G3", "D3", "G2", "D2"),
    ("openD", 6): ("D4", "A3", "F#3", "D3", "A2", "D2"),
    ("DADGAD", 6): ("D4", "A3", "G3", "D3", "A2", "D2"),
    ("mandolin", 4): ("E5", "A4", "D4", "G3"),
    ("violin", 4): ("E5", "A4", "D4", "G3"),
    ("viola", 4): ("A4", "D4", "G3", "C3"),
    ("cello", 4): ("A3", "D3", "G2", "C2"),
}


def _entry(alias, note, display, head, name, group="kit"):
    step, _alter, octave = parse_pitch_name(display)
    return alias, KitEntry(note, step, octave, head, name, group)


KIT: Dict[str, KitEntry] = dict([
    _entry("K", 36, "F4", "normal", "Bass Drum 1"),
    _entry("K2", 35, "F4", "diamond", "Acoustic Bass Drum"),
    _entry("S", 38, "C5", "normal", "Acoustic Snare"),
    _entry("Sx", 37, "C5", "cross", "Side Stick"),
    _entry("Cl", 39, "C5", "x", "Hand Clap"),
    _entry("HH", 42, "G5", "x", "Closed Hi-Hat"),
    _entry("HHo", 46, "G5", "circle-x", "Open Hi-Hat"),
    _entry("HHp", 44, "D5", "x", "Pedal Hi-Hat"),
    _entry("Rd", 51, "F5", "x", "Ride Cymbal 1"),
    _entry("Rd2", 59, "F5", "circle-x", "Ride Cymbal 2"),
    _entry("Rb", 53, "F5", "diamond", "Ride Bell"),
    _entry("Cr", 49, "A5", "x", "Crash Cymbal 1"),
    _entry("Cr2", 57, "B5", "x", "Crash Cymbal 2"),
    _entry("Spl", 55, "A5", "circle-x", "Splash Cymbal"),
    _entry("Ch", 52, "A5", "x", "Chinese Cymbal"),
    _entry("T1", 50, "E5", "normal", "High Tom"),
    _entry("T2", 48, "D5", "normal", "Hi-Mid Tom"),
    _entry("T3", 45, "B4", "normal", "Low Tom"),
    _entry("T4", 47, "A4", "normal", "Low-Mid Tom"),
    _entry("FT", 43, "G4", "normal", "High Floor Tom"),
    _entry("FT2", 41, "E4", "normal", "Low Floor Tom"),
    _entry("Tamb", 54, "F5", "triangle", "Tambourine", "perc"),
    _entry("Cow", 56, "E5", "triangle", "Cowbell", "perc"),
    _entry("Cb", 69, "E5", "cross", "Cabasa", "perc"),
    _entry("Shk", 70, "G5", "diamond", "Maracas", "perc"),
    _entry("Tri", 81, "B4", "triangle", "Open Triangle", "perc"),
    _entry("Sticks", 31, "D5", "cross", "Sticks", "perc"),
    _entry("Bng", 60, "A5", "normal", "Hi Bongo", "perc"),
    _entry("BngL", 61, "G5", "normal", "Low Bongo", "perc"),
    _entry("Cng", 63, "C5", "diamond", "Open Hi Conga", "perc"),
    _entry("CngL", 64, "A4", "diamond", "Low Conga", "perc"),
])

PERCUSSION_BASE = frozenset({"Tamb", "Cow", "Cb", "Shk", "Tri", "Sticks",
                             "Bng", "BngL", "Cng", "CngL", "K", "S", "HH"})
