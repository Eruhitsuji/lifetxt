"""Read-only systemd planning for isolated ICS feed outputs.

The existing sync-ics command does not yet enforce feed identity or all TZID
semantics. Plans are previews and must not be installed as generated.
"""

import posixpath
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_NAME = re.compile(r"[a-z][a-z0-9-]{0,31}", re.ASCII)
_ENV = re.compile(r"[A-Z_][A-Z0-9_]*", re.ASCII)
_TAG = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", re.ASCII)
_PATH = re.compile(r"/[A-Za-z0-9_./-]+", re.ASCII)
_ACCOUNT = re.compile(r"[a-z_][a-z0-9_-]*", re.ASCII)
_ZONE = re.compile(r"[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)*", re.ASCII)


class _IcsPlanError(ValueError):
    """Invalid plan input, without exposing its value."""


def _path(value, field, service=False):
    if (
        not isinstance(value, str)
        or not _PATH.fullmatch(value)
        or value == "/"
        or value.startswith("//")
        or posixpath.normpath(value) != value
    ):
        raise _IcsPlanError(field + " requires a clean absolute path.")
    if service and any(
        value == root or value.startswith(root + "/")
        for root in ("/home", "/root", "/run/user")
    ):
        raise _IcsPlanError(field + " is inaccessible with ProtectHome.")
    return value


def _account(value):
    if not isinstance(value, str) or not _ACCOUNT.fullmatch(value) or value == "root":
        raise _IcsPlanError("A non-root service account is required.")
    return value


def _zone(value):
    if not isinstance(value, str) or not _ZONE.fullmatch(value):
        raise _IcsPlanError("Invalid timezone.")
    try:
        ZoneInfo(value)
    except (ValueError, ZoneInfoNotFoundError):
        raise _IcsPlanError("Unknown timezone.") from None
    return value


def _ics_feed_plan(
    *,
    enabled=False,
    feeds=None,
    data_root=None,
    executable=None,
    environment_file=None,
    service_user=None,
    service_group=None,
    existing_units=None,
):
    """Build unapplied previews; never resolve URL values or access systemd."""
    if not isinstance(enabled, bool):
        raise _IcsPlanError("enabled must be boolean.")
    if not enabled:
        return {"status": "disabled", "apply_allowed": False, "feeds": []}

    root = _path(data_root, "data_root", service=True)
    exe = _path(executable, "executable", service=True)
    env_file = _path(environment_file, "environment_file")
    user = _account(service_user)
    group = _account(service_group)
    if not isinstance(feeds, list) or not feeds:
        raise _IcsPlanError("At least one feed is required.")

    names, variables = set(), set()
    occupied = set(existing_units or ())
    plans = []
    for index, feed in enumerate(feeds):
        label = "feeds[%d]" % index
        if not isinstance(feed, dict) or set(feed) != {
            "name", "url_env", "interval_minutes", "tags", "timezone"
        }:
            raise _IcsPlanError(label + " has invalid fields.")
        name, variable = feed["name"], feed["url_env"]
        if not isinstance(name, str) or not _NAME.fullmatch(name):
            raise _IcsPlanError(label + " has an invalid name.")
        if not isinstance(variable, str) or not _ENV.fullmatch(variable):
            raise _IcsPlanError(label + " requires an environment variable name.")
        if name in names or variable in variables:
            raise _IcsPlanError(label + " duplicates a name or environment variable.")
        names.add(name)
        variables.add(variable)
        interval = feed["interval_minutes"]
        if isinstance(interval, bool) or not isinstance(interval, int) or not 1 <= interval <= 1440:
            raise _IcsPlanError(label + " requires an interval from 1 to 1440 minutes.")
        tags = feed["tags"]
        if (
            not isinstance(tags, list)
            or any(not isinstance(tag, str) or not _TAG.fullmatch(tag) for tag in tags)
            or len(set(tags)) != len(tags)
        ):
            raise _IcsPlanError(label + " has invalid or duplicate tags.")
        zone = _zone(feed["timezone"])
        service = "lifetxt-sync-ics-" + name + ".service"
        timer = "lifetxt-sync-ics-" + name + ".timer"
        if service in occupied or timer in occupied:
            raise _IcsPlanError(label + " conflicts with an existing unit.")
        occupied.update((service, timer))
        output = posixpath.join(root, ".generated", "ics", name + ".life.txt")
        cache = posixpath.join(root, ".cache", "lifetxt", "ics", name)
        plans.append({
            "name": name,
            "service": service,
            "timer": timer,
            "output": output,
            "cache": cache,
            "url_env": variable,
            "timezone": zone,
            "tags": list(tags),
            "interval_minutes": interval,
            "service_preview": {
                "executable": exe,
                "user": user,
                "group": group,
                "working_directory": root,
                "environment_file": env_file,
                "merge_existing": True,
                "soft_delete_missing": False,
                "protect_system": "strict",
                "protect_home": True,
            },
            "timer_preview": {"on_boot": "5m", "on_unit_active": "%dm" % interval},
        })
    return {
        "status": "planned",
        "apply_allowed": False,
        "feeds": plans,
        "preconditions": [
            "integrate-feed-id-and-timezone-adapter",
            "verify-unit-and-output-ownership",
            "verify-environment-file-permissions",
            "review-url-fetch-and-redirect-safety",
            "approve-security-and-operations",
        ],
    }
