"""Read-only deployment profile selection. This module never applies a plan."""

import os
from collections import Counter

MODES = ("beginner-local", "dedicated-ubuntu", "cloud-vm", "team")
OPTION_NAMES = (
    "VPN / HTTPS",
    "Google Drive / S3 backup",
    "email notifications",
    "email reports",
    "ICS synchronization",
)


def _base(mode):
    return {
        "mode": mode,
        "status": "planned",
        "read_only": True,
        "optional_features": [
            {"name": name, "selected_by_profile": False, "automatic_setup": False}
            for name in OPTION_NAMES
        ],
    }


def _classify_artifacts(plan):
    """Reuse server-init classification without following target symlinks or FIFOs."""
    from .server_init import annotate_plan

    safe = []
    counts = Counter({"create": 0, "no-op": 0, "conflict": 0})
    for step in plan["steps"]:
        if step["kind"] not in ("file", "directory"):
            continue
        path = step["path"]
        if os.path.islink(path) or (
            os.path.lexists(path)
            and not (os.path.isfile(path) or os.path.isdir(path))
        ):
            counts["conflict"] += 1
        else:
            safe.append(step)
    annotated = annotate_plan({"steps": safe})
    counts.update(step["action"] for step in annotated["steps"])
    return dict(counts)


def plan_profile(mode="beginner-local", server_config=None):
    """Return a sanitized plan and an exit code. Never execute generated steps."""
    from .server_init import ServerInitError, build_plan, load_config

    report = _base(mode if mode in MODES else "unknown")
    if mode not in MODES:
        report.update(status="invalid", message="Unknown deployment mode.")
        return report, 1
    if mode in ("cloud-vm", "team"):
        report.update(
            status="unsupported",
            message="This profile requires separate design and external setup.",
        )
        return report, 1
    if mode == "beginner-local":
        if server_config is not None:
            report.update(
                status="invalid",
                message="--server-config is only valid for dedicated-ubuntu.",
            )
            return report, 1
        report.update(
            message="Use the existing local server script on the same PC.",
            entrypoint="python3 scripts/local_server.py",
            operations=["status", "logs", "start", "stop", "restart", "backup"],
            access="127.0.0.1:8000, user systemd service",
            permissions="User account with a systemd user session; no sudo required.",
            backup="Local workspace snapshot only; no off-host backup.",
            verification="Run the script with status after setup.",
            recovery="Review the local snapshot before any manual recovery.",
        )
        return report, 0
    if server_config is None:
        report.update(
            status="config-required",
            message="Provide --server-config PATH for dedicated-ubuntu.",
            entrypoint="lifetxt server-init",
        )
        return report, 1
    try:
        config = load_config(server_config)
        plan = build_plan(config)
        artifacts = _classify_artifacts(plan)
    except (ServerInitError, OSError, ValueError, TypeError, KeyError, AttributeError):
        # Configuration errors may contain paths, credentials or private URLs.
        report.update(status="invalid", message="Cannot read or validate server configuration.")
        return report, 1
    report.update(
        entrypoint="lifetxt server-init",
        artifacts=artifacts,
        planned_commands=sum(step["kind"] == "command" for step in plan["steps"]),
        planned_health_checks=sum(step["kind"] == "health" for step in plan["steps"]),
        access="Loopback application binding; configure authenticated TLS separately.",
        permissions="Review system service and filesystem privileges before applying.",
        backup="Scheduled .ltbackup only when configured; verify off-host recovery separately.",
        verification="Review server-init configuration and resolve conflicts before applying.",
        recovery="Back up and verify recovery before deployment. No migration is performed.",
    )
    if artifacts["conflict"]:
        report.update(status="conflict", message="Existing paths conflict with the planned artifacts.")
        return report, 1
    report["message"] = "Plan only. No commands or health checks were executed."
    return report, 0
