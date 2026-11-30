# NTX 4.0: Format Specification

Document version: 4.0.0
Reference implementation: `ntx4/` (Python 3.9+), 91 tests
Status: the implementation is normative. If this text and the implementation
disagree, the implementation is correct and the disagreement is a defect in
this document.

---

## Overview

NTX is a plain-text, JSON-based score format designed to be easy for both
humans and language models to write. A score is one JSON document. Each bar is
a compact string such as `[E2,B2]:e(pm) E3:q`. From one `.ntx` file a
converter produces a Standard MIDI File and MusicXML 4.0, and can validate and
cross-check both.

A minimal example (illustrative):

```json
{
  "ntx": 4, "title": "Tiny", "tempo": 120, "time": "4/4", "key": "C",
  "length": 1,
  "tracks": [
    {"id": "gtr", "instrument": "guitar", "measures": ["E3:q G3:q B3:h"]},
    {"id": "drums", "instrument": "drums",
     "measures": ["[K,HH]:q HH:q [S,HH]:q HH:q"]}
  ]
}
```

---

## 1. Scope

One score is one JSON document. The format describes performance information:
what sounds, when, and how. Notation details (transposing instruments, clefs)
are reconstructed from this data.

File encoding: UTF-8. A BOM is allowed and is discarded. JSON member names
must be unique; a repeated name is a load error `E-000`.

Pitches are everywhere **sounding** pitches (MIDI numbers) unless stated
otherwise.

---

## 2. Document Shape

### 2.1 Required members

| Member | Type | Constraint | Code |
|---|---|---|---|
| `ntx` | integer | exactly `4` | `V-001`, `V-002` |
| `title` | string | none | `V-001` |
| `tempo` | integer | 20 … 400 | `V-003` |
| `time` | string | `N/D` | `V-004` |
| `key` | string | see section 3 | `V-005` |
| `length` | integer | 1 … 1024 | `V-006` |
| `tracks` | array | 1 … 64 elements | `V-007` |

A missing required member gives `V-001`. A `bool` is not an integer.

### 2.2 Optional members

| Member | Type | Default | Code |
|---|---|---|---|
| `composer` | string | absent | none |
| `notation` | `"transposed"` \| `"concert"` | `"transposed"` | `V-010` |
| `changes` | array | `[]` | `V-012` |

Members starting with `_` are always allowed and ignored (comments). In
`--strict` mode any other unknown member gives `V-008`.

The type of `title` is not checked: a non-string is silently replaced by
`"Untitled"`.

### 2.3 Time signature

Regular expression: `^([1-9]|[12][0-9]|3[0-2])/(2|4|8|16)$`.

Bar length in quarter notes: `4 * numerator / denominator`.

---

## 3. Keys

`key` is a case-sensitive key name.

Major keys, by number of sharps (`fifths`):

| `fifths` | −7 | −6 | −5 | −4 | −3 | −2 | −1 | 0 | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `key` | `Cb` | `Gb` | `Db` | `Ab` | `Eb` | `Bb` | `F` | `C` | `G` | `D` | `A` | `E` | `B` | `F#` | `C#` |

Minor keys:

| `fifths` | −7 | −6 | −5 | −4 | −3 | −2 | −1 | 0 | +1 | +2 | +3 | +4 | +5 | +6 | +7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `key` | `Abm` | `Ebm` | `Bbm` | `Fm` | `Cm` | `Gm` | `Dm` | `Am` | `Em` | `Bm` | `F#m` | `C#m` | `G#m` | `D#m` | `A#m` |

Order of accidentals: sharps `F C G D A E B`, flats `B E A D G C F`.

---

## 4. Changes (`changes`)

`changes` is an array of objects with strictly increasing `bar`.

| Member | Type | Constraint | Code |
|---|---|---|---|
| `bar` | integer | 1 … `length` | `V-012` |
| `section` | string | non-empty | `V-015` |
| `tempo` | integer | 20 … 400 | `V-003` |
| `time` | string | as in 2.3 | `V-004` |
| `key` | string | as in section 3 | `V-005` |

Rules:

- `bar` must be strictly increasing; a repeat or a decrease is `V-014`.
- Besides `bar`, at least one other member is required: `V-013`.
- `tempo`, `time` and `key` apply from the given bar until the next change or
  the end of the score.
- `section` is only a label (rehearsal mark) at that bar; it does not change
  any state.
- An entry with an invalid `bar` is discarded and takes no further part.

---

## 5. Tracks

### 5.1 Members

| Member | Type | Constraint | Code |
|---|---|---|---|
| `id` | string | `^[a-z][a-z0-9_-]{0,31}$`, unique | `V-020` |
| `instrument` | string | from the registry (section 6) | `V-021` |
| `name` | string | none | none |
| `gm` | integer | 1 … 128, melodic tracks only | `V-026` |
| `channel` | integer | 1 … 16, unique, not 10 for melodic tracks | `V-025` |
| `volume` | integer | 0 … 127 | `V-034` |
| `pan` | integer | −64 … 63 | `V-034` |
| `tuning` | string \| array | see section 7 | `V-027` |
| `capo` | integer | 0 … 12, fretted only | `V-028` |
| `frets` | integer | 1 … 36 | `V-029` |
| `range` | `[string, string]` | see section 7 | `V-031` |
| `loop` | boolean | see 5.4 | `V-030` |
| `clef` | string | from the table in 5.2 | `V-032` |
| `measures` | array of string | non-empty | `V-011` |
| `staves` | array of object | 1 … 4 elements | `V-023` |
| `kit` | object | drums only | `V-033` |

Exactly one of `measures` / `staves` is required: `V-022`. In `--strict` mode
an unknown member is `V-008`.

`name` defaults to the capitalised family name (`Fretted`, `Wind`, …).

### 5.2 Clefs

| `clef` | sign | line | octave shift |
|---|---|---|---|
| `treble` | G | 2 | none |
| `bass` | F | 4 | none |
| `alto` | C | 3 | none |
| `tenor` | C | 4 | none |
| `percussion` | percussion | 2 | none |
| `treble8` | G | 2 | −1 |
| `bass8` | F | 4 | −1 |

A `clef` outside the table is `V-032`. Drum tracks must use `percussion`. The
default clef comes from the registry.

### 5.3 Staves (`staves`)

Each element is an object with a required `measures` and an optional `clef`.
All staves of one track must have the same number of bars: `V-024`. The
default clef of a staff is `preset.clefs[min(i, len-1)]`.

### 5.4 `loop`

`length` must be a multiple of the number of source bars, otherwise `V-030`.
Without `loop`, the number of bars must equal `length`: `V-030`. With `loop`,
the source bars repeat until `length` is filled.

A tie crossing the loop point is forbidden: `V-064`.

### 5.5 Channels

- Drums: always 10, regardless of `channel`; an explicit `channel ≠ 10` is
  `V-025`.
- Melodic tracks: the explicit channel, otherwise the first free one from
  `1…9, 11…16`.
- More than 15 melodic tracks: `V-025`.

---

## 6. Instrument Registry

Families: `fretted`, `bowed`, `keyboard`, `mallets`, `wind`, `voice`, `drums`.
Ranges in the registry are sounding ranges.

### 6.1 Fretted

| `instrument` | GM | clef | range | tuning (string 1→n) | frets |
|---|---|---|---|---|---|
| `guitar` | 30 | treble8 | E2–E6 | E4 B3 G3 D3 A2 E2 | 24 |
| `guitar-nylon` | 25 | treble8 | E2–E6 | standard 6 | 24 |
| `guitar-acoustic` | 26 | treble8 | E2–E6 | standard 6 | 24 |
| `guitar-jazz` | 27 | treble8 | E2–E6 | standard 6 | 24 |
| `guitar-muted` | 29 | treble8 | E2–E6 | standard 6 | 24 |
| `guitar-harmonics` | 32 | treble8 | E2–E6 | standard 6 | 24 |
| `guitar-12` | 26 | treble8 | E2–E6 | standard 6 | 24 |
| `guitar-7` | 30 | treble8 | B1–E6 | B4 B3 G3 D3 A2 E2 B1 | 24 |
| `guitar-baritone` | 30 | treble8 | B1–E5 | B3 F#3 D3 A2 E2 B1 | 22 |
| `bass` | 34 | bass8 | E1–G4 | G2 D2 A1 E1 | 24 |
| `bass-pick` | 35 | bass8 | E1–G4 | G2 D2 A1 E1 | 24 |
| `bass-fretless` | 36 | bass8 | E1–G4 | G2 D2 A1 E1 | 24 |
| `bass-acoustic` | 33 | bass8 | E1–G4 | G2 D2 A1 E1 | 24 |
| `bass-5` | 34 | bass8 | B0–G4 | G2 D2 A1 E1 B0 | 24 |
| `bass-6` | 34 | bass8 | B0–C5 | C3 G2 D2 A1 E1 B0 | 24 |
| `ukulele` | 25 | treble8 | C4–A5 | A4 E4 C4 G4 | 15 |
| `ukulele-low-g` | 25 | treble8 | G3–A5 | A4 E4 C4 G3 | 15 |
| `banjo` | 106 | treble8 | D3–A5 | D4 B3 G3 D3 G4 | 22 |
| `mandolin` | 25 | treble8 | G3–E6 | E5 A4 D4 G3 | 24 |

All fretted instruments have `transpose = (0, 0, −1)`: they sound an octave
below the written pitch.

### 6.2 Bowed

| `instrument` | GM | clef | range | tuning |
|---|---|---|---|---|
| `violin` | 41 | treble | G3–A7 | E5 A4 D4 G3 |
| `viola` | 42 | alto | C3–E6 | A4 D4 G3 C3 |
| `cello` | 43 | bass | C2–A5 | A3 D3 G2 C2 |
| `contrabass` | 44 | bass8 | E1–G4 | G2 D2 A1 E1 |
| `fiddle` | 111 | treble | G3–A7 | E5 A4 D4 G3 |
| `strings` | 49 | grand (treble+bass) | C2–C7 | none |
| `strings-solo` | 44 | grand | C2–C7 | none |

`contrabass` has `transpose = (0, 0, −1)`.

### 6.3 Keyboard

| `instrument` | GM | clefs | range |
|---|---|---|---|
| `piano` | 1 | grand | A0–C8 |
| `piano-bright` | 2 | grand | A0–C8 |
| `epiano` | 5 | grand | E1–G7 |
| `harpsichord` | 7 | grand | C2–C7 |
| `clavinet` | 8 | grand | C2–C7 |
| `celesta` | 9 | treble | C3–C7 |
| `organ` | 17 | grand | C2–C7 |
| `organ-church` | 20 | grand | C2–C7 |
| `accordion` | 22 | treble | C3–C7 |
| `harmonica` | 23 | treble | C4–C7 |
| `harp` | 47 | grand | C1–G7 |
| `synth-lead` | 81 | treble | C2–C6 |
| `synth-pad` | 90 | grand | C1–C7 |
| `synth-bass` | 39 | bass | E1–E4 |

### 6.4 Mallets

| `instrument` | GM | clef | range |
|---|---|---|---|
| `vibraphone` | 12 | treble | F3–F6 |
| `marimba` | 13 | grand | C2–C7 |
| `xylophone` | 14 | treble | F4–C8 |
| `glockenspiel` | 10 | treble | G5–C8 |
| `tubular-bells` | 15 | treble | C4–F6 |
| `timpani` | 48 | bass | D2–A3 |
| `steel-drums` | 115 | treble | D3–F5 |

### 6.5 Wind

`transpose` = (diatonic, chromatic, octave-change); see 14.4.

| `instrument` | GM | clef | range | transpose | key_shift |
|---|---|---|---|---|---|
| `flute` | 74 | treble | C4–D7 | (0, 0, 0) | 0 |
| `flute-alto` | 74 | treble | G3–G6 | (0, 0, 0) | 0 |
| `piccolo` | 73 | treble | C5–C8 | (0, 0, +1) | 0 |
| `recorder` | 75 | treble | C5–D7 | (0, 0, 0) | 0 |
| `pan-flute` | 76 | treble | C4–C7 | (0, 0, 0) | 0 |
| `shakuhachi` | 78 | treble | C4–C7 | (0, 0, 0) | 0 |
| `ocarina` | 79 | treble | C5–F6 | (0, 0, 0) | 0 |
| `oboe` | 69 | treble | Bb3–A6 | (0, 0, 0) | 0 |
| `english-horn` | 70 | treble | E3–B5 | (−4, −7, 0) | +1 |
| `bassoon` | 71 | bass | Bb1–E5 | (0, 0, 0) | 0 |
| `contrabassoon` | 71 | bass8 | Bb0–E4 | (0, 0, −1) | 0 |
| `clarinet` | 72 | treble | D3–Bb6 | (−1, −2, 0) | +2 |
| `clarinet-bass` | 72 | bass | D2–Bb4 | (−1, −2, −1) | +2 |
| `sax-soprano` | 65 | treble | Ab3–E6 | (−1, −2, 0) | +2 |
| `sax-alto` | 66 | treble | Db3–Ab5 | (−5, −9, 0) | +3 |
| `sax-tenor` | 67 | treble | Ab2–E5 | (−1, −2, −1) | +2 |
| `sax-baritone` | 68 | treble | Db2–Ab4 | (−5, −9, −1) | +3 |
| `trumpet` | 57 | treble | E3–C6 | (−1, −2, 0) | +2 |
| `trumpet-c` | 57 | treble | E3–C6 | (0, 0, 0) | 0 |
| `flugelhorn` | 57 | treble | E3–Bb5 | (−1, −2, 0) | +2 |
| `muted-trumpet` | 60 | treble | E3–C6 | (−1, −2, 0) | +2 |
| `trombone` | 58 | bass | E2–Bb4 | (0, 0, 0) | 0 |
| `trombone-bass` | 58 | bass | Bb1–Bb4 | (0, 0, 0) | 0 |
| `tuba` | 59 | bass | D1–F4 | (0, 0, 0) | 0 |
| `horn` | 61 | treble | B1–F5 | (−4, −7, 0) | +1 |
| `brass-section` | 62 | grand | E2–Bb5 | (0, 0, 0) | 0 |

### 6.6 Voice

| `instrument` | GM | clef | range |
|---|---|---|---|
| `voice-soprano` | 53 | treble | C4–C6 |
| `voice-alto` | 53 | treble | G3–G5 |
| `voice-tenor` | 53 | treble8 | C3–C5 |
| `voice-bass` | 53 | bass | E2–E4 |
| `voice-choir` | 53 | grand | G2–A5 |
| `voice-oohs` | 54 | treble | G3–A5 |
| `voice-synth` | 55 | treble | C3–C6 |

### 6.7 Drums

| `instrument` | GM | clef | range |
|---|---|---|---|
| `drums` | none | percussion | C1–C8 |
| `percussion` | none | percussion | C1–C8 |

`gm` is forbidden on drum tracks: `V-026`.

---

## 7. Tuning, Capo, Frets, Range

Applies only to `fretted` and `bowed`. On other families `tuning` is
forbidden: `V-027`.

### 7.1 `tuning`

Three forms:

1. Absent: the preset tuning is used.
2. String: a named tuning; the key is `(name, preset string count)`. An
   unknown name is `V-027`.
3. Array of pitch names, exactly one per preset string; otherwise `V-027`.

Open strings must be pairwise distinct: `V-027`.

Named tunings:

| name | strings | tuning |
|---|---|---|
| `standard` | 4 | G2 D2 A1 E1 |
| `standard` | 5 | G2 D2 A1 E1 B0 |
| `standard` | 6 | E4 B3 G3 D3 A2 E2 |
| `dropD` | 4 | G2 D2 A1 D1 |
| `dropD` | 6 | E4 B3 G3 D3 A2 D2 |
| `dropC` | 6 | D4 A3 F3 C3 G2 C2 |
| `halfStepDown` | 6 | D#4 A#3 F#3 C#3 G#2 D#2 |
| `openG` | 6 | D4 B3 G3 D3 G2 D2 |
| `openD` | 6 | D4 A3 F#3 D3 A2 D2 |
| `DADGAD` | 6 | D4 A3 G3 D3 A2 D2 |
| `mandolin` | 4 | E5 A4 D4 G3 |
| `violin` | 4 | E5 A4 D4 G3 |
| `viola` | 4 | A4 D4 G3 C3 |
| `cello` | 4 | A3 D3 G2 C2 |

### 7.2 `capo` and `frets`

- `capo`: 0 … 12, `fretted` only: `V-028`.
- `frets`: 1 … 36: `V-029`; `frets − capo ≥ 1`: `V-029`.
- `frets` defaults to the preset value.
- Sounding pitch of a note on string `s` at fret `f`:
  `midi = tuning[s] + capo + f`.

### 7.3 `range`

`[low, high]` are pitch names, sounding bounds. `low > high` is `V-031`.

Defaults:

- `fretted` with a tuning: `[min(tuning) + capo, max(tuning) + frets]`;
- everything else: the preset range.

A pitch outside the range is `V-049`.

---

## 8. Drums and Kits

### 8.1 Built-in kit `drums`

| alias | note | display | head | name |
|---|---|---|---|---|
| `K` | 36 | F4 | normal | Bass Drum 1 |
| `K2` | 35 | F4 | diamond | Acoustic Bass Drum |
| `S` | 38 | C5 | normal | Acoustic Snare |
| `Sx` | 37 | C5 | cross | Side Stick |
| `Cl` | 39 | C5 | x | Hand Clap |
| `HH` | 42 | G5 | x | Closed Hi-Hat |
| `HHo` | 46 | G5 | circle-x | Open Hi-Hat |
| `HHp` | 44 | D5 | x | Pedal Hi-Hat |
| `Rd` | 51 | F5 | x | Ride Cymbal 1 |
| `Rd2` | 59 | F5 | circle-x | Ride Cymbal 2 |
| `Rb` | 53 | F5 | diamond | Ride Bell |
| `Cr` | 49 | A5 | x | Crash Cymbal 1 |
| `Cr2` | 57 | B5 | x | Crash Cymbal 2 |
| `Spl` | 55 | A5 | circle-x | Splash Cymbal |
| `Ch` | 52 | A5 | x | Chinese Cymbal |
| `T1` | 50 | E5 | normal | High Tom |
| `T2` | 48 | D5 | normal | Hi-Mid Tom |
| `T3` | 45 | B4 | normal | Low Tom |
| `T4` | 47 | A4 | normal | Low-Mid Tom |
| `FT` | 43 | G4 | normal | High Floor Tom |
| `FT2` | 41 | E4 | normal | Low Floor Tom |

### 8.2 Built-in kit `percussion`

A subset: `K`, `S`, `HH`, plus:

| alias | note | display | head | name |
|---|---|---|---|---|
| `Tamb` | 54 | F5 | triangle | Tambourine |
| `Cow` | 56 | E5 | triangle | Cowbell |
| `Cb` | 69 | E5 | cross | Cabasa |
| `Shk` | 70 | G5 | diamond | Maracas |
| `Tri` | 81 | B4 | triangle | Open Triangle |
| `Sticks` | 31 | D5 | cross | Sticks |
| `Bng` | 60 | A5 | normal | Hi Bongo |
| `BngL` | 61 | G5 | normal | Low Bongo |
| `Cng` | 63 | C5 | diamond | Open Hi Conga |
| `CngL` | 64 | A4 | diamond | Low Conga |

### 8.3 Custom kit

`kit` is an object `alias → { note, display?, head?, name? }`.

- `note`: integer 0 … 127: `V-033`.
- `display`: a pitch name, default `C5`: `V-033`.
- `head`: a string, default `normal`.
- The triple `(display-step, display-octave, head)` must not coincide with any
  built-in entry of the same kit: `V-033`.
- Custom aliases override built-in ones with the same name.
- The alias syntax is not diagnosed separately, but to be usable in a bar an
  alias must match `^[A-Z][A-Za-z0-9]{0,11}$` and must not look like
  `d<number>`.

### 8.4 Writing a drum note

- `dN` is a direct MIDI number, 0 … 127 (`V-031`).
- `alias` is a name from the kit; an unknown name is `V-031`.

---

## 9. Bar Grammar

### 9.1 Whitespace rules

A bar string must:

- be non-empty;
- equal its own `strip()`;
- contain no two consecutive spaces;
- contain no `\t`, `\r`, `\n`, `|`.

A violation is `V-040`. An empty voice is `V-042`.

### 9.2 Splitting

Tokens are separated by single spaces at bracket depth 0. The characters `(`,
`[`, `{` increase the depth; `)`, `]`, `}` decrease it. Spaces are allowed
inside brackets.

The token `&` opens a new voice. At most 4 voices: `V-042`.

### 9.3 Event syntax

```
measure  = token { SP token }
token    = "&" | tuplet | event
event    = heads ":" tail
heads    = "r" | head | "[" head { "," head } "]"
tail     = base [ dots ] [ "~" ] [ "(" modifiers ")" ]
base     = "w" | "h" | "q" | "e" | "s" | "t" | "x"
dots     = "." | ".."
```

The colon separating heads from duration is the last colon at depth 0. A
missing colon is `V-041`. A `tail` that does not match is `V-041`.

### 9.4 Durations

| `base` | quarters | MusicXML `type` |
|---|---|---|
| `w` | 4 | whole |
| `h` | 2 | half |
| `q` | 1 | quarter |
| `e` | 1/2 | eighth |
| `s` | 1/4 | 16th |
| `t` | 1/8 | 32nd |
| `x` | 1/16 | 64th |

Dots: 0 → ×1, 1 → ×3/2, 2 → ×7/4.

### 9.5 Heads

```
head      = pitch | fret | drum
pitch     = STEP [ "#" | "##" | "b" | "bb" ] OCT [ "^" STRING ]
fret      = "t" STRING "." FRET
drum      = "d" MIDI | ALIAS
```

- `STEP` = `A`…`G`, `OCT` = `-1` | `0`…`9`.
- A MIDI number outside 0 … 127 is `V-043`; a malformed head is `V-043`.
- `STRING` = 1 … number of strings: `V-044`.
- `FRET` ≤ `frets − capo`: `V-045`; `t…` on an instrument without strings is
  `V-045`.
- On an instrument without strings the `^S` suffix is accepted and ignored.

### 9.6 Chords

- An empty `[]` is `V-046`.
- An empty head inside is `V-046`.
- Two heads with the same MIDI number are `V-046`.
- Two heads with the same `^S` are `V-046`.
- A chord on `wind` or `voice` is `V-047`.
- A chord that is not playable in the tuning is `V-048`.

### 9.7 Ties

`~` after the dots ties the whole event; `~` after a head inside `[]` ties
only that head. Using both at once is `V-051`.

- A tie on a rest is `V-050`.
- A rest accepts only a dynamic: `V-050`.
- A tie together with `st`, `let`, `ho`, `po`, `sl`, `trem` is `V-074`.
- Ties are forbidden on drums: `V-066`.
- A tie with no following event of the same pitch is `V-064`.
- For `kind == "pitch"` the spelling of the target must match: `V-065`.
- `^S` of source and target must match: `V-065`.

### 9.8 Tuplets and other divisions

```
tuplet   = N [ ":" M ] "{" members "}"
members  = event { ( "," | SP ) event }
```

- `N`: 2 … 16: `V-061`.
- `M`: 1 … 16, `M ≠ N`: `V-061`.
- Default `M`: 2→3, 4→3, 8→6, 16→12; otherwise the largest power of two
  smaller than `N`.
- Nesting is forbidden: `V-061`.
- The duration of each member is multiplied by `M/N`.

### 9.9 Bar filling

The sum of durations of a voice must equal the bar length: `V-060`.

---

## 10. Modifiers

A comma-separated list inside `(...)`. An empty list or an empty element is
`V-070`. A repeat is `V-070`. An unknown name is `V-070`.

### 10.1 Dynamics

`ppp` 16, `pp` 32, `p` 48, `mp` 64, `mf` 80, `f` 96, `ff` 112, `fff` 127.

At most one dynamic per event: `V-070`. Two different dynamics at the same
moment (in different voices): `V-070`.

### 10.2 Numeric parameters

| Form | Allowed | Code |
|---|---|---|
| `v=N` | 1 … 127 | `V-077` |
| `bend=X` | `0.5`, `1`, `1.5`, `2` | `V-077` |

### 10.3 Named modifiers

| Name | Meaning |
|---|---|
| `acc` | accent |
| `marc` | marcato |
| `ferm` | fermata |
| `st` | staccato |
| `ten` | tenuto |
| `ghost` | ghost note |
| `pm` | palm mute |
| `let` | let ring |
| `ho` | hammer-on (source) |
| `po` | pull-off (source) |
| `sl` | slide (source) |
| `harm` | natural harmonic |
| `trem` | tremolo |
| `pizz` | pizzicato |
| `arco` | arco |
| `ped` | pedal |
| `breath` | breath mark |

### 10.4 Availability by family

| Modifier | fretted | bowed | keyboard | mallets | wind | voice | drums |
|---|---|---|---|---|---|---|---|
| `acc`, `marc`, `ferm`, `v`, dynamics | + | + | + | + | + | + | + |
| `st`, `ten` | + | + | + | + | + | + | − |
| `ghost` | + | − | − | − | − | − | + |
| `pm` | + | − | − | − | − | − | − |
| `let` | + | − | + | + | − | − | − |
| `ho`, `po` | + | − | − | − | − | − | − |
| `sl` | + | + | − | − | − | − | − |
| `bend` | + | − | − | − | − | − | − |
| `harm` | + | + | − | − | − | − | − |
| `trem` | + | + | + | + | − | − | + |
| `pizz`, `arco` | − | + | − | − | − | − | − |
| `ped` | − | − | + | + | − | − | − |
| `breath` | − | − | − | − | + | + | − |

A violation is `V-071`.

### 10.5 Incompatible pairs

`{ho,po}`, `{ho,sl}`, `{po,sl}`, `{pm,let}`, `{st,ten}`, `{acc,marc}`,
`{pizz,arco}`, `{let,st}`, `{let,ho}`, `{let,po}`, `{let,sl}`,
`{trem,let}`, `{trem,ho}`, `{trem,po}`, `{trem,sl}`, `{trem,bend}`.

A violation is `V-073`.

### 10.6 Restrictions by event kind

`ho`, `po`, `sl`, `bend` require a single note (`kind == "note"`): `V-072`.

---

## 11. Performance Semantics

### 11.1 Length factor

`length_factor` is the minimum of the applicable values:

| Modifier | Factor |
|---|---|
| `ten` | 1 |
| `pm` | 3/5 |
| `st` | 1/2 |
| (default) | 9/10 |

### 11.2 Sounding end

```
if let:          bar_start + bar_len
else if ho|po|sl: onset + length
else:            onset + length * length_factor
```

### 11.3 Velocity

```
if v=N:  N
else:
  x = dyn
  if pm:    x *= 0.7
  if ghost: x *= 0.5
  if acc:   x += 16
  if marc:  x += 24
  x = floor(x)
  if the note is the target of ho|po|sl: x = x * 17 // 20
  clamp(x, 1, 127)
```

`dyn` is the current dynamic, default `mf` = 80.

### 11.4 Tie chains

Sounding starts at a head without `tie_in`. It ends at the end of the last
event of the chain. The chain is built via `next_ev` with matching MIDI
numbers; depth is limited to 256 steps.

### 11.5 Tremolo

Number of strokes: `max(1, floor(length / (1/8)))`. Step: `length / strokes`.
All strokes get the same velocity.

### 11.6 Legato

`ho` (ascending), `po` (descending), `sl` (non-zero interval).

- The target must exist: `V-075`.
- The target must be a single note: `V-075`.
- Direction must match: `V-075`.
- For `fretted`, the pair must share at least one string: `V-076`.
- The target receives `legato_in`; its velocity is multiplied by 17/20.

### 11.7 Overlaps

For each `(channel, midi)` pair, spans are sorted by `(start, order)`.

- Same start: one span remains, `end` = maximum, `velocity` = maximum.
- Overlap: the `end` of the earlier span is truncated to the `start` of the
  next.

### 11.8 Pedal

Interval: `[onset, end of tie chain]`. A start on a head with `tie_in` does
not open a new pedal. Intervals are merged; pedal-off comes at least 1 tick
after pedal-on.

---

## 12. String Assignment

For `fretted` and `bowed`, each head is assigned `(string, fret)`
deterministically.

Candidates for a head:

- `fretted`: `fret = midi − (tuning[s] + capo)`, `0 ≤ fret ≤ frets − capo`;
- `bowed`: `midi ≥ tuning[s]`, `fret = midi − tuning[s]`.

If `^S` is given, only candidates on that string remain.

Strings are enumerated without repeats; the minimum of the key

```
(fret span, sum of frets, tuple of string numbers)
```

is chosen. No solution: `V-048`.

---

## 13. MIDI Mapping

Format 1, 960 ticks per quarter note.

### 13.1 Message order within one tick

| Priority | Message |
|---|---|
| 0 | meta |
| 1 | note off |
| 2 | pedal off (CC 64 = 0) |
| 3 | program change |
| 4 | controller |
| 5 | pedal on (CC 64 = 127) |
| 6 | pitch wheel |
| 7 | note on |

### 13.2 Conductor track (0)

| Moment | Message |
|---|---|
| 0 | Track Name (FF 03) = `title` |
| on change | Time Signature (FF 58) |
| on change | Key Signature (FF 59), signed `fifths` |
| on change | Set Tempo (FF 51), µs per quarter |
| each `section` | Marker (FF 06) |
| end | End of Track (FF 2F) |

### 13.3 Instrument track

1. Track Name = `name`.
2. Program Change = `gm − 1` (melodic tracks).
3. For `fretted`: RPN 0,0 (pitch bend sensitivity) = 2 semitones, then RPN
   null (CC 101/100 = 127).
4. `volume` → CC 7, `pan` → CC 10 (`pan + 64`).
5. Note on / note off pairs. `note off` comes at least 1 tick after
   `note on`.
6. `bend=X`: pitch wheel 0 at the start, `X * 4096` after `(ticks // 8)`,
   0 at the end.
7. `ped`: CC 64 on/off over merged intervals.
8. `pizz` → Program Change 46, `arco` → the base GM program.
9. End of Track at the maximum of the track's last event and `document.end`.

---

## 14. MusicXML 4.0 Mapping

### 14.1 Root

```
score-partwise @version="4.0"
  work / work-title
  identification
    creator @type="composer"        (if given)
    encoding / software
    encoding / encoding-date
    encoding / supports @element="accidental" @type="yes"
  part-list / score-part @id="P{i}"
  part @id="P{i}"
```

### 14.2 `part-list`

Melodic track: `score-instrument @id="P{i}-I1"` with `instrument-name`, then
`midi-instrument @id="P{i}-I1"` with `midi-channel`, `midi-program` (1-based),
and, if present, `volume` (`volume × 100 / 127`) and `pan` (`pan × 90 / 64`).

Drums: all `score-instrument` elements (`P{i}-I{midi}`, one per used note),
then all `midi-instrument` elements with `midi-channel` 10 and
`midi-unpitched = midi + 1`.

### 14.3 Measure

Order inside `measure`:

1. `attributes`: in the first bar and on key/time change. Contents:
   `divisions` (first bar), `key`, `time`, `staves`, `clef…`, `transpose`.
2. `direction`: rehearsal mark (`rehearsal`) and metronome on the first
   track.
3. Content of staff 1: voice 1, `backup`, voice 2, …
4. `backup`, content of staff 2, …

`backup` equals the full bar length in `divisions`.

`direction` elements: dynamics (`placement="below"`), `pizz`/`arco`
(`words` + `sound/midi-instrument`), pedal (`pedal type="start"|"stop"`).

### 14.4 Transposition

`fifths` when `notation = "transposed"`:
`fifths = fifths_sounding + key_shift`, brought into −7 … 7 by adding or
subtracting 12.

`<transpose>`: `diatonic`, `chromatic`, `octave-change` from the preset.

Relations:

```
sounding = written + chromatic + 12 × octave_change
written_index = sounding_index − diatonic − 7 × octave_change
```

`index = 7 × octave + STEPS.index(step)`, `STEPS = "CDEFGAB"`.
`alter = sounding_midi − midi_of(step, 0, octave)`.

If `|alter| > 2`, the source spelling is used and `W-013` is emitted.

### 14.5 Element order in `<note>`

Strictly:

```
chord?  pitch | unpitched | rest  duration  tie*  instrument?
voice?  type  dot*  accidental?  time-modification?  notehead?  staff?
notations?
```

(`chord` comes first; `notehead` for `ghost` carries `parentheses="yes"`.)

### 14.6 `<notations>`

Inside `notations` the content is a repeatable `choice` and the order is
free; the writer emits:

1. `tied` (`start`, `stop`, `let-ring`)
2. `slide` (`start`/`stop`, `number="1"`)
3. `technical`: `fret`, `string`, `hammer-on`, `pull-off`, `bend`/
   `bend-alter`, `harmonic`/`natural`, `other-technical` = `"P.M."`
4. `articulations`: `accent`, `strong-accent @type="up"`, `staccato`,
   `tenuto`, `breath-mark`
5. `ornaments` / `tremolo` = 3, `type="single"`
6. `fermata @type="upright"`

### 14.7 Accidentals

State is reset at the start of each bar. The expected value comes from the key
signature; afterwards it is tracked per `(staff, step, octave)`. `<accidental>`
is emitted only when it differs from the current state.

### 14.8 Divisions

`divisions = L × ceil(480 / L)`, where `L` is the least common multiple of the
denominators of all durations in the document.

---

## 15. Verification Invariants (`--verify`)

| Code | Condition |
|---|---|
| `E-900` | the MusicXML cannot be parsed |
| `I-10` | number of measures in a `part` differs from `length` |
| `I-11` | sum of `duration` per `(staff, voice)` in a bar differs from the bar length |
| `I-12` | `part @id="P{i}"` is missing |

`I-10`, `I-11`, `I-12` have level `error` and give exit code 1.

---

## 16. Diagnostics

Levels: `error` (exit code 1) and `warning` (does not affect the exit code).

### 16.1 Document

| Code | Condition |
|---|---|
| `V-001` | document is not an object; a required member is missing |
| `V-002` | `ntx ≠ 4` |
| `V-003` | `tempo` outside 20 … 400 |
| `V-004` | invalid `time` |
| `V-005` | invalid `key` |
| `V-006` | `length` outside 1 … 1024 |
| `V-007` | `tracks` is not an array of 1 … 64, or an element is not an object |
| `V-008` | unknown member (`--strict`) |
| `V-010` | invalid `notation` |
| `V-011` | `measures` is not a non-empty array |
| `V-012` | `changes` is not an array; invalid `bar` |
| `V-013` | a change without parameters |
| `V-014` | `changes` not in ascending order |
| `V-015` | empty `section` |

### 16.2 Track

| Code | Condition |
|---|---|
| `V-020` | invalid or duplicate `id` |
| `V-021` | unknown `instrument` |
| `V-022` | not exactly one of `measures`/`staves` |
| `V-023` | invalid `staves` |
| `V-024` | staves with different bar counts |
| `V-025` | channel: range, 10, duplicate, none free; more than 15 melodic tracks |
| `V-026` | `gm` on drums; `gm` outside 1 … 128 |
| `V-027` | `tuning` problems |
| `V-028` | `capo` problems |
| `V-029` | `frets` problems |
| `V-030` | bar count ≠ `length`; `loop` does not divide `length` |
| `V-031` | `range` problems; invalid drum pitch |
| `V-032` | invalid `clef` |
| `V-033` | `kit` problems |
| `V-034` | `volume`/`pan` out of range |

### 16.3 Notation

| Code | Condition |
|---|---|
| `V-040` | invalid bar string, whitespace, forbidden character |
| `V-041` | missing duration; invalid tail |
| `V-042` | empty voice; more than 4 voices |
| `V-043` | invalid head; MIDI outside 0 … 127 |
| `V-044` | string number out of range |
| `V-045` | `tS.F` errors |
| `V-046` | empty chord; duplicate pitch or string |
| `V-047` | chord on `wind`/`voice` |
| `V-048` | chord not playable |
| `V-049` | pitch out of range |
| `V-050` | tie on a rest; modifier on a rest |
| `V-051` | event tie and head tie together |
| `V-060` | voice does not fill the bar |
| `V-061` | tuplet errors |

### 16.4 Semantics

| Code | Condition |
|---|---|
| `V-064` | tie without target; target without the required pitch; tie across the loop point |
| `V-065` | spelling or string mismatch in a tie |
| `V-066` | tie on drums |
| `V-070` | modifiers: syntax, repeat, unknown name, conflicting dynamics |
| `V-071` | modifier not allowed on the family |
| `V-072` | `ho`/`po`/`sl`/`bend` on a non-note |
| `V-073` | incompatible modifier pair |
| `V-074` | tie together with a forbidden modifier |
| `V-075` | legato target errors |
| `V-076` | legato pair does not share a string |
| `V-077` | invalid `v=`/`bend=` |

### 16.5 Other

| Code | Level | Condition |
|---|---|---|
| `W-001` | warning | `--verify` without `--xml` |
| `W-013` | warning | spelling not representable under transposition |
| `E-000` | error | file read or JSON parse error |
| `E-900` | error | MusicXML cannot be parsed |
| `I-10`, `I-11`, `I-12` | error | see section 15 |

---

## 17. Command Line

```
python -m ntx4 INPUT [--midi FILE] [--xml FILE] [--validate] [--strict]
                      [--verify] [--report FILE] [--quiet]
python -m ntx4 --self-test
```

| Exit code | Condition |
|---|---|
| 0 | success |
| 1 | validation or verification errors |
| 2 | `INPUT` cannot be read; `INPUT` not given |

`--report` writes a JSON array of diagnostics:
`{"code", "path", "severity", "message"}`.

`--validate` stops after validating the document.
`--verify` requires `--xml`.

---

## 18. Known Implementation Limitations

1. The type of `title` is not checked.
2. `^S` on an instrument without strings is accepted and ignored.
3. The syntax of custom kit aliases is not diagnosed separately.
4. `<pedal type="stop"/>` is placed in the bar where the chain ends, not at
   the exact tick; an exact position would require `<forward>` and break
   voice alignment.
5. `<tremolo>` is always `type="single"` with value 3; double-stroke
   tremolos are not distinguished.
6. `pizz`/`arco` do not change `<sound>` at score level, only at the event
   point.
7. `<slur>` is not generated; legato is expressed through `technical`/`slide`.

---

## 19. Conformance

An implementation conforms to this specification if:

```bash
python -m ntx4 --self-test          # 91 tests, OK
python -m ntx4 ember.ntx --validate --strict --report diags.json   # []
python -m ntx4 ember.ntx --midi ember.mid --xml ember.musicxml --verify
```

and the last command exits with code 0 and prints no diagnostics.
