"""Explicit internal backup runs with private, redacted evidence.

Evidence is not used to skip transfers after a restart. An interrupted run is
reported as such and must be reconciled before retrying.
"""

import json
import os
import stat

from ._backup_transfer import _digest, _TransferSession
from .atomic import atomic_write_bytes


def _private_directory(directory):
    path = os.path.abspath(os.fspath(directory))
    info = os.lstat(path)
    if (
        not stat.S_ISDIR(info.st_mode)
        or os.path.realpath(path) != path
        or info.st_mode & 0o077
        or (hasattr(os, "getuid") and info.st_uid != os.getuid())
    ):
        raise ValueError("A private, owned, non-symlink state directory is required.")
    return path


def _run_backup_with_evidence(path, config, state_dir, *, environ=None, upload=None):
    """Run one explicit transfer session and record redacted local evidence.

    The caller owns the private state directory. A lock prevents concurrent
    runs for the same archive digest. A leftover lock requires manual review.
    No remote is contacted unless this function is explicitly called.
    """
    directory = _private_directory(state_dir)
    fingerprint = _digest(path).hex()
    state_path = os.path.join(directory, fingerprint + ".json")
    lock_path = os.path.join(directory, fingerprint + ".lock")
    session = _TransferSession(path, config, environ=environ, upload=upload)
    fd = os.open(lock_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.close(fd)
        if os.path.lexists(state_path) or os.path.islink(state_path):
            raise ValueError("Existing backup evidence requires review before retry.")
        initial = {"version": 1, "archive_sha256": fingerprint, "status": "started"}
        atomic_write_bytes(state_path, (json.dumps(initial) + "\n").encode())
        result = session.run()
        try:
            unchanged = _digest(path).hex() == fingerprint
        except OSError:
            unchanged = False
        if not unchanged:
            result = {"local_verification": "source_changed", "all_uploaded": False,
                      "destinations": {}}
        evidence = dict(initial, status="finished", result=result)
        atomic_write_bytes(state_path, (json.dumps(evidence, sort_keys=True) + "\n").encode())
        return evidence
    finally:
        os.unlink(lock_path)
