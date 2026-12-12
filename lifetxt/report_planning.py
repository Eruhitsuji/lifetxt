"""Bounded, date-aware planning section for periodic reports."""

from datetime import datetime, time, timedelta
import json

from .agenda import OPEN_STATUSES, item_time_matches
from .nextaction import PARKED_TAGS, blocked_map, next_action_items
from .timeutil import parse_date_or_datetime
from .timezone_policy import comparison_datetime, timezone_context


# (default, maximum) for section options shared with the config schema.
OPTIONS = {"horizon_days": (14, 90), "limit": (20, 100)}
GROUPS = {
    "appointments": "Events and reminders",
    "planned_work": "Scheduled work",
    "overdue": "Overdue deadlines",
    "due_today": "Deadlines on the planning date",
    "upcoming_deadlines": "Upcoming deadlines",
    "in_progress": "In progress",
    "blocked": "Blocked by dependencies",
    "parked": "Waiting, deferred or someday",
    "next_actions": "Next actions",
    "completed": "Completed in the report period",
}
WORK_KINDS = ("T", "D")
SUMMARY_DETAILS = (
    "project",
    "priority",
    "importance",
    "progress",
    "est",
    "elapsed",
    "loc",
    "attendee",
    "owner",
    "assignee",
)
APPOINTMENT_KEYS = frozenset(
    (
        "at",
        "on",
        "from",
        "to",
        "from/to",
        "moved_to",
        "notify_at",
        "notify_from",
        "notify_to",
        "notify_from/to",
    )
)
WORK_SCHEDULE_KEYS = frozenset(("at", "on", "do", "from", "to", "from/to", "moved_to"))


def _item_summary(item, context, blockers):
    row = {
        "title": item.title,
        "kind": item.kind,
        "status": item.status,
        "blocked": blockers.get(id(item), False),
    }
    ids = item.details.get(context.id_key)
    if ids:
        row["id"] = ids[0]
    for key in SUMMARY_DETAILS:
        values = item.details.get(key)
        if values:
            row[key] = list(values)
    return row


def _date_time(value):
    parsed = parse_date_or_datetime(value)
    return comparison_datetime(parsed) if parsed is not None else None


def _dated_values(item, key):
    for value in dict.fromkeys(item.details.get(key, ())):
        local = _date_time(value)
        if local is not None:
            yield local, value


def _match_row(summary, match):
    key = match["key"].removeprefix("repeat:")
    start, end = match["start"], match.get("end")
    if key == "on" or (
        key in ("do", "due")
        and end == start[:10] + "T23:59:59"
        and start == start[:10] + "T00:00"
    ):
        start = start[:10]
        end = end[:10] if end else None
    row = dict(summary, time_key=key, start=start)
    if end and end != start:
        row["end"] = end
    if "repeat" in match:
        row["recurring"] = True
    return row


def _add_deadline(dated, local, row, start, end):
    if local.date() < start:
        dated["overdue"].append((local, row))
    elif local.date() == start:
        dated["due_today"].append((local, row))
    elif local.date() <= end:
        dated["upcoming_deadlines"].append((local, row))


def _add_schedule(dated, item, summary, range_start, range_end):
    work = item.kind in WORK_KINDS
    schedule_keys = WORK_SCHEDULE_KEYS if work else APPOINTMENT_KEYS
    group = "planned_work" if work else "appointments"
    matches = item_time_matches(item, range_start, range_end)
    timed_days = {m["start"][:10] for m in matches if m["key"] == "at"}
    seen = set()
    recurring_deadlines = set()
    for match in matches:
        raw_key = match["key"]
        key = raw_key.removeprefix("repeat:")
        if key == "on" and match["start"][:10] in timed_days:
            continue
        identity = (key, match["start"], match.get("end"))
        if identity in seen:
            continue
        seen.add(identity)
        if key in schedule_keys:
            dated[group].append(
                (_date_time(match["start"]), _match_row(summary, match))
            )
        elif work and raw_key == "repeat:due":
            local = _date_time(match["start"])
            if local.date() >= range_start.date():
                recurring_deadlines.add(local)
                _add_deadline(
                    dated,
                    local,
                    _match_row(summary, match),
                    range_start.date(),
                    range_end.date(),
                )
    return recurring_deadlines


def build_planning_section(context, options):
    horizon = options.get("horizon_days", OPTIONS["horizon_days"][0])
    limit = options.get("limit", OPTIONS["limit"][0])
    start = context.reference_date
    end = start + timedelta(days=min(horizon - 1, (start.max - start).days))
    range_start = datetime.combine(start, time.min)
    range_end = datetime.combine(end, time.max)
    dated = {
        name: []
        for name in (
            "appointments",
            "planned_work",
            "overdue",
            "due_today",
            "upcoming_deadlines",
            "completed",
        )
    }
    rows = {name: [] for name in GROUPS}
    blockers = blocked_map(context.dependency_items, key=context.id_key)
    active_work = []

    with timezone_context(context.timezone_name):
        for item in context.items:
            work = item.kind in WORK_KINDS
            if not work and item.kind not in ("E", "R"):
                continue
            summary = _item_summary(item, context, blockers)
            if work and item.status == "[x]":
                for local, value in _dated_values(item, "done"):
                    if context.period_start <= local.date() <= context.period_end:
                        dated["completed"].append(
                            (local, dict(summary, time_key="done", start=value))
                        )
                continue
            if item.status not in OPEN_STATUSES:
                continue
            recurring_deadlines = _add_schedule(
                dated, item, summary, range_start, range_end
            )
            if not work:
                continue
            active_work.append(item)
            for local, value in _dated_values(item, "due"):
                if local in recurring_deadlines or (
                    local.date() < start and item.details.get("repeat")
                ):
                    continue
                _add_deadline(
                    dated,
                    local,
                    dict(summary, time_key="due", start=value),
                    start,
                    end,
                )
            if item.status == "[/]":
                rows["in_progress"].append(summary)
            if summary["blocked"]:
                rows["blocked"].append(summary)
            tags = {str(tag).lstrip("#").lower() for tag in item.details.get("tag", ())}
            if item.status in ("[?]", "[>]") or tags.intersection(PARKED_TAGS):
                rows["parked"].append(summary)

    for group, matches in dated.items():
        matches.sort(key=lambda entry: entry[0], reverse=group == "completed")
        rows[group] = [row for _, row in matches]
    rows["next_actions"] = [
        _item_summary(item, context, blockers)
        for item in next_action_items(
            active_work, key=context.id_key, blockers=blockers
        )
    ]
    return {
        "reference_date": start.isoformat(),
        "through": end.isoformat(),
        "timezone": context.timezone_name,
        "completed_from": context.period_start.isoformat(),
        "completed_through": context.period_end.isoformat(),
        "counts": {group: len(values) for group, values in rows.items()},
        "groups": {group: values[:limit] for group, values in rows.items()},
    }


def _text(value):
    return json.dumps(value, ensure_ascii=False)


def render_planning_markdown(data):
    lines = [
        "- Planning dates: %s through %s (%s, inclusive)"
        % (data["reference_date"], data["through"], data["timezone"]),
        "- Completions: %s through %s (inclusive)"
        % (data["completed_from"], data["completed_through"]),
    ]
    for group, heading in GROUPS.items():
        total = data["counts"][group]
        rows = data["groups"][group]
        lines.extend(("", "### %s (%d)" % (heading, total)))
        if not rows:
            lines.append("- None.")
        for row in rows:
            parts = ["%s %s %s" % (row["kind"], row["status"], _text(row["title"]))]
            if "start" in row:
                when = row["start"]
                if row.get("end"):
                    when += " through " + row["end"]
                parts.append("%s: %s" % (row["time_key"], when))
            if row.get("recurring"):
                parts.append("recurring")
            if row["blocked"]:
                parts.append("blocked")
            for key in ("id", *SUMMARY_DETAILS):
                if key in row:
                    parts.append("%s: %s" % (key, _text(row[key])))
            lines.append("- " + " | ".join(parts))
        if total > len(rows):
            lines.append("- %d more omitted." % (total - len(rows)))
    return lines
