"""Small, side-effect-free public Core import surface."""

__version__ = "1.0.5.6"

from .model import Diagnostic, Item
from .parser import ParseResult, parse_line, parse_text
from .serializer import item_to_line, items_to_json, items_to_jsonl


def bootstrap_legacy_surfaces():
    """Install the historical CLI/Web/Remote compatibility surface once."""
    from ._legacy_bootstrap import bootstrap

    bootstrap()


# Explicit supported exports remain lazy so import lifetxt stays lightweight.
_PUBLIC_LAZY = {
    "check_text": "core",
    "run_query": "core",
    "conversion_capabilities": "conversion",
    "convert_text": "conversion",
    "ConversionResult": "conversion",
    "ConversionError": "conversion",
    "get_agenda": "python_analytics",
    "get_next_actions": "python_analytics",
    "get_stats": "python_analytics",
    "get_habit_stats": "python_analytics",
    "get_review": "python_analytics",
    "get_priority_matrix": "python_analytics",
    "build_report": "python_analytics",
    "render_report": "python_analytics",
    "ReportError": "report_v2",
    "LifeWorkspace": "python_workspace",
    "WorkspaceError": "python_workspace",
    "RemoteClient": "python_remote",
    "RemoteError": "python_remote",
    "LifeFile": "python_api",
    "LifeFileError": "python_api",
    "QueryError": "python_api",
    "MutationError": "mutation",
    "MutationConflict": "mutation",
    "LockTimeout": "mutation",
}


def __getattr__(name):
    """Retain lazy access to legacy package attributes without eager imports."""
    if name in _PUBLIC_LAZY:
        from importlib import import_module

        value = getattr(import_module("." + _PUBLIC_LAZY[name], __name__), name)
        globals()[name] = value
        return value
    if name.startswith("_"):
        raise AttributeError(name)
    bootstrap_legacy_surfaces()
    try:
        return globals()[name]
    except KeyError as error:
        raise AttributeError(name) from error


def __dir__():
    return sorted(set(globals()) | set(_PUBLIC_LAZY))


__all__ = [
    "Diagnostic",
    "Item",
    "item_to_line",
    "items_to_json",
    "items_to_jsonl",
    "ParseResult",
    "parse_line",
    "parse_text",
    "bootstrap_legacy_surfaces",
    *_PUBLIC_LAZY,
]
