import os
import tempfile
import unittest
import xml.etree.ElementTree as ET

from ..document import Document
from ..musicxml import write_musicxml, written_pitch
from ..model import Head
from ..performance import Performance
from ..registry import PRESETS
from ..verify import verify_musicxml


def render(measures, instrument="guitar", **extra):
    raw = {"ntx": 4, "title": "t", "tempo": 140, "time": "4/4", "key": "C",
           "length": len(measures),
           "tracks": [dict(id="t", instrument=instrument,
                           measures=list(measures), **extra)]}
    document = Document(raw)
    performance = Performance(document)
    directory = tempfile.mkdtemp()
    path = os.path.join(directory, "t.musicxml")
    write_musicxml(document, performance, path)
    return document, performance, path, ET.parse(path).getroot()


class TranspositionTests(unittest.TestCase):
    def test_trumpet_sounding_b4(self):
        head = Head("pitch", 71, "B", 0, 4)
        self.assertEqual(
            written_pitch(head, PRESETS["trumpet"].transpose, "transposed"),
            ("C", 1, 5))

    def test_alto_sax_sounding_eb4(self):
        head = Head("pitch", 63, "E", -1, 4)
        self.assertEqual(
            written_pitch(head, PRESETS["sax-alto"].transpose, "transposed"),
            ("C", 0, 5))

    def test_guitar_octave_up(self):
        head = Head("pitch", 64, "E", 0, 4)
        self.assertEqual(
            written_pitch(head, PRESETS["guitar"].transpose, "transposed"),
            ("E", 0, 5))

    def test_concert_mode_is_identity(self):
        head = Head("pitch", 64, "E", 0, 4)
        self.assertEqual(
            written_pitch(head, PRESETS["guitar"].transpose, "concert"),
            ("E", 0, 4))


class OutputTests(unittest.TestCase):
    def test_divisions(self):
        _doc, _perf, _path, root = render(["E4:e r:h. r:e"])
        self.assertEqual(root.findtext(".//divisions"), "480")

    def test_first_duration(self):
        _doc, _perf, _path, root = render(["E4:e r:h. r:e"])
        self.assertEqual(root.findtext(".//note/duration"), "240")

    def test_tuplet_element(self):
        _doc, _perf, _path, root = render(["3{E4:s,G4:s,A4:s} r:h.."])
        self.assertEqual(
            root.findtext(".//time-modification/actual-notes"), "3")
        self.assertEqual(
            root.findtext(".//time-modification/normal-notes"), "2")

    def test_tie_elements(self):
        _doc, _perf, _path, root = render(["E4:q~ E4:q r:h"])
        ties = [(t.get("type")) for t in root.findall(".//note/tie")]
        self.assertEqual(ties, ["start", "stop"])

    def test_transpose_block(self):
        _doc, _perf, _path, root = render(["B4:w"], instrument="trumpet")
        self.assertEqual(root.findtext(".//transpose/chromatic"), "-2")
        self.assertEqual(root.findtext(".//transpose/diatonic"), "-1")
        self.assertEqual(root.findtext(".//key/fifths"), "2")

    def test_verify_clean(self):
        document, performance, path, _root = render(["E4:q G4:q r:h"])
        self.assertEqual(verify_musicxml(document, performance, path), [])


if __name__ == "__main__":
    unittest.main()
