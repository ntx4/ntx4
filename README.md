# NTX 4

A compact, plain-text, JSON-based score format that is easy for both humans
and language models to write. One `.ntx` file converts to a Standard MIDI
File and MusicXML 4.0.

- Specification: [SPEC-ntx4.md](SPEC-ntx4.md)
- Reference implementation: [`ntx4/`](ntx4/) (Python 3.9+)
- Examples: [`examples/`](examples/)
- Prompt for LLM composers: [`llm/specification.txt`](llm/specification.txt)

## Quick start

```bash
python -m ntx4 examples/ember.ntx --midi ember.mid --xml ember.musicxml --verify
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

## License

Code: MIT. Specification: CC0
