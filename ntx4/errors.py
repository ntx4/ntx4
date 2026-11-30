"""Diagnostics and the exception raised while parsing a single measure."""

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class Diag:
    code: str
    message: str
    path: str = ""
    severity: str = "error"

    def as_dict(self) -> Dict[str, Any]:
        return {"code": self.code, "path": self.path,
                "severity": self.severity, "message": self.message}


class Reporter:
    """Collects diagnostics; never raises."""

    def __init__(self) -> None:
        self.items: List[Diag] = []

    def error(self, code: str, message: str, path: str = "") -> None:
        self.items.append(Diag(code, message, path, "error"))

    def warn(self, code: str, message: str, path: str = "") -> None:
        self.items.append(Diag(code, message, path, "warning"))

    def extend(self, diags) -> None:
        self.items.extend(diags)

    @property
    def errors(self) -> List[Diag]:
        return [d for d in self.items if d.severity == "error"]

    def __bool__(self) -> bool:
        return bool(self.errors)


class ParseError(Exception):
    """A recoverable, localised error inside one measure."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message
