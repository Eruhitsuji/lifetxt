"""Offline validation of backup destination declarations.

The proposed multiple-destination format is for planning only. Nothing here
resolves environment variables or invokes a backup transport.
"""

import json
import re

from .backup_remote import RcloneError, _validate_target

_NAME = re.compile(r"[a-z][a-z0-9_-]{0,63}", re.ASCII)
_ENV = re.compile(r"[A-Z_][A-Z0-9_]*", re.ASCII)


class BackupPlanError(ValueError):
    """A validation error whose message contains no configuration values."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise BackupPlanError("Duplicate JSON key.")
        result[key] = value
    return result


def _reject_constant(_value):
    raise BackupPlanError("Invalid JSON constant.")


def validate_backup_destinations(config):
    """Validate destination shape and return a redacted summary."""
    if not isinstance(config, dict) or not isinstance(config.get("backup_schedule"), dict):
        raise BackupPlanError("A backup_schedule object is required.")
    schedule = config["backup_schedule"]
    legacy = schedule.get("remote")
    if legacy is not None and "remotes" in schedule:
        raise BackupPlanError("Specify remote or remotes, not both.")

    if "remotes" in schedule:
        remotes = schedule["remotes"]
        if not isinstance(remotes, list):
            raise BackupPlanError("remotes must be an array.")
        names = set()
        variables = set()
        for index, remote in enumerate(remotes):
            label = "remotes[%d]" % index
            if not isinstance(remote, dict) or set(remote) != {"name", "backend", "target_env"}:
                raise BackupPlanError(label + " must contain name, backend and target_env.")
            name, backend, variable = remote["name"], remote["backend"], remote["target_env"]
            if not isinstance(name, str) or not _NAME.fullmatch(name):
                raise BackupPlanError(label + " has an invalid name.")
            if backend != "rclone":
                raise BackupPlanError(label + " requires the rclone backend.")
            if not isinstance(variable, str) or not _ENV.fullmatch(variable):
                raise BackupPlanError(label + " has an invalid target_env name.")
            if name in names or variable in variables:
                raise BackupPlanError(label + " duplicates a name or target_env.")
            names.add(name)
            variables.add(variable)
        return {
            "status": "valid",
            "format": "multiple-proposed",
            "destination_count": len(remotes),
            "server_init_support": False,
            "remote_verified": False,
        }

    if legacy is not None:
        if not isinstance(legacy, dict) or legacy.get("backend") != "rclone":
            raise BackupPlanError("remote requires the rclone backend.")
        target = legacy.get("target")
        try:
            _validate_target(target)
        except RcloneError:
            raise BackupPlanError("remote requires a non-root rclone target.") from None
        if not target.partition(":")[0].strip() or not target.partition(":")[2].strip(" /"):
            raise BackupPlanError("remote requires a non-root rclone target.")
        return {
            "status": "valid",
            "format": "legacy",
            "destination_count": 1,
            "server_init_support": True,
            "remote_verified": False,
        }

    return {
        "status": "valid",
        "format": "none",
        "destination_count": 0,
        "server_init_support": True,
        "remote_verified": False,
    }


def inspect_backup_plan(path):
    """Read a JSON configuration without disclosing its values or path."""
    try:
        with open(path, encoding="utf-8") as handle:
            config = json.load(handle, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
        return validate_backup_destinations(config), 0
    except BackupPlanError as exc:
        return {"status": "invalid", "message": str(exc)}, 1
    except (OSError, ValueError, TypeError):
        return {"status": "invalid", "message": "Cannot read a valid JSON configuration."}, 1
