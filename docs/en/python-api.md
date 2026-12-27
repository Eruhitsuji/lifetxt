# Python library API

lifetxt can be embedded in a Python 3.10+ application without starting the CLI,
Web server, or MCP server. Install a release containing this API:

```sh
python -m pip install lifetxt
```

The supported entry point is `import lifetxt`. Its documented exports below
are additive to the existing Core interface; undocumented internal modules and
the legacy integration bootstrap are not a stable library contract. No Web
extras are needed.

## Work with text in memory

```python
import lifetxt

text = '[ ] T "Write report" id:report due:2027-01-05\n'
parsed = lifetxt.parse_text(text)
items, diagnostics = parsed
print(items[0].title)
print(parsed.format_version_state)  # unversioned, current, or unsupported

for diagnostic in lifetxt.check_text(text):
    print(diagnostic.code, diagnostic.severity, diagnostic.message)

matches, query_diagnostics = lifetxt.run_query(items, "type:task open")
if query_diagnostics:
    print(query_diagnostics)  # Query warnings/errors as dictionaries
else:
    print([item.to_dict() for item in matches])

result = lifetxt.convert_text("life", "json", text)
print(result.content)
print(result.item_count)
```

- `parse_line(line, line_no=1)` returns an item (or None) plus diagnostics;
  `parse_text(text, id_key="id", check_ids=True, check_references=True)`
  returns a tuple-compatible `ParseResult` (items, diagnostics) with
  directives and format-version metadata. Parsing can return partial items.
- `check_text(text, **options)` returns the same diagnostics as parsing, not a
  full CLI workspace check. Inspect the separate format-version metadata for
  unsupported declarations. `Item` and `Diagnostic` provide `to_dict()`.
- `run_query(items, query_text, config=None, sort=None, order="asc", limit=None)`
  uses the [Query language](query.md). It returns items and diagnostics; the
  underlying Query can ignore unknown terms with a warning, so inspect them.
- `convert_text(source_format, target_format, content, **options)` returns
  `ConversionResult` (content, item_count, diagnostics). Consult
  `conversion_capabilities()` for supported pairs (e.g. life, JSON, JSONL,
  CSV, and selected ICS/todo conversions). Unsupported/lossy conversions raise
  `ConversionError`.
- `item_to_line(item)`, `items_to_json(items, pretty=False)` and
  `items_to_jsonl(items)` serialize items. These do not mutate files and are
  not a full-document round-trip preserving comments.

## Use an explicit local life.txt

```python
from pathlib import Path
import lifetxt

life = lifetxt.LifeFile(Path("my.life.txt"), create=True)
task = life.add(
    "task", "Write report",
    details={"id": "report", "due": "2027-01-05", "tag": ["work", "writing"]},
)
print(task.to_dict())

for item in life.query("type:task open", sort="due"):
    print(item.title, item.details.get("due"))

life.update("report", status="done", details={"done": "2027-01-05"})
print(life.get("report").status)  # [x]
print(life.convert("json").content)  # returns text, does not write a file
```

Run the example in a new directory. `create=True` permits creating a missing
file **only on an explicit add**, not at open time; the parent directory must
exist. Omitting `create` fails if the file is missing.

| Method / property | Contract |
| --- | --- |
| `path`, `exists`, `text`, `revision` | Resolved path, snapshot existence, decoded exact text without BOM, exact-content revision |
| `parse()`, `check()` | Core parse result and diagnostic list (even on malformed text) |
| `items()`, `get(item_id)` | Fresh items from the loaded snapshot; exact-ID lookup returns Item or None |
| `query(expression, *, config=None, sort=None, order="asc", limit=None)` | List of matched items; rejects query diagnostics instead of ignoring terms |
| `convert(target_format, **options)` | In-memory conversion from the loaded text |
| `add(kind, title, *, status=None, details=None)` | Append and return the new Item; generates an ID if omitted |
| `update(item_id, *, status=None, kind=None, title=None, details=None)` | Update one exact-ID Item and return it |
| `reload()` | Explicitly load the current disk snapshot, returning self |

Type/status codes and normal Core aliases (e.g. task, note, done, open) are
accepted. Omitted status defaults to `[N]` for notes/journals, otherwise
`[ ]`. Detail mappings accept a scalar or a list of repeated values; JSON
objects and nested values use existing serializer rules. In updates, omitted
keys are preserved and values of None or an empty list remove a key. An
ordinary completion status update does not infer a `done:` date; set it
explicitly if desired. The returned items are detached values; altering them
does not save changes.

## Revisions and errors

`LifeFile` is a **snapshot**, not a live view. Successful writes advance its
revision, and all writes compare the loaded revision under the shared mutation
lock. If another process has changed the file, the write raises
`MutationConflict` rather than overwriting it.

```python
try:
    life.update("report", details={"priority": "high"})
except lifetxt.MutationConflict:
    life.reload()
    print("File changed; inspect the new state before deciding to retry.")
```

Do not automatically retry a stale edit without reconciling it. Other errors:

- `LifeFileError` (ValueError): invalid/ambiguous document, missing update ID,
  duplicate IDs, unsupported format, unrepresentable item or disallowed
  operation. The exception's `diagnostics` tuple may contain Core diagnostics.
- `QueryError` (ValueError): query diagnostics (dictionary tuple).
- `MutationError`, including `MutationConflict` and `LockTimeout`: storage
  or concurrency failures; normal filesystem exceptions may also propagate.
- `ConversionError`: unsupported/invalid/lossy conversion.

## Scope and data safety

- Explicit single local UTF-8 file, including existing BOM and uniform LF/CRLF
  line endings. Mixed or bare-CR newlines are readable but refused for writes.
  Existing comments/other records are preserved; an edited item's line is
  serialized canonically. Unsupported or ambiguous format directives, parser
  errors and duplicate IDs prevent strict reads/writes. Other parser warnings
  remain visible via check(); typed writes additionally reject nonstandard
  date/time and unsafe ID/reference warnings on the written item.
- Adds and supported update transitions append Native History records
  atomically with the item. These are normal parsed items and can appear in
  unfiltered reads/exports. Filter by type or query as needed.
- Writes use the shared validated lock/atomic compare-and-swap contract with
  exact IDs. There is no deletion, ID renaming, or generic mutation of special
  `record:` records (tickets, item history, procedures, etc.).
- The caller chooses a trusted, writable ordinary file; the API does not
  discover configs, check workspace-wide IDs, enforce server permissions,
  honor workspace generated/read-only roles, or acquire remote credentials.
  Use the proper CLI/Personal API for managed workspaces, tickets, procedures,
  remote servers, and other specialized operations. The caller must coordinate
  writers and use separate LifeFile instances per thread; this is not a
  multi-file transaction or a replacement for backups.
- No network calls or subprocess CLI execution are performed by this API.

## Agenda, next actions, and priority

The Phase 3 API uses the same domain engines as lifetxt CLI. It does not
reimplement recurrence, blocker detection, statistics, or report rendering.

```python
from datetime import date
import lifetxt

life = lifetxt.LifeFile("life.txt")
for row in life.agenda(date(2027, 1, 4), date(2027, 1, 10),
                       timezone="Asia/Tokyo", open_only=True):
    print(row["when"], row["title"], row["matches"])

for item in life.next_actions(limit=5, project="work"):
    print(item.title)

matrix = life.priority_matrix(timezone="Asia/Tokyo",
                              reference_time="2027-01-05T09:00",
                              include_priority=True)
print(matrix["Q1"])
```

The agenda start/end accept Python date/datetime objects or ISO date/datetime
strings. A date end includes that entire date; a datetime end is exclusive.
Recurring matches and their existing Core limits are preserved. Explicit
offsets are compared under the shared instant policy; nonexistent or ambiguous
naive datetime boundaries are refused. `open_only` filters the derived rows
after blockers have been calculated over the entire loaded set.

Next actions return Core Items, not agenda rows. Blockers are resolved over all
loaded items before applying project/assignee/limit. Limit is a positive
integer or None (unlimited).

For agenda, review, priority matrix, and reports, `LifeFile` applies the
existing precedence of explicit `timezone`, file timezone directive, then host
timezone. In-memory functions use an explicitly supplied timezone or host
timezone. Context is restored after every call. For repeatable results provide
a reference date/time rather than relying on the current clock.

## Statistics, habits, and review

```python
summary = life.stats("2027-01-01", "2027-01-31", group="weekly")
print(summary["tasks"], summary["by_project"])
print(life.habit_stats("2027-01-01", "2027-01-31"))

# 'reading' must be an existing ordinary H item with this exact ID.
life.log_habit("reading", date(2027, 1, 5))

review = life.review("2027-01-04", "2027-01-10",
                     reference_date="2027-01-10")
print(review["completed_tasks"], review["habits"])
```

Statistics and habit statistics return the existing CLI data model (including
rates, bucket values, mood, streak and sparkline as applicable). Date ranges
are inclusive, accept date objects or canonical YYYY-MM-DD, and are limited
to 3660 days; group is daily, weekly, or monthly. The existing authored
calendar-date extraction and historical review aggregation are preserved;
a timezone parameter does not recalculate all recorded dates in a different
zone. Review's reference date controls its current-date-dependent fields.

`log_habit(item_id, day)` explicitly appends one date-only done: value to an
ordinary H item without changing its status or existing done values. It uses
the same validated exact-revision update as `update()`; duplicate completion
days (according to the existing habit date interpretation), missing/wrong-kind
IDs, special records and stale snapshots are rejected. There is no duplicate
force mode or materialization of the next repeating task instance.

## In-memory reports

```python
options = dict(
    period="weekly",
    anchor_date="2027-01-05",
    timezone="Asia/Tokyo",
    generated_at="2027-01-05T09:00+09:00",
    sections=[
        {"type": "review"},
        {"type": "stats", "group": "daily"},
        {"type": "planning", "horizon_days": 14},
        {"type": "recent", "lookback_days": 7},
    ],
    compare="previous",
)
model = life.report_model(**options)
print(life.report(output_format="markdown", **options))
json_text = lifetxt.render_report(model, "json")
html_text = lifetxt.render_report(model, "html")
```

Reports are existing Report v2 models, not a separate Python-only schema.
Period is daily, weekly, or monthly; a missing anchor date uses the generation
date in the selected timezone. Pass generated_at (ISO datetime or datetime
object) for deterministic reports. Sections default to review, stats, agenda
and next-actions for private reports, and stats only for external reports.
You may also specify a report name/title and scope (project, tag, type, open,
status, person). The previous comparison and each section's original
aggregation semantics are preserved.

Allowed in-memory sections: review, stats, agenda, project-health,
next-actions, health, priority-matrix, planning, recent. Options, scope, period,
comparison and audience are validated. Inbox and command-center are
intentionally excluded: they can involve configured storage outside the item
set. No config discovery, report file creation, email or network delivery is
performed. External audience retains Report v2's existing aggregate-only
section restrictions and redaction; inspect any report before sharing it
externally. A ReportError (ValueError) indicates a report contract failure.
Supported render formats are markdown, json, html.

## Phase 3 API reference

All analytics methods read only the loaded snapshot; only log_habit writes.
The corresponding root functions accept an iterable of already parsed Items
instead of a file. Validate parser diagnostics before supplying those items.
They preserve the same result types as the LifeFile methods.

| LifeFile method | In-memory `lifetxt` function | Result |
| --- | --- | --- |
| `agenda(start, end, *, timezone=None, open_only=False)` | `get_agenda(items, ...)` | list of agenda record dictionaries |
| `next_actions(*, limit=None, project=None, assignee=None)` | `get_next_actions(items, ...)` | list of Items |
| `stats(start, end, *, group="daily")` | `get_stats(items, ...)` | stats dictionary |
| `habit_stats(start, end, *, group="daily")` | `get_habit_stats(items, ...)` | habit rows |
| `review(start, end, *, project=None, reference_date=None, timezone=None)` | `get_review(items, ...)` | review dictionary |
| `priority_matrix(*, reference_time=None, timezone=None, quadrant=None, include_priority=False, include_horizon=False)` | `get_priority_matrix(items, ...)` | quadrant dictionary |
| `report_model(*, timezone=None, **options)` | `build_report(items, *, period="weekly", anchor_date=None, sections=None, timezone=None, generated_at=None, compare=None, scope=None, name="python-report", title=None, audience="private")` | Report v2 model |
| `report(*, output_format="markdown", timezone=None, **options)` | `render_report(model, output_format="markdown")` (build model first) | report text |
| `log_habit(item_id, day)` | Not applicable (explicit file mutation) | updated habit Item |

Workspace-wide analytics, remote calls, configuration-aware Inbox processing,
report delivery and specialized recurring task completion are outside this
single-file facade.
