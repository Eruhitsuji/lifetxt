"""Supported local, single-file Python library interface.

No workspace discovery or implicit write: callers choose the file and reload
explicitly after a revision conflict. Domain rules remain in shared Core modules.
"""

from copy import deepcopy
from pathlib import Path

# Import the mutation module directly before shared semantic helpers (which
# import it via the package); this avoids the legacy integration bootstrap.
from .mutation import read_text_snapshot, write_text
from .core import convert_text, run_query
from .ids import ensure_item_id, collect_item_ids
from .model import Item, VALID_STATUSES, VALID_TYPES, normalize_status, normalize_type
from .parser import parse_text
from .serializer import item_to_line
from .validator import validate_item
from .write_operations import transform_items_text_with_native_history
from .native_history_mutation import augment_item_mutation_with_event
from .safety_foundation import format_version_report
from .python_analytics import (
    build_report,
    calendar_date,
    get_agenda,
    get_habit_stats,
    get_next_actions,
    get_priority_matrix,
    get_review,
    get_stats,
    render_report,
)
from .timezone_policy import resolve_timezone_name


class LifeFileError(ValueError):
    """A document or item cannot safely be used by the file interface."""

    def __init__(self, message, diagnostics=()):
        super().__init__(message)
        self.diagnostics = tuple(diagnostics)


class QueryError(ValueError):
    """A file query contains rejected or ignored terms."""

    def __init__(self, diagnostics):
        self.diagnostics = tuple(diagnostics)
        super().__init__(
            "Invalid query: " + "; ".join(d["message"] for d in diagnostics)
        )


def _valid_document(text):
    parsed = parse_text(text)
    report = format_version_report(text)
    if (
        parsed.format_version_state == "unsupported"
        or report["state"] == "unsupported"
        or "format_version" in report["duplicate_directives"]
    ):
        raise LifeFileError("Unsupported or ambiguous format_version directive.")
    errors = [row for row in parsed[1] if row.severity == "error" or row.code == "W213"]
    if errors:
        raise LifeFileError(errors[0].format(), parsed[1])
    return parsed


def _exact_item(items, item_id):
    if not isinstance(item_id, str) or not item_id:
        raise LifeFileError("Item ID must be a nonempty string.")
    return next((item for item in items if item_id in item.details.get("id", [])), None)


def _ordinary(item):
    if item.details.get("record"):
        raise LifeFileError("Special record: items require their dedicated workflow.")
    if len(item.details.get("id", [])) != 1:
        raise LifeFileError("An editable item requires exactly one id: value.")


def _details(mapping, old=None):
    if mapping is None:
        return deepcopy(old or {})
    if not isinstance(mapping, dict):
        raise TypeError("details must be a dictionary.")
    result = deepcopy(old or {})
    for key, value in mapping.items():
        if (
            not isinstance(key, str)
            or not key
            or any(char.isspace() or char in ':"' for char in key)
        ):
            raise LifeFileError("Invalid detail key.")
        if value is None or value == [] or value == ():
            result.pop(key, None)
        else:
            values = list(value) if isinstance(value, (list, tuple)) else [value]
            result[key] = deepcopy(values)
    return result


def _new_item(kind, title, status, details, indent=0):
    kind = normalize_type(kind)
    status = normalize_status(status)
    if kind not in VALID_TYPES or status not in VALID_STATUSES:
        raise LifeFileError("Invalid item type or status.")
    if not isinstance(title, str) or not title.strip():
        raise LifeFileError("Item title must be a nonempty string.")
    return Item(status, kind, title, details, indent=indent)


def _assert_item_matches(text, item):
    """Check serializer/transform round trips, including typed detail values."""
    actual = _exact_item(_valid_document(text)[0], item.details["id"][0])
    if actual is None or (
        actual.status,
        actual.kind,
        actual.title,
        dict(actual.details),
        actual.indent,
    ) != (item.status, item.kind, item.title, dict(item.details), item.indent):
        raise LifeFileError("Item cannot be represented losslessly as life.txt.")
    # Core deliberately treats nonstandard dates/times and unsafe IDs as
    # warnings while reading legacy files. Do not introduce them via typed writes.
    invalid = [
        row
        for row in validate_item(actual)
        if row.code in {"W201", "W202", "W203", "W204", "W214"}
    ]
    if invalid:
        raise LifeFileError(invalid[0].format(), invalid)


def _single_newline(snapshot):
    text = snapshot.text
    stripped = text.replace("\r\n", "")
    kinds = sum(("\r\n" in text, "\n" in stripped, "\r" in stripped))
    if kinds > 1 or snapshot.newline == "\r":
        raise LifeFileError("Writes require consistent LF or CRLF line endings.")
    return snapshot.newline


class _SnapshotAnalytics:
    """Shared read projections for explicit local snapshots."""

    def agenda(self, start, end, *, timezone=None, open_only=False):
        """Return shared agenda rows from the loaded revision."""
        return get_agenda(
            self.items(),
            start,
            end,
            timezone=self._analytics_zone(timezone),
            open_only=open_only,
        )

    def next_actions(self, *, limit=None, project=None, assignee=None):
        """Return actionable items, checking blockers in the loaded revision."""
        return get_next_actions(
            self.items(), limit=limit, project=project, assignee=assignee
        )

    def stats(self, start, end, *, group="daily"):
        """Return shared CLI statistics for the loaded items."""
        return get_stats(self.items(), start, end, group=group)

    def habit_stats(self, start, end, *, group="daily"):
        """Return shared habit streak statistics from the loaded revision."""
        return get_habit_stats(self.items(), start, end, group=group)

    def review(self, start, end, *, project=None, reference_date=None, timezone=None):
        """Return the shared review model."""
        return get_review(
            self.items(),
            start,
            end,
            project=project,
            reference_date=reference_date,
            timezone=self._analytics_zone(timezone),
        )

    def priority_matrix(
        self,
        *,
        reference_time=None,
        timezone=None,
        quadrant=None,
        include_priority=False,
        include_horizon=False,
    ):
        """Return importance/urgency groups for the loaded snapshot."""
        return get_priority_matrix(
            self.items(),
            reference_time=reference_time,
            timezone=self._analytics_zone(timezone),
            quadrant=quadrant,
            include_priority=include_priority,
            include_horizon=include_horizon,
        )

    def report_model(self, *, timezone=None, **options):
        """Compose a report from this snapshot only."""
        return build_report(
            self.items(), timezone=self._analytics_zone(timezone), **options
        )

    def report(self, *, output_format="markdown", timezone=None, **options):
        """Return report text; no output files or delivery."""
        return render_report(
            self.report_model(timezone=timezone, **options), output_format
        )


class LifeFile(_SnapshotAnalytics):
    """An explicit UTF-8 file snapshot with optimistic, atomic item writes.

    Opening is read-only, including when create=True. Reads use the loaded
    revision until reload(); successful writes advance that revision.
    """

    def __init__(self, path, *, create=False):
        self._path = Path(path).resolve()
        self._create = bool(create)
        self.reload()

    @property
    def path(self):
        """Resolved filesystem path."""
        return self._path

    @property
    def revision(self):
        """Exact-byte content hash, or the shared missing-file sentinel."""
        return self._snapshot.content_hash

    @property
    def exists(self):
        return self._snapshot.exists

    @property
    def text(self):
        """Decoded snapshot (UTF-8 BOM excluded; newlines preserved)."""
        return self._snapshot.text

    def reload(self):
        """Read the current disk revision explicitly; returns self."""
        self._snapshot = read_text_snapshot(self.path, allow_missing=self._create)
        return self

    def parse(self):
        """Return the Core ParseResult, even when diagnostics contain errors."""
        return parse_text(self.text)

    def check(self):
        """Return Core parser/semantic diagnostics from the loaded document."""
        return self.parse()[1]

    def items(self):
        """Return freshly parsed items; refuse invalid/ambiguous documents."""
        return _valid_document(self.text)[0]

    def get(self, item_id):
        """Return an exact-ID Item or None (no prefix guessing)."""
        return _exact_item(self.items(), item_id)

    def query(self, expression, *, config=None, sort=None, order="asc", limit=None):
        """Run shared Query syntax; reject all query diagnostics."""
        items, diagnostics = run_query(
            self.items(), expression, config=config, sort=sort, order=order, limit=limit
        )
        if diagnostics:
            raise QueryError(diagnostics)
        return items

    def convert(self, target_format, **options):
        """Convert the snapshot through Core; return ConversionResult."""
        self.items()
        return convert_text("life", target_format, self.text, **options)

    def _analytics_zone(self, timezone):
        return resolve_timezone_name(text=self.text, cli_timezone=timezone)

    def log_habit(self, item_id, day):
        """Append one explicit date to a habit's done log without changing status.

        Duplicate calendar days are rejected. The normal update path supplies
        the lock, exact-revision CAS, validation and source preservation.
        """
        from .stats import item_completion_dates

        date = calendar_date(day)
        item = self.get(item_id)
        if item is None or item.kind != "H":
            raise LifeFileError("An exact ID of a habit is required.")
        _ordinary(item)
        if date in item_completion_dates(item):
            raise LifeFileError("Habit already has this completion day.")
        dates = list(item.details.get("done", []))
        dates.append(date.isoformat())
        return self.update(item_id, details={"done": dates})

    def add(self, kind, title, *, status=None, details=None):
        """Add one ordinary record, allocating an ID if omitted; return Item."""
        items = self.items()
        if status is None:
            status = "[N]" if normalize_type(kind) in ("N", "J") else "[ ]"
        item = _new_item(kind, title, status, _details(details))
        ensure_item_id(item, existing_ids=collect_item_ids(items))
        _ordinary(item)
        item_id = item.details["id"][0]
        if not isinstance(item_id, str) or not item_id:
            raise LifeFileError("Item ID must be a nonempty string.")
        if _exact_item(items, item_id) is not None:
            raise LifeFileError("Item ID already exists.")
        newline = _single_newline(self._snapshot)

        def transform(text):
            prefix = "" if not text or text.endswith("\n") else newline
            replacement = (
                text + prefix + item_to_line(item).replace("\n", newline) + newline
            )
            _assert_item_matches(replacement, item)
            final, _, _ = augment_item_mutation_with_event(
                text, replacement, item_id, "created", self.revision
            )
            return final

        self._commit(transform, "python.add", create=not self.exists and self._create)
        return self.get(item_id)

    def update(self, item_id, *, status=None, kind=None, title=None, details=None):
        """Update an exact-ID ordinary item without changing its ID or deleting it.

        Each supplied detail replaces that key; None/empty list removes the key.
        Unspecified fields and detail keys are preserved. Return updated Item.
        """
        original = self.get(item_id)
        if original is None:
            raise LifeFileError("Item ID not found.")
        _ordinary(original)
        if details is not None and not isinstance(details, dict):
            raise TypeError("details must be a dictionary.")
        if details is not None and ("id" in details or "record" in details):
            raise LifeFileError("The id: and record: fields cannot be updated.")
        item = _new_item(
            original.kind if kind is None else kind,
            original.title if title is None else title,
            original.status if status is None else status,
            _details(details, original.details),
            indent=original.indent,
        )
        _ordinary(item)
        newline = _single_newline(self._snapshot)
        change = {
            "id": item_id,
            "type": item.kind,
            "title": item.title,
            "status": item.status,
            "replace_details": item.details,
        }

        def transform(text):
            if (item.status, item.kind, item.title, item.details) == (
                original.status,
                original.kind,
                original.title,
                original.details,
            ):
                return text
            replacement = transform_items_text_with_native_history(
                text, [change], source_revision=self.revision
            )
            # Shared serialization emits LF for multiline bodies. For a uniform
            # CRLF source, restore the original newline convention.
            if newline == "\r\n":
                replacement = replacement.replace("\r\n", "\n").replace("\n", newline)
            _assert_item_matches(replacement, item)
            return replacement

        self._commit(transform, "python.update")
        return self.get(item_id)

    def _commit(self, transform, operation, *, create=False):
        result = write_text(
            self.path,
            expected_hash=self.revision,
            operation=operation,
            create=create,
            transform=transform,
            validate=_valid_document,
        )
        self._snapshot = result.snapshot
