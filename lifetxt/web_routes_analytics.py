"""Read-only analytics routes registered by :mod:`lifetxt.webapp`.

FastAPI is imported inside :func:`register_analytics_routes` so importing the
module does not change the dependency-free core import policy.
"""

from datetime import timedelta

from .stats import (
    MOOD_VALUES,
    item_completion_dates,
    item_date_value,
    item_in_date_range,
)
from .stats import make_buckets, project_stats, stats_range, streak_days
from .stats import task_bucket_stats
from .timezone_policy import resolve_timezone_name


def register_analytics_routes(app, read_life_inputs, elapsed_to_minutes):
    """Attach chart and summary routes to ``app`` without changing contracts."""
    from fastapi import Query

    def read_period(start, end):
        config = app.state.config
        items, _diags = read_life_inputs(app.state.paths, config)
        timezone_name = resolve_timezone_name(config)
        first, last = stats_range(start, end, timezone_name=timezone_name)
        return items, first, last, timezone_name

    @app.get("/api/chart/tasks")
    def chart_tasks(
        start=Query(None, alias="from"),
        end=Query(None, alias="to"),
        group="daily",
        project=None,
    ):
        items, s, e, timezone_name = read_period(start, end)
        tasks = [item for item in items if item.kind == "T"]
        if project:
            tasks = [
                item for item in tasks if project in item.details.get("project", [])
            ]
        bucket_stats = task_bucket_stats(
            tasks, make_buckets(s, e, group), timezone_name=timezone_name
        )
        labels = [
            b["from"] if b["from"] == b["to"] else "%s/%s" % (b["from"], b["to"])
            for b in bucket_stats
        ]
        return {
            "labels": labels,
            "datasets": [
                {"label": "done", "data": [b["done"] for b in bucket_stats]},
                {"label": "total", "data": [b["total"] for b in bucket_stats]},
                {"label": "overdue", "data": [b["overdue"] for b in bucket_stats]},
            ],
            "range": {"from": s.isoformat(), "to": e.isoformat(), "group": group},
        }

    @app.get("/api/chart/habits")
    def chart_habits(
        start=Query(None, alias="from"), end=Query(None, alias="to"), group="daily"
    ):
        items, s, e, timezone_name = read_period(start, end)
        habit_items = [item for item in items if item.kind == "H"]
        buckets = make_buckets(s, e, group)
        labels = [
            b[0].isoformat()
            if b[0] == b[1]
            else "%s/%s" % (b[0].isoformat(), b[1].isoformat())
            for b in buckets
        ]
        datasets = []
        for habit in habit_items:
            dates = item_completion_dates(habit, timezone_name=timezone_name)
            data = []
            for bucket_start, bucket_end in buckets:
                count = sum(
                    1
                    for offset in range((bucket_end - bucket_start).days + 1)
                    if bucket_start + timedelta(days=offset) in dates
                )
                data.append(count)
            bucket_size = (
                max(1, (buckets[0][1] - buckets[0][0]).days + 1) if buckets else 1
            )
            datasets.append(
                {
                    "label": habit.title,
                    "streak": streak_days(dates, e),
                    "data": data,
                    "bucket_size": bucket_size,
                }
            )
        datasets.sort(key=lambda data: (-data["streak"], data["label"]))
        return {
            "labels": labels,
            "datasets": datasets,
            "range": {"from": s.isoformat(), "to": e.isoformat(), "group": group},
        }

    @app.get("/api/chart/mood")
    def chart_mood(
        start=Query(None, alias="from"), end=Query(None, alias="to"), group="daily"
    ):
        items, s, e, timezone_name = read_period(start, end)
        journals = [
            (item, item_date_value(item, timezone_name=timezone_name))
            for item in items
            if item.kind == "J"
        ]
        buckets = make_buckets(s, e, group)
        labels = [
            b[0].isoformat()
            if b[0] == b[1]
            else "%s/%s" % (b[0].isoformat(), b[1].isoformat())
            for b in buckets
        ]
        counts = {}
        data = []
        for bucket_start, bucket_end in buckets:
            bucket_values = []
            for item, item_date in journals:
                if (
                    item_date is None
                    or item_date < bucket_start
                    or item_date > bucket_end
                ):
                    continue
                mood_val = (
                    item.details.get("mood", [""])[0].lower()
                    if item.details.get("mood")
                    else ""
                )
                if mood_val:
                    counts[mood_val] = counts.get(mood_val, 0) + 1
                if mood_val in MOOD_VALUES:
                    bucket_values.append(MOOD_VALUES[mood_val])
            data.append(
                round(sum(bucket_values) / len(bucket_values), 2)
                if bucket_values
                else None
            )
        return {
            "labels": labels,
            "datasets": [{"label": "mood", "data": data}],
            "mood_scale": MOOD_VALUES,
            "counts": counts,
            "range": {"from": s.isoformat(), "to": e.isoformat(), "group": group},
        }

    @app.get("/api/chart/elapsed")
    def chart_elapsed(
        start=Query(None, alias="from"),
        end=Query(None, alias="to"),
        project=None,
        group=None,
    ):
        items, s, e, timezone_name = read_period(start, end)
        # A task timer writes the accumulated duration on the task and also
        # emits a focus_session note for the Focus History widget. Count the
        # task's elapsed value only; Pomodoro notes remain independent sessions.
        items = [
            item
            for item in items
            if not (
                "focus_session" in item.details.get("record", [])
                and "task" in item.details.get("source", [])
            )
        ]
        if group in ("daily", "weekly", "monthly"):
            buckets = make_buckets(s, e, group)
            labels = [
                bucket_start.isoformat()
                if bucket_start == bucket_end
                else "%s/%s" % (bucket_start.isoformat(), bucket_end.isoformat())
                for bucket_start, bucket_end in buckets
            ]
            by_project = {}
            has_undated = False
            for item in items:
                item_date = item_date_value(item, timezone_name=timezone_name)
                bucket_index = None
                if item_date is None:
                    bucket_index = len(buckets)
                else:
                    for index, (bucket_start, bucket_end) in enumerate(buckets):
                        if bucket_start <= item_date <= bucket_end:
                            bucket_index = index
                            break
                if bucket_index is None:
                    continue
                for elapsed_val in item.details.get("elapsed", []):
                    minutes = elapsed_to_minutes(elapsed_val)
                    if minutes is None:
                        continue
                    if item_date is None:
                        has_undated = True
                    for proj in item.details.get("project") or ["(none)"]:
                        if project and proj != project:
                            continue
                        values = by_project.setdefault(proj, [0] * (len(buckets) + 1))
                        values[bucket_index] += minutes
            visible_buckets = len(buckets) + int(has_undated)
            if has_undated:
                labels.append("Undated")
            datasets = [
                {"label": name, "data": values[:visible_buckets]}
                for name, values in sorted(
                    by_project.items(), key=lambda entry: -sum(entry[1])
                )
            ]
            return {
                "labels": labels,
                "datasets": datasets,
                "range": {"from": s.isoformat(), "to": e.isoformat()},
            }

        elapsed_by_project = {}
        for item in items:
            item_date = item_date_value(item, timezone_name=timezone_name)
            if item_date is not None and (item_date < s or item_date > e):
                continue
            for elapsed_val in item.details.get("elapsed", []):
                minutes = elapsed_to_minutes(elapsed_val)
                if minutes is None:
                    continue
                for proj in item.details.get("project") or ["(none)"]:
                    if project and proj != project:
                        continue
                    elapsed_by_project[proj] = elapsed_by_project.get(proj, 0) + minutes
        sorted_projects = sorted(
            elapsed_by_project.items(), key=lambda entry: -entry[1]
        )
        return {
            "labels": [project for project, _ in sorted_projects],
            "datasets": [
                {
                    "label": "elapsed (min)",
                    "data": [value for _, value in sorted_projects],
                }
            ],
            "range": {"from": s.isoformat(), "to": e.isoformat()},
        }

    @app.get("/api/chart/habits-heatmap")
    def chart_habits_heatmap(
        start=Query(None, alias="from"), end=Query(None, alias="to")
    ):
        items, s, e, timezone_name = read_period(start, end)
        result = []
        for item in (item for item in items if item.kind == "H"):
            dates = item_completion_dates(item, timezone_name=timezone_name)
            result.append(
                {
                    "title": item.title,
                    "dates": {date.isoformat(): 1 for date in dates if s <= date <= e},
                    "streak": streak_days(dates, e),
                }
            )
        result.sort(key=lambda entry: (-entry["streak"], entry["title"]))
        return {"habits": result, "range": {"from": s.isoformat(), "to": e.isoformat()}}

    @app.get("/api/stats/summary")
    def stats_summary(
        start=Query(None, alias="from"), end=Query(None, alias="to"), project=None
    ):
        items, s, e, timezone_name = read_period(start, end)
        # Without dates the Dashboard and the Statistics All control use all items.
        if start or end:
            items = [
                item
                for item in items
                if item_in_date_range(item, s, e, timezone_name=timezone_name)
            ]
        tasks = [item for item in items if item.kind == "T"]
        if project:
            tasks = [
                item for item in tasks if project in item.details.get("project", [])
            ]
        by_project = project_stats(tasks)
        by_type = {}
        by_status = {}
        focus_sessions = []
        for item in items:
            by_type[item.kind] = by_type.get(item.kind, 0) + 1
            by_status[item.status] = by_status.get(item.status, 0) + 1
            if "focus_session" not in item.details.get("record", []):
                continue
            session_minutes = sum(
                minutes
                for value in item.details.get("elapsed", [])
                if (minutes := elapsed_to_minutes(value)) is not None and minutes > 0
            )
            if session_minutes <= 0:
                continue
            sources = item.details.get("source", [])
            focus_sessions.append(
                (sources[0] if sources and sources[0] else "(other)", session_minutes)
            )
        focus_by_source = {}
        for source, minutes in focus_sessions:
            totals = focus_by_source.setdefault(
                source, {"count": 0, "total_minutes": 0}
            )
            totals["count"] += 1
            totals["total_minutes"] += minutes
        focus_total_minutes = sum(minutes for _, minutes in focus_sessions)
        focus_count = len(focus_sessions)
        top_projects = sorted(by_project.items(), key=lambda entry: -entry[1]["total"])[
            :10
        ]
        return {
            "total": len(items),
            "by_type": by_type,
            "by_status": by_status,
            "focus_sessions": {
                "count": focus_count,
                "total_minutes": focus_total_minutes,
                "average_minutes": round(focus_total_minutes / focus_count, 1)
                if focus_count
                else 0,
                "longest_minutes": max(
                    (minutes for _, minutes in focus_sessions), default=0
                ),
                "by_source": [
                    {"source": source, **totals}
                    for source, totals in sorted(
                        focus_by_source.items(),
                        key=lambda entry: (-entry[1]["total_minutes"], entry[0]),
                    )
                ],
            },
            "by_project": [
                {
                    "project": key or "(none)",
                    "done": value["done"],
                    "total": value["total"],
                    "rate": value["rate"],
                }
                for key, value in top_projects
            ],
            "range": {"from": s.isoformat(), "to": e.isoformat()},
        }
