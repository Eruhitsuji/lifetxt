"""Validated configuration and URL options for the lightweight display."""

from __future__ import unicode_literals


DISPLAY_ELEMENTS = (
    "title",
    "clock",
    "date",
    "next_event",
    "statuses",
    "tasks",
    "updated",
)
DEFAULT_ELEMENTS = list(DISPLAY_ELEMENTS)
DEFAULT_SETTINGS = {
    "title": "",
    "elements": DEFAULT_ELEMENTS,
    "refresh_seconds": 300,
    "task_limit": 5,
    "horizon_days": 7,
    "scroll_mode": "auto",
}
MAX_TITLE_LENGTH = 80


def _bounded_integer(value, name, low, high):
    if isinstance(value, bool):
        raise ValueError("%s must be an integer from %s to %s." % (name, low, high))
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("%s must be an integer from %s to %s." % (name, low, high))
    if str(number) != str(value).strip() or not low <= number <= high:
        raise ValueError("%s must be an integer from %s to %s." % (name, low, high))
    return number


def _elements(value):
    if not isinstance(value, (list, tuple)):
        raise ValueError("display elements must be a list.")
    result = []
    for element in value:
        if not isinstance(element, str) or element not in DISPLAY_ELEMENTS:
            raise ValueError("unknown display element.")
        if element not in result:
            result.append(element)
    return result


def resolve_display_settings(config, params=None):
    """Resolve web.display defaults, then bounded request-only URL overrides."""
    config = config if isinstance(config, dict) else {}
    web = config.get("web") if isinstance(config.get("web"), dict) else {}
    configured = web.get("display") if isinstance(web.get("display"), dict) else {}
    result = dict(DEFAULT_SETTINGS)
    result["elements"] = list(DEFAULT_ELEMENTS)

    if "title" in configured:
        title = configured["title"]
        if not isinstance(title, str) or len(title) > MAX_TITLE_LENGTH:
            raise ValueError("web.display.title must be text of at most 80 characters.")
        result["title"] = title
    if "elements" in configured:
        result["elements"] = _elements(configured["elements"])
    for key, low, high in (
        ("refresh_seconds", 30, 86400),
        ("task_limit", 1, 8),
        ("horizon_days", 1, 14),
    ):
        if key in configured:
            result[key] = _bounded_integer(configured[key], key, low, high)
    if "scroll_mode" in configured:
        if configured["scroll_mode"] not in ("auto", "fit"):
            raise ValueError("scroll_mode must be auto or fit.")
        result["scroll_mode"] = configured["scroll_mode"]

    if params is None:
        return result

    if "show" in params:
        raw = params.get("show", "")
        result["elements"] = _elements(
            [] if raw == "" else [item.strip() for item in raw.split(",")]
        )
    if "title" in params:
        title = params.get("title", "")
        if len(title) > MAX_TITLE_LENGTH:
            raise ValueError("title must be at most 80 characters.")
        result["title"] = title
    for query_key, setting_key, low, high in (
        ("refresh", "refresh_seconds", 30, 86400),
        ("limit", "task_limit", 1, 8),
        ("horizon", "horizon_days", 1, 14),
    ):
        if query_key in params:
            result[setting_key] = _bounded_integer(
                params.get(query_key), query_key, low, high
            )
    if "scroll" in params:
        scroll_mode = params.get("scroll", "")
        if scroll_mode not in ("auto", "fit"):
            raise ValueError("scroll must be auto or fit.")
        result["scroll_mode"] = scroll_mode
    return result


def invalid_display_paths(config):
    """Return the display config path when a configured value is invalid."""
    if not isinstance(config, dict):
        return []
    web = config.get("web")
    if web is not None and not isinstance(web, dict):
        return ["web"]
    if isinstance(web, dict) and "display" in web and not isinstance(
        web["display"], dict
    ):
        return ["web.display"]
    try:
        resolve_display_settings(config)
    except (TypeError, ValueError, OverflowError):
        return ["web.display"]
    return []
