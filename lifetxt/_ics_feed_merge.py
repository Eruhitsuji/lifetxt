"""Pure merge planning for one isolated ICS-generated text.

No files are read or written. Missing events are reported, never canceled.
Ownership markers prevent accidental cross-feed merges but cannot authenticate
an externally modified file.
"""

import hashlib

from ._ics_feed_plan import _NAME
from .parser import parse_text
from .serializer import item_to_line


class _IcsMergeError(ValueError):
    """The input is not an isolated, valid feed output."""


def _owned_id(item, feed_name):
    if getattr(item, "kind", None) != "E":
        raise _IcsMergeError("Only feed events may be merged.")
    details = getattr(item, "details", {})
    if not isinstance(details, dict):
        raise _IcsMergeError("Event ownership is not valid.")
    ids, uids, sources = (details.get(key, []) for key in ("id", "uid", "source"))
    if (
        not isinstance(ids, list) or len(ids) != 1
        or not isinstance(uids, list) or len(uids) != 1
        or not isinstance(uids[0], str) or not uids[0]
        or sources != ["ics"]
    ):
        raise _IcsMergeError("Event ownership is not valid.")
    expected = "ics-%s-%s" % (feed_name, hashlib.sha256(uids[0].encode("utf-8")).hexdigest())
    if ids != [expected]:
        raise _IcsMergeError("Event belongs to a different feed.")
    return expected


def _merge_ics_feed(existing_text, items, *, feed_name):
    """Return updated text and missing IDs, without modifying the filesystem."""
    if not isinstance(feed_name, str) or not _NAME.fullmatch(feed_name):
        raise _IcsMergeError("Invalid feed name.")
    if not isinstance(existing_text, str) or not isinstance(items, (list, tuple)):
        raise _IcsMergeError("Invalid merge input.")

    incoming = {}
    for item in items:
        identity = _owned_id(item, feed_name)
        if identity in incoming:
            raise _IcsMergeError("Duplicate incoming event.")
        try:
            incoming[identity] = item_to_line(item) + "\n"
        except (ValueError, TypeError):
            raise _IcsMergeError("Invalid incoming event.") from None

    existing, diagnostics = parse_text(
        existing_text, id_key="id", check_ids=False, check_references=False
    )
    if any(d.severity == "error" for d in diagnostics):
        raise _IcsMergeError("Existing output has parse errors.")

    lines = existing_text.splitlines(keepends=True)
    owned, replacements, covered = set(), {}, set()
    for item in existing:
        identity = _owned_id(item, feed_name)
        if identity in owned:
            raise _IcsMergeError("Duplicate existing event.")
        owned.add(identity)
        start = item.line
        end = getattr(item, "end_line", None) or start
        if not isinstance(start, int) or not isinstance(end, int) or not 1 <= start <= end <= len(lines):
            raise _IcsMergeError("Invalid existing event location.")
        covered.update(range(start, end + 1))
        if identity in incoming:
            replacements[start] = (end, incoming[identity])

    for index, line in enumerate(lines, 1):
        if index not in covered and line.strip() and not line.lstrip().startswith("#"):
            raise _IcsMergeError("Unexpected content in existing output.")

    merged, index = [], 1
    while index <= len(lines):
        if index in replacements:
            end, replacement = replacements[index]
            merged.append(replacement)
            index = end + 1
        else:
            merged.append(lines[index - 1])
            index += 1
    additions = [line for identity, line in incoming.items() if identity not in owned]
    if additions:
        if merged and not merged[-1].endswith(("\n", "\r")):
            merged.append("\n")
        merged.extend(additions)
    return {
        "text": "".join(merged),
        "missing_ids": sorted(owned - incoming.keys()),
    }
