# Prompt for LLM composers

`specification.txt` is a ready-made prompt that teaches a language model to
write music in the NTX 4 format.

## How to use

1. Attach `specification.txt` to a chat, or paste it as the first message.
2. Write a short request, for example:

   > Compose a bossa nova for flute, nylon guitar and bass, with brushed
   > drums. Intro, theme, variation. Make a skeleton first, then the notes
   > for each track. Follow specification.txt.

3. After the skeleton, reply "next" for each track in turn. The model emits
   one JSON block per track: `{"<track id>": ["bar 1", "bar 2", ...]}`.
4. Merge the blocks into the skeleton. Either send "assemble" and let the
   model emit the complete document, or paste each array into the matching
   `"measures"` field by hand. Then check the result:

   ```bash
   python -m ntx4 song.ntx --validate --strict
   python -m ntx4 song.ntx --midi song.mid --xml song.musicxml --verify
   ```

   A track with the wrong number of bars, or a bar whose voice does not fill
   the bar, is reported here with its track path and bar number.

5. If the validator reports errors, paste its lines back into the chat along
   with which track they belong to. The model rewrites only that track.

## Notes

- The model has no memory between chats. `specification.txt` is what carries
  the format forward; keep it attached for the whole session.
- Keep requests short. A genre, a mood, a tempo and a reference groove work
  better than a paragraph of adjectives.
- The skeleton's plan table is binding. If the chords are wrong, ask for a new
  skeleton before any notes are written.

Full format reference: [SPEC-ntx4.md](../SPEC-ntx4.md).
