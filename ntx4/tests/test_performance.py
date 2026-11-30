import unittest

from ..document import Document
from ..performance import Performance, tick


def performance(measures, instrument="guitar", **extra):
    raw = {"ntx": 4, "title": "t", "tempo": 140, "time": "4/4", "key": "C",
           "length": len(measures),
           "tracks": [dict(id="t", instrument=instrument,
                           measures=list(measures), **extra)]}
    return Performance(Document(raw))


def notes(perf):
    out = []
    for span in perf.spans:
        out.append((tick(span.start), "on", span.midi, span.velocity))
        out.append((max(tick(span.start) + 1, tick(span.end)), "off",
                    span.midi, 0))
    return sorted(out, key=lambda e: (e[0], e[1]))


class VelocityTests(unittest.TestCase):
    def test_default(self):
        self.assertEqual(notes(performance(["E4:e r:h. r:e"])),
                         [(0, "on", 64, 80), (432, "off", 64, 0)])

    def test_palm_mute(self):
        self.assertEqual(notes(performance(["E4:e(pm) r:h. r:e"])),
                         [(0, "on", 64, 56), (288, "off", 64, 0)])

    def test_ghost(self):
        self.assertEqual(notes(performance(["E4:e(ghost) r:h. r:e"])),
                         [(0, "on", 64, 40), (432, "off", 64, 0)])

    def test_accent(self):
        self.assertEqual(notes(performance(["E4:q(acc) r:h."])),
                         [(0, "on", 64, 96), (864, "off", 64, 0)])

    def test_marcato(self):
        self.assertEqual(notes(performance(["E4:q(marc) r:h."])),
                         [(0, "on", 64, 104), (864, "off", 64, 0)])

    def test_tenuto_is_full_length(self):
        self.assertEqual(notes(performance(["E4:q(ten) r:h."])),
                         [(0, "on", 64, 80), (960, "off", 64, 0)])

    def test_palm_mute_and_accent(self):
        self.assertEqual(notes(performance(["E4:q(pm,acc) r:h."])),
                         [(0, "on", 64, 72), (576, "off", 64, 0)])

    def test_velocity_override(self):
        self.assertEqual(notes(performance(["E4:s(v=100) r:h.. r:s"])),
                         [(0, "on", 64, 100), (216, "off", 64, 0)])


class TieTests(unittest.TestCase):
    def test_pair(self):
        self.assertEqual(notes(performance(["E4:q~ E4:q r:h"])),
                         [(0, "on", 64, 80), (1824, "off", 64, 0)])

    def test_chain(self):
        self.assertEqual(notes(performance(["E4:q~ E4:q~ E4:h"])),
                         [(0, "on", 64, 80), (3648, "off", 64, 0)])


class LegatoTests(unittest.TestCase):
    def test_hammer_on(self):
        self.assertEqual(notes(performance(["E4:q(ho) F4:q r:h"])),
                         [(0, "on", 64, 80), (960, "off", 64, 0),
                          (960, "on", 65, 68), (1824, "off", 65, 0)])


class LetRingTests(unittest.TestCase):
    def test_truncated_by_next_note(self):
        self.assertEqual(notes(performance(["E4:q(let) E4:q r:h"])),
                         [(0, "on", 64, 80), (960, "off", 64, 0),
                          (960, "on", 64, 80), (1824, "off", 64, 0)])


class TupletTests(unittest.TestCase):
    def test_triplet(self):
        self.assertEqual(notes(performance(["3{E4:s,G4:s,A4:s} r:h.."])),
                         [(0, "on", 64, 80), (144, "off", 64, 0),
                          (160, "on", 67, 80), (304, "off", 67, 0),
                          (320, "on", 69, 80), (464, "off", 69, 0)])

    def test_septuplet_onsets(self):
        perf = performance(["7{E4:s,G4:s,A4:s,G4:s,E4:s,G4:s,A4:s} r:h."])
        onsets = [tick(s.start) for s in perf.spans]
        self.assertEqual(onsets, [0, 137, 274, 411, 548, 685, 822])


class TremoloTests(unittest.TestCase):
    def test_half_note_produces_sixteen_strokes(self):
        perf = performance(["E4:h(trem) r:h"])
        self.assertEqual(len(perf.spans), 16)
        self.assertEqual(tick(perf.spans[0].start), 0)
        self.assertEqual(tick(perf.spans[-1].start), 1800)


class DivisionsTests(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(performance(["E4:e r:h. r:e"]).divisions, 480)

    def test_septuplet(self):
        self.assertEqual(
            performance(["7{E4:s,G4:s,A4:s,G4:s,E4:s,G4:s,A4:s} r:h."]).divisions,
            483)


if __name__ == "__main__":
    unittest.main()
