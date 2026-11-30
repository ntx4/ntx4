import unittest

from ..document import Document


def make(measures, instrument="guitar", **extra):
    raw = {"ntx": 4, "title": "t", "tempo": 140, "time": "4/4", "key": "C",
           "length": len(measures),
           "tracks": [dict(id="t", instrument=instrument,
                           measures=list(measures), **extra)]}
    return Document(raw)


def codes(document):
    return [d.code for d in document.reporter.errors]


class StructureTests(unittest.TestCase):
    def test_version(self):
        raw = {"ntx": 3, "title": "t", "tempo": 120, "time": "4/4",
               "key": "C", "length": 1,
               "tracks": [{"id": "a", "instrument": "piano",
                           "measures": ["C4:w"]}]}
        self.assertEqual(codes(Document(raw)), ["V-002"])

    def test_all_errors_collected(self):
        raw = {"ntx": 4, "title": "t", "tempo": 10, "time": "5/5",
               "key": "H", "length": 0, "tracks": []}
        found = set(codes(Document(raw)))
        for code in ("V-003", "V-004", "V-005", "V-006", "V-007"):
            self.assertIn(code, found)

    def test_valid_document_has_no_errors(self):
        self.assertEqual(codes(make(["E4:w"])), [])

    def test_unknown_instrument(self):
        raw = {"ntx": 4, "title": "t", "tempo": 120, "time": "4/4",
               "key": "C", "length": 1,
               "tracks": [{"id": "a", "instrument": "kazoo",
                           "measures": ["C4:w"]}]}
        self.assertEqual(codes(Document(raw)), ["V-021"])

    def test_strict_rejects_unknown_member(self):
        raw = {"ntx": 4, "title": "t", "tempo": 120, "time": "4/4",
               "key": "C", "length": 1, "bogus": 1,
               "tracks": [{"id": "a", "instrument": "piano",
                           "measures": ["C4:w"]}]}
        self.assertEqual(codes(Document(raw, strict=True)), ["V-008"])
        self.assertEqual(codes(Document(raw, strict=False)), [])

    def test_comment_members_allowed_in_strict_mode(self):
        raw = {"ntx": 4, "title": "t", "tempo": 120, "time": "4/4",
               "key": "C", "length": 1, "_note": "x",
               "tracks": [{"id": "a", "instrument": "piano",
                           "measures": ["C4:w"]}]}
        self.assertEqual(codes(Document(raw, strict=True)), [])


class MeasureTests(unittest.TestCase):
    def test_bar_length_mismatch(self):
        self.assertEqual(codes(make(["E4:h"])), ["V-060"])

    def test_measure_count_mismatch(self):
        raw = {"ntx": 4, "title": "t", "tempo": 120, "time": "4/4",
               "key": "C", "length": 2,
               "tracks": [{"id": "a", "instrument": "piano",
                           "measures": ["C4:w"]}]}
        self.assertEqual(codes(Document(raw)), ["V-030"])

    def test_chord_unplayable(self):
        # E2 and F2 exist only on the sixth string
        self.assertEqual(codes(make(["[E2,F2]:h r:h"])), ["V-048"])

    def test_pitch_out_of_range(self):
        self.assertEqual(codes(make(["C2:w"])), ["V-049"])

    def test_hammer_on_on_bowed(self):
        doc = make(["E4:q(ho) F4:q r:h"], instrument="violin")
        self.assertEqual(codes(doc), ["V-071"])

    def test_tie_without_target(self):
        self.assertEqual(codes(make(["E4:q~ G4:q r:h"])), ["V-064"])

    def test_tie_at_end_of_score(self):
        self.assertEqual(codes(make(["r:h. E4:q~"])), ["V-064"])

    def test_drums_cannot_be_tied(self):
        doc = make(["[K~,HH]:q r:h."], instrument="drums")
        self.assertEqual(codes(doc), ["V-066"])

    def test_hammer_on_must_ascend(self):
        self.assertEqual(codes(make(["F4:q(ho) E4:q r:h"])), ["V-075"])

    def test_two_voices(self):
        self.assertEqual(codes(make(["E4:h G4:h & B3:w"])), [])

    def test_empty_voice(self):
        self.assertEqual(codes(make(["E4:w &"])), ["V-042"])


class LoopTests(unittest.TestCase):
    def test_loop_length(self):
        self.assertEqual(codes(make(["E4:w", "G4:w"], loop=True)), [])

    def test_loop_not_a_divisor(self):
        raw = {"ntx": 4, "title": "t", "tempo": 120, "time": "4/4",
               "key": "C", "length": 3,
               "tracks": [{"id": "a", "instrument": "piano", "loop": True,
                           "measures": ["C4:w", "D4:w"]}]}
        self.assertEqual(codes(Document(raw)), ["V-030"])

    def test_tie_across_loop_point(self):
        raw = {"ntx": 4, "title": "t", "tempo": 120, "time": "4/4",
               "key": "C", "length": 4,
               "tracks": [{"id": "a", "instrument": "piano", "loop": True,
                           "measures": ["C4:w", "C4:h~ r:h"]}]}
        self.assertIn("V-064", codes(Document(raw)))


if __name__ == "__main__":
    unittest.main()
