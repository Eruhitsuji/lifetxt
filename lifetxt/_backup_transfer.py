"""Internal, explicitly invoked backup transfer coordination.

No scheduler or deployment integration is enabled here. Results contain
destination identifiers only, never targets, environment values or tool output.
A session retains results in memory so retrying skips successful destinations.
"""

import hashlib
import os

from .backup import verify_backup
from .backup_plan import BackupPlanError, validate_backup_destinations
from .backup_remote import RcloneError, _validate_target, upload_backup


def _target_is_safe(target):
    if not isinstance(target, str) or any(ord(char) < 32 for char in target):
        return False
    try:
        _validate_target(target)
    except RcloneError:
        return False
    remote, _, path = target.partition(":")
    return (
        bool(remote)
        and remote[0].isalnum()
        and all(char.isascii() and (char.isalnum() or char in "_.-") for char in remote)
        and bool(path.strip(" /"))
        and "\\" not in path
        and not any(part.strip() in (".", "..") for part in path.split("/"))
    )


def _digest(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.digest()


class _TransferSession:
    """Coordinate one archive and a snapshot of its destination configuration."""

    def __init__(self, path, config, *, environ=None, upload=None):
        summary = validate_backup_destinations(config)
        env = os.environ if environ is None else environ
        schedule = config["backup_schedule"]
        if summary["format"] == "multiple-proposed":
            destinations = [
                (item["name"], env.get(item["target_env"]))
                for item in schedule["remotes"]
            ]
        elif summary["format"] == "legacy":
            destinations = [("default", schedule["remote"]["target"])]
        else:
            destinations = []

        seen = set()
        self._targets = {}
        self._results = {}
        for name, target in destinations:
            valid = _target_is_safe(target)
            if valid:
                normalized = target.rstrip("/")
                if normalized in seen:
                    raise BackupPlanError("Duplicate resolved backup target.")
                seen.add(normalized)
            self._targets[name] = target if valid else None
            self._results[name] = {
                "attempts": 0,
                "status": "pending" if valid else "invalid_target",
                "verification": "unverified",
            }

        self._path = os.path.abspath(os.fspath(path))
        self._upload = upload_backup if upload is None else upload
        self._digest = None
        self._local_status = "unchecked"

    def _source_unchanged(self):
        try:
            return _digest(self._path) == self._digest
        except OSError:
            return False

    def _invalidate_source(self):
        self._local_status = "source_changed"
        for result in self._results.values():
            if result["status"] in ("pending", "uploaded", "transfer_failed"):
                result["status"] = "source_changed"

    def run(self):
        """Attempt pending or failed destinations once. Successful ones are skipped."""
        if self._local_status == "unchecked":
            try:
                before = _digest(self._path)
                verified = verify_backup(self._path).ok
                after = _digest(self._path)
            except (OSError, ValueError):
                verified = False
                before = after = None
            if not verified or before != after:
                self._local_status = "invalid"
            else:
                self._digest = after
                self._local_status = "verified"

        if self._local_status == "verified" and not self._source_unchanged():
            self._invalidate_source()
        if self._local_status != "verified":
            return self.result()
        for name, target in self._targets.items():
            result = self._results[name]
            if result["status"] not in ("pending", "transfer_failed"):
                continue
            if not self._source_unchanged():
                self._invalidate_source()
                break
            result["attempts"] += 1
            try:
                response = self._upload(self._path, target)
                result["status"] = "uploaded" if response.ok else "transfer_failed"
            except (RcloneError, OSError):
                result["status"] = "transfer_failed"
            if not self._source_unchanged():
                self._invalidate_source()
                break
        return self.result()

    def result(self):
        """Return a detached, redacted status snapshot."""
        results = {name: dict(result) for name, result in self._results.items()}
        complete = bool(results) and all(
            result["status"] == "uploaded" for result in results.values()
        )
        return {
            "local_verification": self._local_status,
            "all_uploaded": complete,
            "destinations": results,
        }
