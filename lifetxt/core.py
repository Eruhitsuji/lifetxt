"""Platform-neutral authoritative Core imports for embedding consumers."""

from .conversion import conversion_capabilities, convert_text
from .parser import parse_line, parse_text
from .priority_matrix import classify_item
from .query import run_query
from .quick_input import resolve_quick_input


def check_text(text, **options):
    """Return authoritative parser/semantic diagnostics for supplied text."""
    return parse_text(text, **options)[1]


__all__ = [
    "check_text",
    "classify_item",
    "conversion_capabilities",
    "convert_text",
    "parse_line",
    "parse_text",
    "resolve_quick_input",
    "run_query",
]
