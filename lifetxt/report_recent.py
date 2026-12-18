"""Bounded "what changed recently" section for periodic reports.

The planning section looks forward.  This section looks back over a lookback
window so a reader (human or generative AI) can see recent movement:
completions, new and updated records, native history events, recent notes and
journal entries, and open work that has gone quiet.
"""

from datetime import timedelta
import re

from .agenda import OPEN_STATUSES
from .native_timeline import MAX_LIMIT, _is_history
from .report_planning import (
    WORK_KINDS,
    _date_time,
    _dated_values,
    _item_summary,
    _text,
)
from .nextaction import blocked_map
from .timezone_policy import date_boundaries, timezone_context
from .workspace_timeline import workspace_timeline

# (default, maximum) for section options shared with the config schema.
OPTIONS = {"lookback_days": (7, 90), "limit": (20, 100)}
BOOLEAN_OPTIONS = ("include_notes",)
GROUPS = {
    "completed": "Completed",
    "habit_records": "Habit records",
    "created": "Created",
    "updated": "Updated",
    "events": "History events",
    "notes": "Notes and journal entries",
    "stalled": "In progress without recent activity",
}
NOTE_KINDS = ("N", "J")
EXCERPT_LENGTH = 200
PAYLOAD_KEYS = 6
PAYLOAD_VALUE_LENGTH = 80


def _excerpt(item):
    text = " ".join(str(value) for value in item.details.get("body", ()))
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > EXCERPT_LENGTH:
        text = text[: EXCERPT_LENGTH - 1].rstrip() + "…"
    return text


def _payload(value):
    if not isinstance(value, dict):
        return {}
    result = {}
    for key, entry in value.items():
        if len(result) >= PAYLOAD_KEYS:
            break
        if isinstance(entry, (str, int, float)) and not isinstance(entry, bool):
            result[str(key)] = str(entry)[:PAYLOAD_VALUE_LENGTH]
    return result


def _in_window(local, start, end):
    return start <= local.date() <= end


def _last_activity(item):
    days = []
    for key in ("created", "updated", "done"):
        days.extend(local.date() for local, _ in _dated_values(item, key))
    return max(days) if days else None


def _event_rows(context, since_day, until_day, limit):
    with timezone_context(context.timezone_name):
        since = date_boundaries(since_day, context.timezone_name)[0].isoformat()
        until = date_boundaries(until_day, context.timezone_name)[1].isoformat()
    result = workspace_timeline(
        context.items,
        id_key=context.id_key,
        limit=min(MAX_LIMIT, max(limit, 1) * 5),
        since=since,
        until=until,
    )
    rows = []
    for row in result.get("events", []):
        target = row.get("target")
        rows.append(
            {
                "at": row.get("at"),
                "event": row.get("event"),
                "target_id": row.get("target_id"),
                "title": target.get("title") if isinstance(target, dict) else None,
                "payload": _payload(row.get("payload")),
            }
        )
    rows.sort(key=lambda row: str(row["at"] or ""), reverse=True)
    return rows, result.get("bounds", {}), result.get("complete", False)


def build_recent_section(context, options):
    lookback = options.get("lookback_days", OPTIONS["lookback_days"][0])
    limit = options.get("limit", OPTIONS["limit"][0])
    include_notes = options.get("include_notes", True)
    end = context.period_end
    start = end - timedelta(days=lookback - 1)
    blockers = blocked_map(context.dependency_items, key=context.id_key)

    events, _bounds, history_complete = _event_rows(context, start, end, limit)
    event_target_ids = {row["target_id"] for row in events if row["target_id"]}
    rows = {name: [] for name in GROUPS}
    dated = {name: [] for name in GROUPS}
    seen_recent = set()
    undated_open = 0

    with timezone_context(context.timezone_name):
        for item in context.items:
            if _is_history(item):
                continue
            summary = _item_summary(item, context, blockers)
            item_ids = item.details.get(context.id_key) or ()
            has_event = any(str(value) in event_target_ids for value in item_ids)
            work = item.kind in WORK_KINDS
            in_window = False

            if work and item.status == "[x]":
                for local, value in _dated_values(item, "done"):
                    if _in_window(local, start, end):
                        dated["completed"].append(
                            (local, dict(summary, time_key="done", at=value))
                        )
                        in_window = True
            elif item.kind == "H":
                days = sorted(
                    {
                        local.date().isoformat()
                        for local, _ in _dated_values(item, "done")
                        if _in_window(local, start, end)
                    }
                )
                if days:
                    in_window = True
                    entry = dict(summary, days=days, count=len(days))
                    dated["habit_records"].append((_date_time(days[-1]), entry))

            for key, group in (("created", "created"), ("updated", "updated")):
                for local, value in _dated_values(item, key):
                    if not _in_window(local, start, end):
                        continue
                    in_window = True
                    if group == "updated" and id(item) in seen_recent:
                        break
                    if group == "created":
                        seen_recent.add(id(item))
                    if item.kind in NOTE_KINDS:
                        break
                    dated[group].append((local, dict(summary, time_key=key, at=value)))
                    break

            if include_notes and item.kind in NOTE_KINDS:
                for key in ("on", "created", "updated"):
                    hit = next(
                        (
                            (local, value)
                            for local, value in _dated_values(item, key)
                            if _in_window(local, start, end)
                        ),
                        None,
                    )
                    if hit:
                        in_window = True
                        row = dict(summary, time_key=key, at=hit[1])
                        excerpt = _excerpt(item)
                        if excerpt:
                            row["excerpt"] = excerpt
                        for extra in ("mood", "tag"):
                            if item.details.get(extra):
                                row[extra] = list(item.details[extra])
                        dated["notes"].append((hit[0], row))
                        break

            if work and item.status == "[/]":
                activity = _last_activity(item)
                if not in_window and not has_event:
                    rows["stalled"].append(
                        dict(
                            summary,
                            last_activity=activity.isoformat() if activity else None,
                        )
                    )
            if (
                work
                and item.status in OPEN_STATUSES
                and not any(item.details.get(key) for key in ("created", "updated"))
                and not has_event
            ):
                undated_open += 1

    for group, entries in dated.items():
        if group in ("stalled", "events"):
            continue
        entries.sort(key=lambda entry: entry[0], reverse=True)
        rows[group] = [row for _, row in entries]
    rows["events"] = events
    rows["stalled"].sort(key=lambda row: row["last_activity"] or "")

    limitations = []
    if undated_open:
        limitations.append(
            "%d open task(s) have no created/updated date or history event, so "
            "their recent activity cannot be placed in the window." % undated_open
        )
    if not history_complete:
        limitations.append(
            "Native history is absent or incomplete for some items; history "
            "events list only recorded changes."
        )
    return {
        "window_start": start.isoformat(),
        "window_end": end.isoformat(),
        "lookback_days": lookback,
        "timezone": context.timezone_name,
        "counts": {group: len(values) for group, values in rows.items()},
        "groups": {group: values[:limit] for group, values in rows.items()},
        "limitations": limitations,
    }


def render_recent_markdown(data):
    lines = [
        "- Recent window: %s through %s (%s, inclusive, %d days)"
        % (
            data["window_start"],
            data["window_end"],
            data["timezone"],
            data["lookback_days"],
        )
    ]
    for group, heading in GROUPS.items():
        total = data["counts"][group]
        rows = data["groups"][group]
        lines.extend(("", "### %s (%d)" % (heading, total)))
        if not rows:
            lines.append("- None.")
        for row in rows:
            if group == "events":
                parts = [
                    "%s" % row["at"],
                    "%s" % row["event"],
                    _text(row["title"] or row["target_id"]),
                ]
                if row["target_id"]:
                    parts.append("id: %s" % _text(row["target_id"]))
                for key, value in row["payload"].items():
                    parts.append("%s: %s" % (key, _text(value)))
                lines.append("- " + " | ".join(parts))
                continue
            parts = ["%s %s %s" % (row["kind"], row["status"], _text(row["title"]))]
            if group == "habit_records":
                parts.append(
                    "done %d time(s): %s" % (row["count"], ", ".join(row["days"]))
                )
            elif group == "stalled":
                parts.append("last activity: %s" % (row["last_activity"] or "unknown"))
            elif "at" in row:
                parts.append("%s: %s" % (row["time_key"], row["at"]))
            for key in ("id", "project", "priority", "progress", "mood", "tag"):
                if key in row:
                    parts.append("%s: %s" % (key, _text(row[key])))
            lines.append("- " + " | ".join(parts))
            if row.get("excerpt"):
                lines.append("  > " + row["excerpt"])
        if total > len(rows):
            lines.append("- %d more omitted." % (total - len(rows)))
    for note in data["limitations"]:
        lines.extend(("", "- Note: " + note))
    return lines
