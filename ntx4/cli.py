"""Command line entry point."""

import argparse
import json
import os
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .document import Document
from .errors import Diag
from .midi import write_midi
from .musicxml import write_musicxml
from .performance import Performance
from .verify import verify_musicxml

SOFTWARE = "ntx4.py"


def _unique_keys(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON member {key!r}")
        result[key] = value
    return result


def load(path: str) -> Dict[str, Any]:
    with open(path, "rb") as handle:
        raw = handle.read()
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique_keys)


def emit(diags, stream=sys.stderr) -> None:
    for diag in diags:
        location = f"{diag.path}: " if diag.path else ""
        stream.write(f"{diag.severity}: {diag.code}: {location}{diag.message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m ntx4", description="NTX 4.0 reader and converter")
    parser.add_argument("input", nargs="?", help=".ntx or .json document")
    parser.add_argument("--midi", metavar="FILE", help="write a MIDI file")
    parser.add_argument("--xml", metavar="FILE", help="write MusicXML")
    parser.add_argument("--validate", action="store_true",
                        help="validate only")
    parser.add_argument("--strict", action="store_true",
                        help="reject unknown members")
    parser.add_argument("--verify", action="store_true",
                        help="re-parse the emitted MusicXML (needs --xml)")
    parser.add_argument("--report", metavar="FILE",
                        help="write diagnostics as JSON")
    parser.add_argument("--self-test", action="store_true",
                        help="run the unit tests")
    parser.add_argument("--quiet", action="store_true")
    return parser


def run_self_test() -> int:
    import unittest
    package_dir = os.path.dirname(os.path.abspath(__file__))
    suite = unittest.defaultTestLoader.discover(
        os.path.join(package_dir, "tests"),
        pattern="test_*.py",
        top_level_dir=os.path.dirname(package_dir))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if not args.input:
        parser.print_usage(sys.stderr)
        print("error: an input file is required", file=sys.stderr)
        return 2

    try:
        raw = load(args.input)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        emit([Diag("E-000", str(exc))])
        return 2

    document = Document(raw, strict=args.strict)
    diags = list(document.reporter.items)

    if args.report:
        with open(args.report, "w", encoding="utf-8") as handle:
            json.dump([d.as_dict() for d in diags], handle,
                      ensure_ascii=False, indent=2)

    if document.reporter.errors:
        emit(diags)
        return 1

    if args.validate:
        if not args.quiet:
            emit(diags)
        return 0

    performance = Performance(document)

    if args.midi:
        write_midi(document, performance, args.midi)
    if args.xml:
        diags.extend(write_musicxml(document, performance, args.xml))
        if args.verify:
            diags.extend(verify_musicxml(document, performance, args.xml))
    elif args.verify:
        diags.append(Diag("W-001", "--verify has no effect without --xml",
                          "", "warning"))

    if not args.quiet:
        emit(diags)
    return 1 if any(d.severity == "error" for d in diags) else 0
