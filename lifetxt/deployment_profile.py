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


# Selection metadata describes prerequisites only. It never changes server-init
# configuration or proves that an external service has been configured.
OPTION_CATALOG = {
    "access": {
        "loopback": ("built-in", "Same-PC access; other local processes can connect."),
        "ssh-tunnel": ("manual", "Configure SSH access and forward the loopback port."),
        "lan-https": ("manual", "Provide trusted TLS, authentication and firewall rules."),
        "vpn-https": ("manual", "Configure VPN ACLs, TLS and application authentication."),
        "public-https": ("manual", "Requires authenticated TLS and explicit human approval before exposure."),
    },
    "proxy": {
        "none": ("built-in", "No reverse proxy selected."),
        "nginx": ("dedicated-config", "Dedicated server-init can generate nginx configuration; TLS and credentials need review."),
        "apache": ("manual", "Configure Apache and its startup ordering separately."),
        "caddy": ("manual", "Configure Caddy and certificate management separately."),
    },
    "backup": {
        "drive": ("dedicated-config", "Configure an rclone Google Drive remote and verify restore."),
        "s3": ("dedicated-config", "Configure rclone S3, IAM, encryption and costs separately."),
        "nas": ("manual", "Configure a reliable mount or transfer and verify recovery."),
    },
    "services": {
        "email-notify": ("manual", "An opt-in watcher preview is available; server-init installation remains separate."),
        "email-report": ("dedicated-config", "Configure reporting jobs and protected SMTP environment files."),
        "ics-sync": ("dedicated-config", "Server-init supports one ICS feed; multiple feeds have an opt-in preview."),
    },
}


def _selection_report(mode, access, proxy, backups, services):
    selected = {
        "access": (access,),
        "proxy": (proxy,),
        "backup": tuple(dict.fromkeys(backups)),
        "services": tuple(dict.fromkeys(services)),
    }
    if any(
        value not in OPTION_CATALOG[group]
        for group, values in selected.items()
        for value in values
    ):
        return None, "Unknown deployment option.", []
    catalog = {
        group: [
            {
                "id": name,
                "support": support,
                "selected": name in selected[group],
                "requirement": requirement,
            }
            for name, (support, requirement) in entries.items()
        ]
        for group, entries in OPTION_CATALOG.items()
    }
    warnings = []
    if access == "public-https":
        warnings.append("Public exposure requires explicit human security approval and authentication.")
    if len(selected["backup"]) > 1:
        warnings.append("Server-init supports one remote target; multi-target transfer is not generated.")
    if "email-notify" in selected["services"]:
        warnings.append("The email watcher preview does not install a managed service.")
    if "ics-sync" in selected["services"]:
        warnings.append("Only a single ICS feed is supported by server-init; use the preview for multiple feeds.")
    if mode == "beginner-local" and (access not in ("loopback", "ssh-tunnel") or proxy != "none"):
        return catalog, "External web access or a proxy requires a dedicated deployment plan.", warnings
    if mode == "beginner-local" and (backups or services or access == "ssh-tunnel"):
        warnings.append("The local script does not configure these selected options.")
    return catalog, None, warnings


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
    by_kind = {kind: Counter() for kind in ("file", "directory")}
    for step in plan["steps"]:
        if step["kind"] not in ("file", "directory"):
            continue
        path = step["path"]
        if os.path.islink(path) or (
            os.path.lexists(path)
            and not (os.path.isfile(path) or os.path.isdir(path))
        ):
            counts["conflict"] += 1
            by_kind[step["kind"]]["conflict"] += 1
        else:
            safe.append(step)
    annotated = annotate_plan({"steps": safe})
    for step in annotated["steps"]:
        counts[step["action"]] += 1
        by_kind[step["kind"]][step["action"]] += 1
    return dict(counts), {kind: dict(actions) for kind, actions in by_kind.items()}


def plan_profile(
    mode="beginner-local", server_config=None, *, access="loopback", proxy="none",
    backups=(), services=(),
):
    """Return a sanitized plan and an exit code. Never execute generated steps."""
    from .server_init import ServerInitError, build_plan, load_config

    backups, services = tuple(backups), tuple(services)
    report = _base(mode if mode in MODES else "unknown")
    if mode not in MODES:
        report.update(status="invalid", message="Unknown deployment mode.")
        return report, 1
    selection = _selection_report(mode, access, proxy, backups, services)
    catalog, error, warnings = selection
    if catalog is None:
        report.update(status="invalid", message=error)
        return report, 1
    selected_services = set(services)
    selected_backups = set(backups)
    flags = (
        access != "loopback" or proxy != "none",
        bool(selected_backups),
        "email-notify" in selected_services,
        "email-report" in selected_services,
        "ics-sync" in selected_services,
    )
    for feature, selected in zip(report["optional_features"], flags):
        feature["selected_by_profile"] = selected
    report.update(
        options=catalog,
        selection_applied=False,
        requires_separate_configuration=(
            access != "loopback" or proxy != "none" or bool(backups or services)
        ),
        warnings=warnings,
        selection_note="Selections are guidance only. Server configuration is unchanged.",
    )
    if error:
        report.update(status="migration-required", message=error)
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
        artifacts, artifact_changes = _classify_artifacts(plan)
    except (ServerInitError, OSError, ValueError, TypeError, KeyError, AttributeError):
        # Configuration errors may contain paths, credentials or private URLs.
        report.update(status="invalid", message="Cannot read or validate server configuration.")
        return report, 1
    report.update(
        entrypoint="lifetxt server-init",
        artifacts=artifacts,
        artifact_changes=artifact_changes,
        migration_plan=[
            "Back up the local workspace and verify an isolated restore.",
            "Review dedicated configuration, permissions and artifact conflicts.",
            "Obtain approval before stopping the local service or switching access.",
            "Verify health and data after cutover. Restore the previous service if needed.",
        ],
        migration_automatic=False,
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
