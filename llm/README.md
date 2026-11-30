# Prompt for LLM composers

`specification.txt` is a ready-made prompt that teaches a language model to
write music in the NTX 4 format.

## How to use

1. Attach `specification.txt` to a chat (or paste it as the first message).
2. Write a short request, for example:

   > Compose a heavy metal track in harmonic minor, gallop rhythm.
   > Intro, verse, chorus, solo. First make a skeleton, then the notes
   > for gtr1, gtr2, bass and drums. Follow specification.txt.

3. After the skeleton, reply "next" for each track.
4. Save each JSON block to its own file and merge them:

   ```bash
   python tools/assemble.py skeleton.json song.ntx gtr1.json gtr2.json bass.json drums.json
   python -m ntx4 song.ntx --validate --strict
   python -m ntx4 song.ntx --midi song.mid --xml song.musicxml --verify
   ```

5. If the validator reports errors, paste its lines back into the chat.
   The model will rewrite only the affected track.

Full format reference: [SPEC-ntx4.md](../SPEC-ntx4.md).
