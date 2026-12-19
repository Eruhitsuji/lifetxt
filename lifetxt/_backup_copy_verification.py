"""Internal, explicitly invoked verification of a copied backup.

Downloads one object into a private temporary directory. This does not restore
files, delete remote objects, or change scheduled backup behavior.
"""

import json
import os
import tempfile

from ._backup_transfer import _digest, _target_is_safe
from .backup import BackupError, restore_backup, verify_backup
from .backup_remote import RcloneError, _argv_prefix, _run, rclone_available


def _check_backup_copy(path, target, *, rclone_bin="rclone", timeout=300, verify_restore=False):
    """Return a redacted result for a single remote copy check.

    A verified result means the downloaded bytes matched the locally verified
    archive at the time of the check. It does not establish long-term
    retention, encryption, or the ability to restore on another host.
    """
    def result(status):
        return {"status": status, "remote_verified": status == "verified"}

    if not _target_is_safe(target):
        return result("invalid_target")
    try:
        path = os.path.abspath(os.fspath(path))
        filename = os.path.basename(path)
        if (
            not filename.endswith(".ltbackup")
            or "\\" in filename
            or any(ord(char) < 32 for char in filename)
        ):
            return result("invalid_local")
        before = _digest(path)
        if not verify_backup(path).ok:
            return result("invalid_local")
        if _digest(path) != before:
            return result("source_changed")
        size = os.path.getsize(path)
    except (OSError, ValueError, TypeError):
        return result("invalid_local")

    try:
        if not rclone_available(rclone_bin):
            return result("download_failed")
        remote = target.rstrip("/") + "/" + filename
        prefix = _argv_prefix(rclone_bin)
        stat = _run(prefix, ["lsjson", "--stat", remote], timeout)
        if not stat.ok:
            return result("download_failed")
        metadata = json.loads(stat.stdout)
        if not isinstance(metadata, dict) or metadata.get("IsDir") is not False:
            return result("download_failed")
        if metadata.get("Size") != size:
            return result("copy_invalid")
        with tempfile.TemporaryDirectory(prefix="lifetxt-verify-") as staging:
            candidate = os.path.join(staging, "candidate.ltbackup")
            response = _run(
                prefix,
                ["copyto", remote, candidate, "--max-size", f"{size}B",
                 "--max-transfer", f"{size + 1}B"],
                timeout,
            )
            if not response.ok or not os.path.isfile(candidate) or os.path.islink(candidate):
                return result("download_failed")
            if os.path.getsize(candidate) != size:
                return result("copy_invalid")
            if not verify_backup(candidate).ok:
                return result("copy_invalid")
            copied = _digest(candidate)
            try:
                current = _digest(path)
            except OSError:
                return result("source_changed")
            if current != before:
                return result("source_changed")
            if copied != before:
                return result("mismatch")
            if verify_restore:
                # The destination is freshly created under the private staging
                # directory. Never accept a caller-provided restore destination.
                restore_dir = os.path.join(staging, "restore")
                os.mkdir(restore_dir, mode=0o700)
                try:
                    restored = restore_backup(candidate, restore_dir, overwrite=False)
                    checked = verify_backup(candidate)
                    if not checked.ok or not checked.manifest:
                        return result("restore_failed")
                    manifest = checked.manifest
                    if not restored.ok or len(restored.restored) != len(manifest["files"]):
                        return result("restore_failed")
                    for entry in manifest["files"]:
                        restored_path = os.path.join(restore_dir, entry["path"])
                        if _digest(restored_path).hex() != entry["sha256"]:
                            return result("restore_failed")
                except (BackupError, OSError, ValueError):
                    return result("restore_failed")
    except (OSError, RcloneError, ValueError):
        return result("download_failed")
    verified = result("verified")
    if verify_restore:
        verified["isolated_restore_verified"] = True
    return verified
