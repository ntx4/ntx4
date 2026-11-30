# FAQ

## General

### What is NTX 4?

A plain-text, JSON-based score format. One `.ntx` file holds the whole piece:
tempo, key, sections and every note of every instrument. It converts to a
Standard MIDI File and to MusicXML 4.0, so you can hear it in any player and
open it in any notation editor.

### Why JSON, and not LilyPond or ABC?

Because the target writer is a language model as much as a human. JSON is
strict, unambiguous and already in a model's training distribution. There is
one way to write a bar, one way to write a pitch, and the validator can point
at an exact path (`/tracks/0`, bar 12) when something is wrong.

### Is it meant to replace MIDI or MusicXML?

No. It is a source format. MIDI loses spelling and notation, MusicXML is
verbose and hard to write by hand. NTX 4 is what you author; MIDI and MusicXML
are what you export.

### Do I need to know music theory to use it?

To write a melody by hand, yes, at least a little. To have a model write one
for you, no. If you can name a genre, a key and a mood, that is enough.

## Writing a file

### How long should a bar string be?

Every voice in a bar must sum to exactly the bar length. In 4/4 that is 4
quarters, so `"C4:h E4:h"`, `"C4:w"` and `"C4:q D4:q E4:q F4:q"` are all
valid. Use rests (`r`) to fill gaps. This single rule causes most beginner
errors.

### Do I have to write sharps and flats every time?

Yes. Pitches are absolute and the key signature never alters a note. In A
minor, the raised seventh is always written `G#4`, every occurrence, in every
bar. This is deliberate: it removes all ambiguity for both humans and models.

### Can I write a chord?

Yes, in square brackets with no spaces inside: `[E2,B2,E3]:q`. Guitar chords
must be playable on the actual instrument; the rule is in section 5 of the
specification, and the validator enforces it. Bass plays single notes only.

### How do I tie a note across a barline?

Put `~` after the duration and repeat the same pitch as the first event of the
next bar: `"A4:h~ A4:h"` followed by `"A4:w"`. Bar strings stay independent,
so a tie never makes a bar invalid on its own.

### How do I write two independent voices on one staff?

Join them with `&`: `"E4:q F4:q & C3:h"`. Up to four voices. Each voice must
fill the bar by itself.

### My bar sums to 3.5 quarters. What do I do?

Add a rest: `r:e` at the end, or wherever the gap is. Do not shorten a note to
make it fit; that usually breaks the rhythm you meant. Compose beat by beat:
each beat group should add up to one quarter unless a single note spans beats.

### Can I use triplets at the same time as normal notes?

Within one voice, a tuplet occupies its own duration and sums like any other
event. Do not nest tuplets, and do not put a normal note inside `3{ }`.

### How do I write drums?

Use the drum aliases on a track whose instrument is `drums`: `K`, `S`, `HH`,
`Cr`, `Rd`, `T1`…`FT`. Simultaneous hits go in brackets: `[K,Cr]:q`. No
tuning, no pitch, and no `gm` needed. One voice is enough for most grooves.

### Can I change tempo or key in the middle?

Yes, with the `changes` array: `{"bar": 25, "section": "Solo", "tempo": 184}`.
Values apply until the next change. `bar` must be ascending.

### What time signatures are supported?

Any `N/D` with N between 1 and 32 and D in 2, 4, 8 or 16. 4/4 is the
best-tested path; odd meters work, but check the output in a notation editor.

### Can I write lyrics, repeat signs or a pickup bar?

Lyrics: no, they belong in MusicXML or a separate text file. Dynamics,
accents, staccato, tenuto, fermata, palm mute, harmonics, bends and legato are
supported as modifiers. Repeat signs and pickup bars are not part of the
format: write the bars out, or start the piece with a shorter first section.

## Tools and conversion

### How do I convert a file?

```bash
python -m ntx4 song.ntx --midi song.mid --xml song.musicxml --verify
```

`--verify` re-reads the generated MusicXML and checks bar count and durations.
Exit code 0 means everything worked, 1 means validation or verification
errors, 2 means the input file could not be read.

### Do I need to install anything?

Python 3.9 or newer. The reference implementation uses only the standard
library: no `pip install`, no external packages.

### Can I convert MIDI back to NTX?

Not with the reference tools. MIDI has no concept of spelling or voicing, so
the result would be guesswork. Write NTX, export MIDI.

### The MIDI plays but sounds wrong. Why?

MIDI carries only program numbers and notes. Check `gm` (instrument) and
`instrument` on each track, and remember that pitches are sounding pitch:
guitar is written an octave higher than it sounds.

### MusicXML opens with the wrong enharmonics. Why?

The key signature does not alter pitches, so spell every accidental
explicitly. `Bb4` and `A#4` are different notes in NTX and may render
differently.

## Errors

### `Expecting value: line 2 column 1`

The file is not valid JSON. Usually it means a stray line before the object: a
``` fence copied from a chat, an explanatory sentence, or a byte order mark.
The first non-space character must be `{`. Check with:

```bash
head -3 song.ntx
python -c "import json; json.load(open('song.ntx', encoding='utf-8-sig'))"
```

The second command strips a byte order mark; if it succeeds, re-save the file
as UTF-8 without BOM.

### `... sums to 7/2, bar is 4`

That bar's voice is too short or too long. The message gives the track path,
the bar and the voice. Count the durations again, then check the `changes`
array in case the time signature changed near that bar.

### The validator reports many errors on one track. Should I fix them one by one?

Rewrite the whole track array instead. Fixing bar 12 often shifts bar 13.
Paste the error list back into the chat with your model and ask for the full
array.

### Can I ignore warnings?

`--strict` turns warnings into errors. Use it before publishing or sharing a
file; use plain `--validate` while sketching.

## Working with language models

### Which prompt do I give the model?

[`llm/specification.txt`](llm/specification.txt), attached to the chat before
your request. Then ask for a genre and a mood, and type "next" after each
step.

### The model writes all tracks at once and gets confused. How do I stop it?

The prompt asks for one track per reply. If it ignores that, say "only gtr1
now" or "one track per message". Shorter requests give better music.

### How do I join the separate track replies into one file?

Ask the model for the complete document: send "assemble" and it re-emits the
skeleton with every `measures` array filled in.

Or merge by hand, which is reliable for four tracks. Each track reply looks
like:

```json
{"gtr1": ["bar 1", "bar 2", "bar 3"]}
```

Open the skeleton in a text editor, find the track whose `"id"` is `"gtr1"`,
and replace its empty `"measures": []` with the array from the reply,
including the outer `[` and `]`. Repeat for each track, then validate:

```bash
python -m ntx4 song.ntx --validate --strict
```

A missing or extra bar in any track shows up here as a bar-count or duration
error, which tells you which array was pasted wrong.

### The model's music is technically valid but boring. What helps?

Be specific: name a reference groove, a tempo, a rhythmic figure, or a chord
progression. Ask for a section-by-section plan first, and correct the plan
before any notes are written.

## Licensing and contributing

### Can I use NTX 4 in a commercial project?

See [LICENSE](LICENSE). The code and the specification are licensed
separately; both permit commercial use with attribution.

### Can I write my own converter or editor?

Yes. The specification is the contract, and the reference implementation is
the test for it. If your tool disagrees with the reference on a valid file,
that is a bug worth reporting.

### How do I report a problem?

Open an issue with the smallest `.ntx` file that reproduces it, the exact
command you ran, and the full output. A five-bar file is far more useful than
a forty-bar one.
