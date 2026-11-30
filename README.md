# NTX 4

A compact, plain-text, JSON-based score format that is easy for both humans
and language models to write. One `.ntx` file holds the whole piece: tempo,
key, sections and every note of every instrument. It converts to a Standard
MIDI File and to MusicXML 4.0.

- Specification: [SPEC-ntx4.md](SPEC-ntx4.md)
- Reference implementation: [`ntx4/`](ntx4/) (Python 3.9+, standard library only)
- Examples: [`examples/`](examples/)
- Prompt for LLM composers: [`llm/specification.txt`](llm/specification.txt)
- FAQ: [FAQ.md](FAQ.md)

## Quick start

No installation needed beyond Python 3.9 or newer.

```bash
python -m ntx4 examples/bossa.ntx --validate --strict
python -m ntx4 examples/bossa.ntx --midi bossa.mid --xml bossa.musicxml --verify
```

The first command prints nothing and exits with code 0 if the file is valid.
The second writes a MIDI file and a MusicXML file, then re-reads the MusicXML
to check bar counts and durations.

Run the test suite:

```bash
python -m ntx4 --self-test
```

## Example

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

A bar is a space-separated list of events. Every event is `pitch:duration`,
optionally followed by `~` for a tie and `(modifiers)` in parentheses.
Chords go in square brackets: `[E2,B2,E3]:q`. Voices are joined with `&`.

Full details, including the drum aliases and the chord playability rules,
are in [SPEC-ntx4.md](SPEC-ntx4.md).

## Using it with a language model

Attach [`llm/specification.txt`](llm/specification.txt) to a chat, then ask for
a genre and a mood. The model writes a skeleton first, then one track per
reply. Track replies look like `{"gtr1": [ "bar 1", "bar 2", ... ]}`; copy each
array into the matching `"measures"` field of the skeleton and validate the
result. See [llm/README.md](llm/README.md) for the step-by-step workflow.

## Contents

| Path | What it is |
| --- | --- |
| `SPEC-ntx4.md` | The format specification |
| `ntx4/` | Reference implementation and test suite |
| `examples/` | Small scores to try |
| `llm/` | Prompt for LLM composers |
| `FAQ.md` | Common questions and errors |

## License

Code: MIT. Specification: CC BY 4.0. See [LICENSE](LICENSE).
