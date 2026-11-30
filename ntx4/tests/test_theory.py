import unittest
from fractions import Fraction

from ..theory import (DOT_FACTOR, DURATION_BASE, default_tuplet_normal,
                      key_alters, key_signature, midi_of, parse_pitch_name,
                      pitch, spell)


class PitchTests(unittest.TestCase):
    def test_midi_of(self):
        self.assertEqual(midi_of("C", 0, 4), 60)
        self.assertEqual(midi_of("A", 0, 4), 69)
        self.assertEqual(midi_of("C", 0, -1), 0)
        self.assertEqual(midi_of("G", 0, 9), 127)

    def test_pitch_name_roundtrip(self):
        for name in ("C4", "F#3", "Bb2", "Ebb1", "C#5"):
            self.assertEqual(midi_of(*parse_pitch_name(name)), pitch(name))

    def test_bad_pitch_names(self):
        for name in ("H4", "C", "C#", "C10", "c4"):
            with self.assertRaises(ValueError):
                parse_pitch_name(name)

    def test_spell(self):
        self.assertEqual(spell(61, False), ("C", 1, 4))
        self.assertEqual(spell(61, True), ("D", -1, 4))
        self.assertEqual(spell(60, False), ("C", 0, 4))
        self.assertEqual(spell(0, False), ("C", 0, -1))


class KeyTests(unittest.TestCase):
    def test_signatures(self):
        self.assertEqual(key_signature("C"), (0, 0))
        self.assertEqual(key_signature("Em"), (1, 1))
        self.assertEqual(key_signature("Cb"), (-7, 0))

    def test_alters(self):
        self.assertEqual(key_alters(0)["F"], 0)
        self.assertEqual(key_alters(1)["F"], 1)
        self.assertEqual(key_alters(-1)["B"], -1)
        # три бемоля: B, E, A
        self.assertEqual(key_alters(-3)["B"], -1)
        self.assertEqual(key_alters(-3)["E"], -1)
        self.assertEqual(key_alters(-3)["A"], -1)
        self.assertEqual(key_alters(-3)["D"], 0)
        # три диеза: F, C, G
        self.assertEqual(key_alters(3)["G"], 1)
        self.assertEqual(key_alters(3)["D"], 0)

class DurationTests(unittest.TestCase):
    def test_values(self):
        self.assertEqual(DURATION_BASE["w"], Fraction(4))
        self.assertEqual(DURATION_BASE["x"], Fraction(1, 16))
        self.assertEqual(DURATION_BASE["h"] * DOT_FACTOR[1], Fraction(3))
        self.assertEqual(DURATION_BASE["q"] * DOT_FACTOR[2], Fraction(7, 4))

    def test_tuplet_normal(self):
        self.assertEqual(default_tuplet_normal(3), 2)
        self.assertEqual(default_tuplet_normal(5), 4)
        self.assertEqual(default_tuplet_normal(7), 4)
        self.assertEqual(default_tuplet_normal(16), 12)


if __name__ == "__main__":
    unittest.main()
