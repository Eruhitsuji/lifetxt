"""Offline plan for a single email notification watcher.

This module never reads credentials, writes files, invokes systemd, or sends
mail. The plan requires an ownership and operations review before use.
"""

import posixpath
import re

_UNIT = "lifetxt-email-notify.service"
_STATE = "lifetxt-email-notify"
_ACCOUNT = re.compile(r"[a-z_][a-z0-9_-]*", re.ASCII)
_PATH = re.compile(r"/[A-Za-z0-9_./-]+", re.ASCII)


class _WatcherPlanError(ValueError):
    """An invalid plan input, without echoing its value."""


def _safe_path(value, field):
    if (
        not isinstance(value, str)
        or not _PATH.fullmatch(value)
        or value == "/"
        or posixpath.normpath(value) != value
        or value.startswith("//")
    ):
        raise _WatcherPlanError(field + " requires a clean absolute path.")
    return value


def _service_path(value, field):
    value = _safe_path(value, field)
    if any(
        value == root or value.startswith(root + "/")
        for root in ("/home", "/root", "/run/user")
    ):
        raise _WatcherPlanError(field + " is inaccessible with ProtectHome.")
    return value


def _account(value, field):
    if not isinstance(value, str) or not _ACCOUNT.fullmatch(value) or value == "root":
        raise _WatcherPlanError(field + " requires a non-root service account name.")
    return value


def _email_watcher_plan(
    *,
    enabled=False,
    data_root=None,
    executable=None,
    input_path=None,
    application_config=None,
    environment_file=None,
    service_user=None,
    service_group=None,
    interval=30,
    smtp_port=None,
    existing_units=None,
):
    """Return an unapplied systemd plan, never an instruction to overwrite a unit."""
    if not isinstance(enabled, bool):
        raise _WatcherPlanError("enabled must be boolean.")
    if not enabled:
        return {"status": "disabled", "steps": [], "apply_allowed": False}

    root = _service_path(data_root, "data_root")
    exe = _service_path(executable, "executable")
    source = _service_path(input_path, "input_path")
    app = _service_path(application_config, "application_config")
    env = _safe_path(environment_file, "environment_file")
    user = _account(service_user, "service_user")
    group = _account(service_group, "service_group")
    if isinstance(interval, bool) or not isinstance(interval, int) or not 1 <= interval <= 86400:
        raise _WatcherPlanError("interval must be an integer from 1 to 86400.")
    if smtp_port is not None:
        from .mail_delivery import validate_smtp_port

        try:
            validate_smtp_port(smtp_port)
        except ValueError:
            raise _WatcherPlanError("Invalid SMTP port.") from None
    port_option = "" if smtp_port is None else " --smtp-port %d" % smtp_port
    if existing_units is not None and _UNIT in existing_units:
        raise _WatcherPlanError("The watcher unit already exists; review ownership first.")

    unit = f"""# Planned by lifetxt; review ownership before installation.
[Unit]
Description=lifetxt email notification watcher
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User={user}
Group={group}
WorkingDirectory={root}
EnvironmentFile={env}
ExecStart={exe} notify {source} --config {app} --watch --email --email-to-env LIFETXT_NOTIFY_TO --smtp-verify-tls{port_option} --interval {interval} --state-file /var/lib/{_STATE}/seen.json
StateDirectory={_STATE}
StateDirectoryMode=0700
Restart=on-failure
RestartSec=30
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
StandardOutput=null
StandardError=null

[Install]
WantedBy=multi-user.target
"""
    return {
        "status": "planned",
        "apply_allowed": False,
        "steps": [
            {
                "kind": "systemd_state_directory",
                "path": "/var/lib/" + _STATE,
                "mode": "0700",
                "user": user,
                "group": group,
            },
            {
                "kind": "systemd_unit",
                "path": "/etc/systemd/system/" + _UNIT,
                "mode": "0644",
                "content": unit,
                "overwrite": False,
            },
        ],
        "preconditions": [
            "verify-unit-ownership-and-conflicts",
            "verify-environment-file-permissions",
            "verify-recipient-and-smtp-configuration",
            "verify-input-access-and-desktop-notifications-disabled",
            "approve-security-and-operations",
            "monitor-systemd-exit-status",
        ],
    }
