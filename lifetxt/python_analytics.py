"""Supported, in-memory Python analytics adapters over existing Core services.

The caller supplies items explicitly. Date policy is scoped to each call; this
module never discovers a workspace, loads an inbox, or delivers a report.
"""

from datetime import date as Date, datetime

from .timeutil import offset_comparison_pair, parse_date, parse_iso_datetime
from .timezone_policy import (
    clock_context,
    interpret_datetime,
    now,
    resolve_timezone_name,
    timezone_context,
)

_GROUPS = ("daily", "weekly", "monthly")


def calendar_date(value):
    """Parse a date object or canonical YYYY-MM-DD string; no time guessing."""
    if isinstance(value, Date) and not isinstance(value, datetime):
        return value
    parsed = parse_date(value)
    if parsed is None:
        raise ValueError("Expected a date or YYYY-MM-DD.")
    return parsed


def _date_range(start, end):
    first, last = calendar_date(start), calendar_date(end)
    if last < first:
        raise ValueError("End date must not be earlier than start date.")
    # Bucketing creates one entry per day, so deliberately bound accidental
    # multi-millennium requests (not the data set or number of items).
    if (last - first).days >= 3660 or last == Date.max:
        raise ValueError(
            "Analytics date range must be at most 3660 days and end before 9999-12-31."
        )
    return first, last


def _group(group):
    if group not in _GROUPS:
        raise ValueError("Group must be daily, weekly, or monthly.")
    return group


def _zone(timezone):
    return resolve_timezone_name(cli_timezone=timezone)


def _instant(value):
    if value is None:
        return now()
    parsed = parse_iso_datetime(value)
    if parsed is None or parse_date(value) is not None:
        raise ValueError("Expected a datetime or ISO datetime string.")
    return interpret_datetime(parsed)


def _agenda_boundary(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Date):
        return value.isoformat()
    if parse_date(value) is not None:
        return value
    parsed = parse_iso_datetime(value)
    if parsed is not None:
        return parsed.isoformat()
    raise ValueError(
        "Agenda boundary must be a date or datetime (ISO string or Python object)."
    )


def get_agenda(items, start, end, *, timezone=None, open_only=False):
    """Shared agenda rows including recurring matches, with explicit bounds.

    Date ends include the whole date; datetime ends are exclusive, like CLI.
    """
    from .agenda import agenda_records, filter_agenda_records, parse_agenda_range

    with timezone_context(_zone(timezone)):
        start_text, end_text = _agenda_boundary(start), _agenda_boundary(end)
        # Parse the individual boundaries with the authoritative date-end
        # expansion; compare using its recurrence-aware instant policy rather
        # than a raw mixed-offset Python comparison in the host timezone.
        first, _ = parse_agenda_range(start_text, start_text)
        _, last = parse_agenda_range(end_text, end_text)
        if parse_date(start_text) is None:
            interpret_datetime(first)
        if parse_date(end_text) is None:
            interpret_datetime(last)
        lower, upper = offset_comparison_pair(first, last)
        if upper <= lower:
            raise ValueError("Agenda end must be later than start.")
        rows = agenda_records(list(items), first, last)
        return filter_agenda_records(rows, open_only=open_only)


def get_next_actions(items, *, limit=None, project=None, assignee=None):
    """Return shared actionable Core Items, resolving dependencies before filtering."""
    from .nextaction import next_action_items

    if limit is not None and (type(limit) is not int or limit < 1):
        raise ValueError("limit must be a positive integer or None.")
    return next_action_items(
        list(items), limit=limit, project=project, assignee=assignee
    )


def get_stats(items, start, end, *, group="daily"):
    """Return the shared CLI stats model for inclusive authored calendar dates."""
    from .stats import build_stats

    first, last = _date_range(start, end)
    return build_stats(list(items), first, last, _group(group))


def get_habit_stats(items, start, end, *, group="daily"):
    """Return the same per-habit streak and activity rows used by CLI stats."""
    from .stats import habit_stats, make_buckets

    first, last = _date_range(start, end)
    return habit_stats(
        [item for item in items if item.kind == "H"],
        first,
        last,
        make_buckets(first, last, _group(group)),
    )


def get_review(items, start, end, *, project=None, reference_date=None, timezone=None):
    """Return the existing review model (its historical aggregation semantics)."""
    from .review import build_review

    first, last = _date_range(start, end)
    with timezone_context(_zone(timezone)):
        reference = (
            now().date() if reference_date is None else calendar_date(reference_date)
        )
        return build_review(list(items), first, last, project=project, today=reference)


def get_priority_matrix(
    items,
    *,
    reference_time=None,
    timezone=None,
    quadrant=None,
    include_priority=False,
    include_horizon=False,
):
    """Return the shared importance/urgency groups at one reference instant."""
    from .priority_matrix import matrix_rows

    with timezone_context(_zone(timezone)):
        return matrix_rows(
            list(items),
            _instant(reference_time),
            quadrant=quadrant,
            include_priority=include_priority,
            include_horizon=include_horizon,
        )


# Report v2 contains providers that load configured inbox storage. Only these
# explicitly reviewed, in-memory sections may run through the Python facade.
_REPORT_OPTIONS = {
    "review": {"project"},
    "stats": {"group"},
    "agenda": {"range"},
    "project-health": {"include_archived"},
    "next-actions": {"limit"},
    "health": {"since_days", "lookahead_days", "ignore_codes", "kinds"},
    "priority-matrix": {"detail"},
    "planning": {"horizon_days", "limit"},
    "recent": {"lookback_days", "limit", "include_notes"},
}


def _report_sections(sections, audience):
    from .report_v2 import ReportError, validate_sections

    if sections is None:
        sections = [
            {"type": section}
            for section in (
                ("stats",)
                if audience == "external"
                else ("review", "stats", "agenda", "next-actions")
            )
        ]
    validated = validate_sections(sections, audience=audience)
    for entry in validated:
        section = entry["type"]
        if section not in _REPORT_OPTIONS:
            raise ReportError(
                "Section %r is not available for in-memory reports." % section
            )
        if set(entry) - {"type", "title"} - _REPORT_OPTIONS[section]:
            raise ReportError("Unknown option in section %r." % section)
        if "title" in entry and not isinstance(entry["title"], str):
            raise ReportError("Section title must be a string.")
        if "project" in entry and not isinstance(entry["project"], str):
            raise ReportError("Section project must be a string.")
        if "group" in entry and entry["group"] not in _GROUPS:
            raise ReportError("Invalid stats group.")
        if "range" in entry and entry["range"] not in (
            "period",
            "next-period",
            "previous-period",
        ):
            raise ReportError("Invalid agenda range.")
        if "include_archived" in entry and type(entry["include_archived"]) is not bool:
            raise ReportError("include_archived must be a boolean.")
        if (
            section == "next-actions"
            and "limit" in entry
            and (type(entry["limit"]) is not int or entry["limit"] < 1)
        ):
            raise ReportError("Next-actions limit must be a positive integer.")
        if section == "health":
            for key in ("since_days", "lookahead_days"):
                if key in entry and (
                    type(entry[key]) is not int or not 0 <= entry[key] <= 3660
                ):
                    raise ReportError("%s must be an integer from 0 to 3660." % key)
            for key in ("ignore_codes", "kinds"):
                if key in entry and not (
                    isinstance(entry[key], list)
                    and all(isinstance(value, str) for value in entry[key])
                ):
                    raise ReportError("%s must be an array of strings." % key)
    return validated


def build_report(
    items,
    *,
    period="weekly",
    anchor_date=None,
    sections=None,
    timezone=None,
    generated_at=None,
    compare=None,
    scope=None,
    name="python-report",
    title=None,
    audience="private",
):
    """Compose a deterministic in-memory Report v2 model; never send or write it."""
    from .report_v2 import (
        AUDIENCES,
        COMPARE_MODES,
        PERIODS,
        ReportContext,
        ReportError,
        apply_scope,
        build_report_model,
        previous_period,
        resolve_period,
        validate_scope,
    )

    if period not in PERIODS:
        raise ReportError("Period must be daily, weekly, or monthly.")
    if audience not in AUDIENCES:
        raise ReportError("Audience must be private or external.")
    if compare is not None and compare not in COMPARE_MODES:
        raise ReportError("Comparison must be previous or None.")
    if (
        not isinstance(name, str)
        or not name.strip()
        or (title is not None and not isinstance(title, str))
    ):
        raise ReportError("Report name must be nonempty and title must be a string.")
    validated = _report_sections(sections, audience)
    safe_scope = validate_scope(scope)
    for value in safe_scope.values():
        if isinstance(value, list) and not all(isinstance(v, str) for v in value):
            raise ReportError("Scope arrays must contain strings.")

    zone = _zone(timezone)
    with timezone_context(zone):
        generated = _instant(generated_at)
        day = generated.date() if anchor_date is None else calendar_date(anchor_date)
        first, last = resolve_period(period, day)
        profile = {
            "period": period,
            "sections": validated,
            "audience": audience,
            "title": title,
            "compare": compare,
        }
        all_items = list(items)
        context = ReportContext(
            apply_scope(all_items, safe_scope),
            {},
            day,
            period,
            first,
            last,
            zone,
            reference_time=generated,
            dependency_items=all_items,
        )
        previous = None
        if compare == "previous":
            previous = context.with_period(*previous_period(period, first, last))
        with clock_context(generated):
            return build_report_model(name, profile, context, generated, previous)


def render_report(model, output_format="markdown"):
    """Render an existing Report v2 model as Markdown, JSON, or HTML text."""
    from .report_v2 import render_model

    return render_model(model, output_format)
