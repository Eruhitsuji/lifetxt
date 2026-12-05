from collections import OrderedDict


VALID_STATUSES = ("[ ]", "[/]", "[x]", "[-]", "[>]", "[?]", "[N]")
VALID_TYPES = ("T", "E", "D", "R", "H", "N", "S", "M", "J")

STATUS_ALIASES = {
    "todo": "[ ]",
    "open": "[ ]",
    "not_completed": "[ ]",
    "queued": "[ ]",
    "scheduled": "[ ]",
    "progress": "[/]",
    "in_progress": "[/]",
    "doing": "[/]",
    "active": "[/]",
    "sending": "[/]",
    "done": "[x]",
    "complete": "[x]",
    "completed": "[x]",
    "sent": "[x]",
    "delivered": "[x]",
    "cancel": "[-]",
    "canceled": "[-]",
    "cancelled": "[-]",
    "defer": "[>]",
    "deferred": "[>]",
    "moved": "[>]",
    "pending": "[?]",
    "unknown": "[?]",
    "n": "[N]",
    "note": "[N]",
    "x": "[x]",
    "/": "[/]",
    "-": "[-]",
    ">": "[>]",
    "?": "[?]",
}

TYPE_ALIASES = {
    "task": "T",
    "todo": "T",
    "event": "E",
    "calendar": "E",
    "deadline": "D",
    "due": "D",
    "reminder": "R",
    "remind": "R",
    "habit": "H",
    "recurring": "H",
    "note": "N",
    "memo": "N",
    "journal": "J",
    "diary": "J",
    "log": "J",
    "entry": "J",
    "presence": "S",
    "presence_status": "S",
    "status": "S",
    "state": "S",
    "message": "M",
    "msg": "M",
    "mail": "M",
    "notification": "M",
}

KNOWN_KEYS = (
    "id",
    "source",
    "uid",
    "parent",
    "ref",
    "depends_on",
    "requires",
    "blocks",
    "related",
    "created",
    "updated",
    "done",
    "due",
    "do",
    "from",
    "to",
    "state",
    "user",
    "person",
    "owner",
    "assignee",
    "attendee",
    "sender",
    "recipient",
    "team",
    "group",
    "service",
    "channel",
    "visibility",
    "notify_at",
    "notify_from",
    "notify_to",
    "ack",
    "snooze_until",
    "on",
    "at",
    "repeat",
    "repeat_base",
    "interval",
    "until",
    "count",
    "elapsed",
    "project",
    "context",
    "loc",
    "priority",
    "importance",
    "progress",
    "est",
    "tag",
    "note",
    "body",
    "mood",
    "weather",
    "url",
    "reason",
    "moved_to",
    "file",
    "dir",
)

REFERENCE_KEYS = (
    "parent",
    "ref",
    "depends_on",
    "blocks",
    "related",
    "duplicate_of",
    "replaced_by",
    "follows",
    "realizes",
)
#: Keys whose value is a filesystem path, optionally with a #sha256= fragment.
ATTACHMENT_KEYS = ("file", "dir")
DURATION_KEYS = ("est", "elapsed")
COMMON_RECOMMENDED_KEYS = ("id", "project", "tag", "note", "url")
LINK_RECOMMENDED_KEYS = REFERENCE_KEYS
PEOPLE_RECOMMENDED_KEYS = (
    "user",
    "person",
    "owner",
    "assignee",
    "attendee",
    "sender",
    "recipient",
)
TEAM_RECOMMENDED_KEYS = ("team", "group")
TIME_RECOMMENDED_KEYS = ("from", "to", "on", "at", "due", "do", "done")
RECURRENCE_RECOMMENDED_KEYS = ("repeat", "repeat_base", "interval", "until", "count")
MESSAGE_RECOMMENDED_KEYS = (
    "sender",
    "recipient",
    "body",
    "notify_at",
    "notify_from",
    "notify_to",
    "ack",
    "snooze_until",
    "channel",
)
WORKFLOW_RECOMMENDED_KEYS = ("reason", "moved_to")
SYSTEM_RECOMMENDED_KEYS = ("source", "uid", "created", "updated")

RECOMMENDED_KEY_GROUPS = (
    ("Common", COMMON_RECOMMENDED_KEYS),
    ("Links", LINK_RECOMMENDED_KEYS),
    ("People", PEOPLE_RECOMMENDED_KEYS),
    ("Teams", TEAM_RECOMMENDED_KEYS),
    ("Time", TIME_RECOMMENDED_KEYS),
    ("Recurrence", RECURRENCE_RECOMMENDED_KEYS),
    ("Message", MESSAGE_RECOMMENDED_KEYS),
    ("Workflow", WORKFLOW_RECOMMENDED_KEYS),
    ("System", SYSTEM_RECOMMENDED_KEYS),
)

# Backward-compatible alias for callers that expect the full known-key list.
RECOMMENDED_KEYS = KNOWN_KEYS

RECOMMENDED_KEYS_BY_TYPE = {
    "T": (
        "do",
        "due",
        "priority",
        "importance",
        "progress",
        "assignee",
        "owner",
        "project",
        "tag",
        "id",
    ),
    "E": ("from", "to", "on", "loc", "attendee", "project", "id"),
    "D": ("due", "priority", "importance", "owner", "assignee", "project", "id"),
    "R": ("at", "on", "project", "context", "note", "id"),
    "H": ("repeat", "at", "on", "project", "tag", "id"),
    "N": ("project", "tag", "note", "body", "url", "id", "review"),
    "S": ("from", "state", "to", "person", "service", "visibility"),
    "M": (
        "sender",
        "recipient",
        "notify_at",
        "notify_from",
        "notify_to",
        "channel",
        "priority",
        "body",
        "id",
        "parent",
    ),
    "J": ("on", "mood", "project", "tag", "body", "id"),
}

RECOMMENDED_KEYS_BY_STATUS = {
    "[ ]": ("do", "due", "priority", "project", "tag", "note"),
    "[/]": ("do", "due", "project", "context", "note", "updated"),
    "[x]": ("done", "project", "tag", "note"),
    "[-]": ("reason", "updated", "note"),
    "[>]": ("moved_to", "reason", "updated", "note"),
    "[?]": ("note", "updated"),
    "[N]": ("project", "context", "tag", "note", "body", "url", "ref", "related"),
}

DATE_KEYS = ("on",)
TIME_KEYS = ()
DATETIME_KEYS = ("from", "to")
DATE_OR_DATETIME_KEYS = (
    "created",
    "updated",
    "done",
    "due",
    "do",
    "moved_to",
    "notify_at",
    "notify_from",
    "notify_to",
    "ack",
    "snooze_until",
    "until",
)
TIME_OR_DATETIME_KEYS = ("at",)
SIMPLE_REPEAT_VALUES = ("daily", "weekly", "monthly", "yearly", "weekdays")
STATUS_STATE_VALUES = (
    "available",
    "busy",
    "away",
    "offline",
    "dnd",
    "focus",
    "sleeping",
    "commuting",
    "working",
    "studying",
    "meeting",
    "custom",
)


class Diagnostic(object):
    """A parser or validator message."""

    def __init__(
        self,
        severity,
        code,
        message,
        line=None,
        column=None,
        source=None,
        hint="",
        end_line=None,
        end_column=None,
    ):
        self.severity = severity
        self.code = code
        self.message = message
        self.line = line
        self.column = column
        self.source = source
        self.hint = hint or ""
        self.end_line = end_line
        self.end_column = end_column

    def to_dict(self):
        data = OrderedDict()
        data["severity"] = self.severity
        data["code"] = self.code
        data["message"] = self.message
        if self.source is not None:
            data["source"] = self.source
        if self.line is not None:
            data["line"] = self.line
        if self.column is not None:
            data["column"] = self.column
        if self.end_line is not None or self.end_column is not None:
            data["span"] = OrderedDict(
                (
                    (
                        "start",
                        OrderedDict((("line", self.line), ("column", self.column))),
                    ),
                    (
                        "end",
                        OrderedDict(
                            (
                                ("line", self.end_line or self.line),
                                ("column", self.end_column or self.column),
                            )
                        ),
                    ),
                )
            )
        data["hint"] = self.hint
        return data

    def format(self):
        location = ""
        if (
            self.source is not None
            and self.line is not None
            and self.column is not None
        ):
            location = "%s:%s:%s: " % (self.source, self.line, self.column)
        elif self.source is not None and self.line is not None:
            location = "%s:%s: " % (self.source, self.line)
        elif self.source is not None:
            location = "%s: " % self.source
        elif self.line is not None and self.column is not None:
            location = "%s:%s: " % (self.line, self.column)
        elif self.line is not None:
            location = "%s: " % self.line
        return "%s%s %s: %s" % (
            location,
            self.severity.upper(),
            self.code,
            self.message,
        )


class Item(object):
    """A parsed life.txt item."""

    def __init__(
        self,
        status,
        kind,
        title,
        details=None,
        line=None,
        source_text=None,
        source=None,
        indent=0,
    ):
        self.status = status
        self.kind = kind
        self.title = title
        self.details = OrderedDict()
        self.line = line
        self.source_text = source_text
        self.source = source
        self.indent = int(indent or 0)
        if details:
            for key, values in details.items():
                if isinstance(values, list):
                    self.details[key] = list(values)
                elif isinstance(values, tuple):
                    self.details[key] = list(values)
                else:
                    self.details[key] = [values]

    def to_dict(self):
        data = OrderedDict()
        data["status"] = self.status
        data["type"] = self.kind
        data["title"] = self.title
        if self.indent:
            data["indent"] = self.indent
        details = OrderedDict()
        for key, values in self.details.items():
            details[key] = list(values)
        data["details"] = details
        if self.source is not None:
            data["_source_file"] = self.source
            if self.line is not None:
                data["_source_line"] = self.line
            end_line = getattr(self, "end_line", self.line)
            if end_line is not None and end_line != self.line:
                data["_source_end_line"] = end_line
        return data


def normalize_status(value):
    if value is None:
        return None
    if value in VALID_STATUSES:
        return value
    key = str(value).strip().lower().replace("-", "_")
    return STATUS_ALIASES.get(key, value)


def normalize_type(value):
    if value is None:
        return None
    value = str(value).strip()
    if value in VALID_TYPES:
        return value
    return TYPE_ALIASES.get(value.lower().replace("-", "_"), value)
