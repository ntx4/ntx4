import unittest

from ..lexer import find_duration_colon, lex_measure, split_top


class LexMeasureTests(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(lex_measure("E4:q G4:q"), ["E4:q", "G4:q"])

    def test_brackets_keep_spaces(self):
        self.assertEqual(lex_measure("[E4, G4]:q r:h"), ["[E4, G4]:q", "r:h"])

    def test_tuplet_braces(self):
        self.assertEqual(lex_measure("3{E4:s, G4:s}:q"), ["3{E4:s, G4:s}:q"])

    def test_ampersand_is_a_token(self):
        self.assertEqual(lex_measure("E4:h & B3:q D4:q"),
                         ["E4:h", "&", "B3:q", "D4:q"])

    def test_modifier_parentheses(self):
        self.assertEqual(lex_measure("E4:q(pm, acc)"), ["E4:q(pm, acc)"])


class SplitTopTests(unittest.TestCase):
    def test_chord_heads(self):
        self.assertEqual(split_top("E4,G4,B4"), ["E4", "G4", "B4"])

    def test_commas_inside_parentheses(self):
        self.assertEqual(split_top("E4:q(pm,acc),G4:q"),
                         ["E4:q(pm,acc)", "G4:q"])

    def test_commas_and_spaces(self):
        self.assertEqual([p for p in split_top("E4:s G4:s", ", ") if p],
                         ["E4:s", "G4:s"])


class ColonTests(unittest.TestCase):
    def test_simple(self):
        self.assertEqual(find_duration_colon("E4:q"), 2)

    def test_parentheses(self):
        self.assertEqual(find_duration_colon("E4:q(pm)"), 2)

    def test_chord(self):
        self.assertEqual(find_duration_colon("[E4,G4]:h"), 7)

    def test_fret(self):
        self.assertEqual(find_duration_colon("t1.5:q"), 4)

    def test_missing(self):
        self.assertEqual(find_duration_colon("E4q"), -1)


if __name__ == "__main__":
    unittest.main()
