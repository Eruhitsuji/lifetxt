"""Private conversion of one ICS feed into namespaced, timezone-aware items.

This converter never fetches, writes, merges or deletes data. Unsupported
calendar constructs are rejected before returning any items.
"""

from datetime import datetime, timezone
import hashlib
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ._ics_feed_plan import _IcsPlanError, _NAME, _TAG, _zone
from .ics import Property, _event_to_item, _parse_property, _unfold_lines

_DATE = re.compile(r"\d{8}", re.ASCII)
_TIME = re.compile(r"\d{8}T\d{4}(?:\d{2})?Z?", re.ASCII)


class _IcsFeedError(ValueError):
    """An unsupported or invalid feed, without echoing its contents."""


def _events(text):
    if not isinstance(text, str):
        raise _IcsFeedError("Calendar text is required.")
    stack, events, current = [], [], None
    calendars = 0
    for line in _unfold_lines(text):
        parsed = _parse_property(line)
        if parsed is None:
            raise _IcsFeedError("Invalid calendar property.")
        name, params, value = parsed
        if name == "BEGIN":
            component = value.upper()
            if not stack:
                if component != "VCALENDAR" or calendars:
                    raise _IcsFeedError("Expected one calendar.")
                calendars += 1
            if component == "VEVENT":
                if stack != ["VCALENDAR"]:
                    raise _IcsFeedError("Invalid event nesting.")
                current = []
            stack.append(component)
        elif name == "END":
            component = value.upper()
            if not stack or stack[-1] != component:
                raise _IcsFeedError("Unbalanced calendar components.")
            if component == "VEVENT":
                events.append(current)
                current = None
            stack.pop()
        elif not stack:
            raise _IcsFeedError("Property outside calendar.")
        elif stack[-1] == "VEVENT":
            current.append(Property(name, params, value))
    if stack or calendars != 1:
        raise _IcsFeedError("Incomplete calendar.")
    return events


def _localize(value, zone):
    """Reject ambiguous and nonexistent local times at DST transitions."""
    candidates = []
    for fold in (0, 1):
        aware = value.replace(tzinfo=zone, fold=fold)
        roundtrip = aware.astimezone(timezone.utc).astimezone(zone)
        if roundtrip.replace(tzinfo=None) == value:
            if not any(x.utcoffset() == aware.utcoffset() for x in candidates):
                candidates.append(aware)
    if len(candidates) != 1:
        raise _IcsFeedError("Ambiguous or nonexistent local time.")
    return candidates[0]


def _temporal(prop, destination):
    value = prop.value
    tzid = prop.params.get("TZID")
    declared = prop.params.get("VALUE", "").upper()
    if declared not in ("", "DATE", "DATE-TIME"):
        raise _IcsFeedError("Unsupported temporal value type.")
    if _DATE.fullmatch(value):
        if declared == "DATE-TIME":
            raise _IcsFeedError("Invalid temporal value type.")
        if tzid:
            raise _IcsFeedError("Timezone on a date is unsupported.")
        try:
            datetime.strptime(value, "%Y%m%d")
        except ValueError:
            raise _IcsFeedError("Invalid date.") from None
        return prop
    if declared == "DATE" or not _TIME.fullmatch(value):
        raise _IcsFeedError("Invalid datetime.")
    utc = value.endswith("Z")
    raw = value[:-1] if utc else value
    try:
        moment = datetime.strptime(raw, "%Y%m%dT%H%M" if len(raw) == 13 else "%Y%m%dT%H%M%S")
        if utc:
            if tzid:
                raise _IcsFeedError("UTC datetime cannot also have a timezone.")
            aware = moment.replace(tzinfo=timezone.utc)
        else:
            source_zone = ZoneInfo(tzid) if tzid else destination
            aware = _localize(moment, source_zone)
        local = aware.astimezone(destination)
        _localize(local.replace(tzinfo=None), destination)
    except (ValueError, OverflowError, ZoneInfoNotFoundError) as exc:
        if isinstance(exc, _IcsFeedError):
            raise
        raise _IcsFeedError("Invalid datetime or timezone.") from None
    # Existing life.txt event conversion has minute precision.
    if prop.name in ("DTSTART", "DTEND") and local.second:
        raise _IcsFeedError("Event seconds cannot be represented.")
    params = dict(prop.params)
    params.pop("TZID", None)
    return Property(prop.name, params, local.strftime("%Y%m%dT%H%M%S"))


def _ics_feed_items(text, *, feed_name, timezone_name, tags=()):
    """Return isolated items with stable IDs, preserving the original UID."""
    if not isinstance(feed_name, str) or not _NAME.fullmatch(feed_name):
        raise _IcsFeedError("Invalid feed name.")
    if (
        not isinstance(tags, (tuple, list))
        or any(not isinstance(tag, str) or not _TAG.fullmatch(tag) for tag in tags)
        or len(set(tags)) != len(tags)
    ):
        raise _IcsFeedError("Invalid feed tags.")
    try:
        destination = ZoneInfo(_zone(timezone_name))
    except (_IcsPlanError, ZoneInfoNotFoundError):
        raise _IcsFeedError("Invalid timezone.") from None

    items, seen = [], set()
    for event in _events(text):
        fields = {}
        for prop in event:
            fields.setdefault(prop.name, []).append(prop)
        if any(name in fields for name in ("RECURRENCE-ID", "RDATE", "EXDATE", "EXRULE", "DURATION")):
            raise _IcsFeedError("Recurrence exceptions or durations are unsupported.")
        if len(fields.get("UID", [])) != 1 or not fields["UID"][0].value:
            raise _IcsFeedError("A unique event UID is required.")
        uid = fields["UID"][0].value
        if uid in seen:
            raise _IcsFeedError("Duplicate event UID.")
        seen.add(uid)
        if len(fields.get("DTSTART", [])) != 1 or len(fields.get("DTEND", [])) > 1:
            raise _IcsFeedError("A single event start is required.")
        if len(fields.get("RRULE", [])) > 1:
            raise _IcsFeedError("Multiple recurrence rules are unsupported.")
        if "RRULE" in fields:
            start = fields["DTSTART"][0]
            # A recurring wall clock cannot safely be moved between zones.
            if (
                (start.value.endswith("Z") and timezone_name != "UTC")
                or (start.params.get("TZID") and start.params["TZID"] != timezone_name)
                or (re.search(r"(?:^|;)UNTIL=\d{8}T\d{6}Z(?:;|$)",
                              fields["RRULE"][0].value, re.IGNORECASE)
                    and timezone_name != "UTC")
            ):
                raise _IcsFeedError("Cross-timezone recurrence is unsupported.")
        normalized = [
            _temporal(prop, destination)
            if prop.name in ("DTSTART", "DTEND", "CREATED", "LAST-MODIFIED")
            else prop
            for prop in event
        ]
        try:
            item = _event_to_item(normalized, tags=list(tags))
        except (ValueError, OverflowError):
            raise _IcsFeedError("Invalid event.") from None
        item.details["id"] = ["ics-%s-%s" % (feed_name, hashlib.sha256(uid.encode("utf-8")).hexdigest())]
        item.details["uid"] = [uid]
        items.append(item)
    return items
