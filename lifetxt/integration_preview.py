"""Bounded, local-only integration adapter registry and preview contract.

No credentials, network calls, persistence, or authority to write items. The
same normalization boundary can be called by future approved consumers.
"""

from dataclasses import dataclass
from datetime import datetime
from email import policy
from email.parser import BytesHeaderParser
from functools import partial
import os
import re
import stat
from xml.parsers import expat

from .conversion import SOURCE_FORMATS, decode_text
from .ics import validate_ics_snapshot
from .model import Item
from .native_codec import items_to_life_text
from .parser import parse_directives
from .validator import validate_item

MAX_BYTES = 8 * 1024 * 1024
MAX_ITEMS = 2000
MAX_XML_NODES = 100000
MAX_XML_DEPTH = 32
MAX_HEALTH_TYPES = 256
MAX_HEADER_BYTES = 64 * 1024


class IntegrationPreviewError(ValueError):
    """A safe-to-display reason that deliberately excludes source content."""


@dataclass(frozen=True)
class AdapterDescriptor:
    adapter_id: str
    family: str
    output: str
    sensitive: bool
    mode: str = "local-preview"


@dataclass(frozen=True)
class Preview:
    adapter: AdapterDescriptor
    item_count: int
    diagnostics: tuple = ()
    candidate_text: str = ""
    summary: tuple = ()
    source_record_count: int | None = None

    def as_dict(self, *, show_candidates=False):
        result = {
            "schema": "lifetxt-integration-preview-v1",
            "adapter": self.adapter.adapter_id,
            "mode": self.adapter.mode,
            "item_count": self.item_count,
            "diagnostic_codes": list(self.diagnostics),
            "sensitive": self.adapter.sensitive,
            "summary": [dict(row) for row in self.summary],
            "writes_performed": False,
        }
        if self.source_record_count is not None:
            result["source_record_count"] = self.source_record_count
        if show_candidates and self.adapter.output == "items":
            result["candidate_text"] = self.candidate_text
        return result


def read_local_file(path):
    """Read an explicitly selected regular file once, with a strict byte cap."""
    if path == "-" or "://" in path or path.startswith(("\\\\", "//")):
        raise IntegrationPreviewError("Select a local regular file.")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise IntegrationPreviewError("Select a local regular file.")
            if info.st_size > MAX_BYTES:
                raise IntegrationPreviewError("Input exceeds the preview byte limit.")
            with os.fdopen(fd, "rb", closefd=False) as handle:
                data = handle.read(MAX_BYTES + 1)
        finally:
            os.close(fd)
    except OSError:
        raise IntegrationPreviewError("Unable to read the selected file.") from None
    if len(data) > MAX_BYTES:
        raise IntegrationPreviewError("Input exceeds the preview byte limit.")
    return data


def _email_items(data):
    # Parse only the header block, never the MIME body, HTML, or attachments.
    match = re.search(rb"\r?\n\r?\n|\r\r", data[: MAX_HEADER_BYTES + 4])
    if match is None or match.start() > MAX_HEADER_BYTES:
        raise IntegrationPreviewError("Missing or oversized email header.")
    message = BytesHeaderParser(policy=policy.default).parsebytes(data[: match.end()])
    if message.defects or len(message.get_all("Subject", [])) != 1:
        raise IntegrationPreviewError("Email requires a single valid Subject header.")
    header = message["Subject"]
    if getattr(header, "defects", ()):
        raise IntegrationPreviewError("Invalid email Subject header.")
    title = str(header).strip()
    if (
        not title
        or len(title) > 512
        or any(ord(char) < 32 or ord(char) == 127 for char in title)
    ):
        raise IntegrationPreviewError("Missing or invalid email subject.")
    # Do not interpret Date as a due date, or From as an authenticated actor.
    return [Item("[ ]", "T", title, {"source": ["email"]})]


def _health_inventory(data):
    """Read only type/date metadata; refuse entity declarations and external DTDs.

    Apple exports can have an internal DTD defining element/attribute shapes.
    Expat's handlers permit those declarations but not any entity declaration
    or external resource. No sample values, device or source names are returned.
    """
    parser = expat.ParserCreate()
    depth = nodes = 0
    types = {}

    def reject(*_args):
        raise IntegrationPreviewError("Unsupported XML declaration.")

    def doctype(name, system_id, public_id, _internal):
        if name != "HealthData" or system_id is not None or public_id is not None:
            reject()

    def start(name, attrs):
        nonlocal depth, nodes
        depth += 1
        nodes += 1
        if depth > MAX_XML_DEPTH or nodes > MAX_XML_NODES:
            raise IntegrationPreviewError(
                "Health XML exceeds preview structure limits."
            )
        if depth == 1 and name != "HealthData":
            raise IntegrationPreviewError("Expected an Apple HealthData export.")
        if depth != 2 or name != "Record":
            return
        sample_type = attrs.get("type", "")
        if not re.fullmatch(r"HK[A-Za-z0-9]{1,150}", sample_type):
            raise IntegrationPreviewError("Invalid health record type.")
        if sample_type not in types and len(types) >= MAX_HEALTH_TYPES:
            raise IntegrationPreviewError("Health XML exceeds preview type limit.")
        try:
            moment = datetime.strptime(
                attrs.get("startDate", ""), "%Y-%m-%d %H:%M:%S %z"
            )
        except ValueError:
            raise IntegrationPreviewError("Invalid health record start date.") from None
        day = moment.date().isoformat()
        row = types.setdefault(
            sample_type,
            {"type": sample_type, "count": 0, "first_day": day, "last_day": day},
        )
        row["count"] += 1
        row["first_day"] = min(row["first_day"], day)
        row["last_day"] = max(row["last_day"], day)

    def end(_name):
        nonlocal depth
        depth -= 1

    parser.StartDoctypeDeclHandler = doctype
    parser.EntityDeclHandler = reject
    parser.ExternalEntityRefHandler = reject
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.Parse(data, True)
    return tuple(tuple(types[key].items()) for key in sorted(types))


def _item_preview(descriptor, items, diagnostics=()):
    if len(items) > MAX_ITEMS:
        raise IntegrationPreviewError("Input exceeds the preview item limit.")
    codes = {entry.code for entry in diagnostics}
    for item in items:
        for entry in validate_item(item):
            if entry.severity == "error":
                raise IntegrationPreviewError("Invalid normalized candidate.")
            codes.add(entry.code)
    candidate_text = items_to_life_text(
        items, canonical=descriptor.adapter_id != "life"
    )
    if len(candidate_text.encode("utf-8")) > MAX_BYTES:
        raise IntegrationPreviewError("Normalized preview exceeds the byte limit.")
    return Preview(descriptor, len(items), tuple(sorted(codes)), candidate_text)


def _text_preview(descriptor, data):
    text = data.decode("utf-8-sig")
    if descriptor.adapter_id == "ics":
        validate_ics_snapshot(text)
    if descriptor.adapter_id == "life" and parse_directives(text):
        raise IntegrationPreviewError(
            "Native directives require the existing native import workflow."
        )
    items, diagnostics = decode_text(descriptor.adapter_id, text)
    return _item_preview(descriptor, items, diagnostics)


def _email_preview(descriptor, data):
    return _item_preview(descriptor, _email_items(data))


def _health_preview(descriptor, data):
    summary = _health_inventory(data)
    return Preview(
        descriptor,
        0,
        summary=summary,
        source_record_count=sum(dict(row)["count"] for row in summary),
    )


# Each registry entry binds an immutable capability descriptor to its handler.
# No dynamic imports from user configuration or untrusted input.
def _builtin(descriptor, handler):
    return descriptor, partial(handler, descriptor)


_BUILTINS = tuple(
    _builtin(
        AdapterDescriptor(name, "calendar" if name == "ics" else "file", "items", True),
        _text_preview,
    )
    for name in SOURCE_FORMATS
) + (
    _builtin(AdapterDescriptor("eml", "email", "items", True), _email_preview),
    _builtin(
        AdapterDescriptor("apple-health-xml", "health", "inventory", True),
        _health_preview,
    ),
)


def adapters():
    return tuple(descriptor for descriptor, _handler in _BUILTINS)


def preview(adapter_id, data):
    handler = next(
        (
            handler
            for descriptor, handler in _BUILTINS
            if descriptor.adapter_id == adapter_id
        ),
        None,
    )
    if handler is None:
        raise IntegrationPreviewError("Unknown integration adapter.")
    if not isinstance(data, bytes) or len(data) > MAX_BYTES:
        raise IntegrationPreviewError("Input exceeds the preview byte limit.")
    try:
        return handler(data)
    except IntegrationPreviewError:
        raise
    except (
        ValueError,
        TypeError,
        LookupError,
        OverflowError,
        RecursionError,
        expat.ExpatError,
    ):
        # Conversion and parser exceptions may contain private source data.
        raise IntegrationPreviewError(
            "Invalid or unsupported integration input."
        ) from None
