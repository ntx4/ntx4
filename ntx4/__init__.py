"""NTX 4.0 reference implementation."""

from .document import Document
from .errors import Diag, Reporter
from .performance import Performance

__version__ = "4.0.0"
__all__ = ["Document", "Diag", "Performance", "Reporter", "__version__"]
