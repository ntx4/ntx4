import unittest
from fractions import Fraction

from ..errors import ParseError
from ..parsing import Context, parse_event, parse_head, parse_modifiers
from ..registry import KIT
from ..theory import pitch

TUNING = [pitch(n) for n in ("E4", "B3", "G3", "D3", "A2", "E2")]
GUITAR = Context("fretted", False, TUNING, 0, 24, {})
DRUMS = Context("drums", True, [], 0, 24, dict(KIT))


class ModifierTests(unittest.TestCase):
    def test_dynamic(self):
        self.assertEqual(parse_modifiers("mf"), {"mf": True})

    def test_velocity_and_accent(self):
        self.assertEqual(parse_modifiers("v=100,acc"),
                         {"v": 100, "acc": True})

    def test_bend_fraction(self):
        self.assertEqual(parse_modifiers("bend=1.5")["bend"], Fraction(3, 2))

    def test_conflict(self):
        with self.assertRaises(ParseError) as caught:
            parse_modifiers("ho,po")
        self.assertEqual(caught.exception.code, "V-073")

    def test_two_dynamics(self):
        with self.assertRaises(ParseError) as caught:
            parse_modifiers("mp,mf")
        self.assertEqual(caught.exception.code, "V-070")

    def test_unknown(self):
        with self.assertRaises(ParseError) as caught:
            parse_modifiers("swell")
        self.assertEqual(caught.exception.code, "V-070")

    def test_bad_bend(self):
        with self.assertRaises(ParseError) as caught:
            parse_modifiers("bend=3")
        self.assertEqual(caught.exception.code, "V-077")


class HeadTests(unittest.TestCase):
    def test_pitch(self):
        head = parse_head("F#3", GUITAR)
        self.assertEqual(head.midi, 54)
        self.assertEqual((head.step, head.alter, head.octave), ("F", 1, 3))

    def test_forced_string(self):
        self.assertEqual(parse_head("E4^1", GUITAR).forced_string, 1)

    def test_fret(self):
        head = parse_head("t1.5", GUITAR)
        self.assertEqual(head.midi, 69)                 # open E4 + 5 = A4
        self.assertEqual(head.kind, "fret")
        self.assertEqual((head.forced_string, head.fret), (1, 5))

    def test_fret_out_of_range(self):
        with self.assertRaises(ParseError) as caught:
            parse_head("t1.30", GUITAR)
        self.assertEqual(caught.exception.code, "V-045")

    def test_string_out_of_range(self):
        with self.assertRaises(ParseError) as caught:
            parse_head("t9.1", GUITAR)
        self.assertEqual(caught.exception.code, "V-044")

    def test_drum_alias(self):
        self.assertEqual(parse_head("HH", DRUMS).midi, 42)

    def test_drum_direct(self):
        self.assertEqual(parse_head("d60", DRUMS).midi, 60)

    def test_unknown_alias(self):
        with self.assertRaises(ParseError) as caught:
            parse_head("Zz", DRUMS)
        self.assertEqual(caught.exception.code, "V-031")


class EventTests(unittest.TestCase):
    def test_note(self):
        event = parse_event("E4:q.", GUITAR)
        self.assertEqual(event.kind, "note")
        self.assertEqual(event.length, Fraction(3, 2))

    def test_rest(self):
        self.assertEqual(parse_event("r:h", GUITAR).kind, "rest")

    def test_tied_rest_rejected(self):
        with self.assertRaises(ParseError) as caught:
            parse_event("r:q~", GUITAR)
        self.assertEqual(caught.exception.code, "V-050")

    def test_chord(self):
        event = parse_event("[E4,G4,B4]:h", GUITAR)
        self.assertEqual([h.midi for h in event.heads], [64, 67, 71])

    def test_per_head_tie(self):
        event = parse_event("[E4~,G4]:q", GUITAR)
        self.assertTrue(event.heads[0].tie_out)
        self.assertFalse(event.heads[1].tie_out)

    def test_chord_tie_marks_every_head(self):
        event = parse_event("[E4,G4]:q~", GUITAR)
        self.assertTrue(all(h.tie_out for h in event.heads))

    def test_tied_modifier_rejected(self):
        with self.assertRaises(ParseError) as caught:
            parse_event("E4:q~(st)", GUITAR)
        self.assertEqual(caught.exception.code, "V-074")

    def test_missing_duration(self):
        with self.assertRaises(ParseError) as caught:
            parse_event("E4", GUITAR)
        self.assertEqual(caught.exception.code, "V-041")


if __name__ == "__main__":
    unittest.main()
