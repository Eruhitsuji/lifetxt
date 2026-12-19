"""Compose opt-in deployment previews without applying or contacting services."""

from ._connection_profile_review import _assess_connection_profile
from ._email_watcher_plan import _email_watcher_plan
from ._ics_feed_plan import _ics_feed_plan
from .backup_plan import validate_backup_destinations


def _integration_preview(declarations, *, access, proxy, services):
    """Return only redacted summaries. Inputs may contain private paths."""
    if not isinstance(declarations, dict) or set(declarations) - {
        "email", "ics", "backup", "connection"
    }:
        raise ValueError("Invalid integration declarations.")
    selected = set(services)
    report = {"apply_allowed": False, "status": "review-required"}
    for section, option in (("email", "email-notify"), ("ics", "ics-sync")):
        if section in declarations and option not in selected:
            raise ValueError("Integration requires its explicit service selection.")
        if option in selected and section not in declarations:
            raise ValueError("Selected integration requires a declaration.")
    try:
        if "email" in declarations:
            args = declarations["email"]
            if not isinstance(args, dict) or "enabled" in args:
                raise ValueError("Invalid email declaration.")
            plan = _email_watcher_plan(enabled=True, **args)
            report["email"] = {
                "status": plan["status"], "artifact_count": len(plan["steps"]),
                "preconditions": plan["preconditions"],
            }
        if "ics" in declarations:
            args = declarations["ics"]
            if not isinstance(args, dict) or "enabled" in args:
                raise ValueError("Invalid ICS declaration.")
            plan = _ics_feed_plan(enabled=True, **args)
            report["ics"] = {
                "status": plan["status"], "feed_count": len(plan["feeds"]),
                "preconditions": plan["preconditions"],
            }
        if "backup" in declarations:
            report["backup"] = validate_backup_destinations(declarations["backup"])
        if "connection" in declarations:
            connection = declarations["connection"]
            if not isinstance(connection, dict) or set(connection) - {"config", "facts"}:
                raise ValueError("Invalid connection declaration.")
            report["connection"] = _assess_connection_profile(
                access=access, proxy=proxy, config=connection.get("config"),
                facts=connection.get("facts"),
            )
            if report["connection"]["status"] == "blocked":
                report["status"] = "blocked"
        elif access != "loopback" or proxy != "none":
            report["status"] = "blocked"
            report["connection"] = {"status": "blocked", "apply_allowed": False,
                                    "findings": ["connection-declaration-required"]}
    except (TypeError, KeyError, AttributeError):
        raise ValueError("Invalid integration declaration fields.") from None
    return report
