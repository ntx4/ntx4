"""Round-trip invariants checked against the emitted MusicXML."""

import xml.etree.ElementTree as ET
from typing import Dict, List, Tuple

from .document import Document
from .errors import Diag
from .performance import Performance


def verify_musicxml(document: Document, performance: Performance,
                    path: str) -> List[Diag]:
    diags: List[Diag] = []
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        return [Diag("E-900", f"MusicXML does not parse: {exc}")]

    divisions = performance.divisions
    for index, _track in enumerate(document.tracks, start=1):
        part = root.find(f".//part[@id='P{index}']")
        if part is None:
            diags.append(Diag("I-12", f"part P{index} is missing"))
            continue
        measures = part.findall("measure")
        if len(measures) != len(document.bars):
            diags.append(Diag("I-10",
                              f"P{index}: {len(measures)} measures, expected "
                              f"{len(document.bars)}"))
            continue
        for bar_index, measure in enumerate(measures):
            expected = int(document.bars[bar_index].length * divisions)
            totals: Dict[Tuple[str, str], int] = {}
            for element in measure.findall("note"):
                if element.find("chord") is not None:
                    continue
                text = element.findtext("duration")
                if text is None:
                    continue
                key = (element.findtext("staff") or "1",
                       element.findtext("voice") or "1")
                totals[key] = totals.get(key, 0) + int(text)
            for (staff, voice), total in totals.items():
                if total != expected:
                    diags.append(Diag(
                        "I-11",
                        f"P{index} bar {bar_index + 1} staff {staff} "
                        f"voice {voice}: {total} units, expected {expected}"))
    return diags
