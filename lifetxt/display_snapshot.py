"""Small, read-only data projection for always-on display clients."""

from __future__ import unicode_literals

import hashlib
import json

from .agenda import agenda_records
from .command_center import OPEN_STATUSES
from .nextaction import next_action_items
from .presence import active_status_items
from .timezone_policy import comparison_datetime, date_boundaries
from .timeutil import parse_date_or_datetime


MAX_TASKS = 8
MAX_STATUS_ROWS = 4
MAX_DISPLAY_TEXT = 160


def _text(value, maximum=MAX_DISPLAY_TEXT):
    """Return bounded, single-line display text without changing source data."""
    value = " ".join(str(value or "").split())
    return value[:maximum]


def _next_event(items, evaluated_at, timezone_name, horizon_days):
    import datetime

    today = evaluated_at.date()
    start, _ = date_boundaries(today, timezone_name)
    end, _ = date_boundaries(
        today + datetime.timedelta(days=horizon_days), timezone_name
    )
    for record in agenda_records(items, start, end):
        if record.get("type") not in ("E", "R"):
            continue
        if record.get("status") not in OPEN_STATUSES:
            continue
        start_value = record.get("occurrence_start")
        parsed = parse_date_or_datetime(start_value) if start_value else None
        if parsed is None:
            continue
        if isinstance(parsed, datetime.datetime):
            if comparison_datetime(parsed, timezone_name) < comparison_datetime(
                evaluated_at, timezone_name
            ):
                continue
        elif parsed < today:
            continue
        return {
            "title": _text(record.get("title")),
            "kind": record.get("type"),
            "when": _text(record.get("when")),
            "start": _text(start_value, 40),
            "end": _text(record.get("occurrence_end"), 40) or None,
        }
    return None


def build_display_snapshot(
    items,
    config,
    evaluated_at,
    timezone_name,
    horizon_days=7,
    task_limit=5,
    scope=None,
):
    """Build the intentionally small v1 display representation.

    The revision identifies the displayed data, not the evaluation timestamp.
    A client can therefore avoid re-rendering unchanged content while still
    receiving a fresh timestamp on each successful poll.
    """
    task_limit = max(1, min(int(task_limit), MAX_TASKS))
    horizon_days = max(1, min(int(horizon_days), 14))
    tasks = []
    for item in next_action_items(items, limit=task_limit):
        due = item.details.get("due") or []
        tasks.append(
            {
                "title": _text(item.title),
                "status": item.status,
                "due": _text(due[0], 40) if due else None,
            }
        )
    statuses = []
    for item in active_status_items(items):
        details = item.details
        person = (details.get("person") or ["self"])[0]
        state = (details.get("state") or [item.title])[0]
        since = (details.get("from") or [None])[0]
        statuses.append(
            {
                "person": _text(person, 60),
                "state": _text(state),
                "since": _text(since, 40) or None,
            }
        )
        if len(statuses) >= MAX_STATUS_ROWS:
            break

    data = {
        "version": 1,
        "date": evaluated_at.date().isoformat(),
        "timezone": str(timezone_name),
        "evaluated_at": evaluated_at.isoformat(timespec="seconds"),
        "next_event": _next_event(items, evaluated_at, timezone_name, horizon_days),
        "tasks": tasks,
        "statuses": statuses,
        "scope": scope,
    }
    stable = {key: value for key, value in data.items() if key != "evaluated_at"}
    encoded = json.dumps(
        stable, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    data["revision"] = (
        "display-v1-" + hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    )
    return data
