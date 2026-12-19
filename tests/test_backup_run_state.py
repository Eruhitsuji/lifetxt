import json
import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace

from lifetxt._backup_run_state import _run_backup_with_evidence
from lifetxt.backup import create_backup


@unittest.skipUnless(os.name == "posix", "Private POSIX directory permissions required")
class BackupRunStateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.state = self.root / "state"
        self.state.mkdir(mode=0o700)
        source = self.root / "life.txt"
        source.write_text("private content", encoding="utf-8")
        self.archive = self.root / "test.ltbackup"
        create_backup([str(source)], str(self.archive))
        self.config = {"backup_schedule": {"remotes": [
            {"name": "drive", "backend": "rclone", "target_env": "DRIVE_TARGET"}
        ]}}

    def test_records_redacted_evidence_and_refuses_replay(self):
        calls = []
        def upload(path, target):
            calls.append(target)
            return SimpleNamespace(ok=True)
        evidence = _run_backup_with_evidence(
            self.archive, self.config, self.state, environ={"DRIVE_TARGET": "drive:private"},
            upload=upload
        )
        self.assertTrue(evidence["result"]["all_uploaded"])
        self.assertEqual(calls, ["drive:private"])
        stored = next(self.state.glob("*.json"))
        self.assertNotIn("private", stored.read_text())
        self.assertEqual(stored.stat().st_mode & 0o077, 0)
        self.assertEqual(json.loads(stored.read_text()), evidence)
        with self.assertRaises(ValueError):
            _run_backup_with_evidence(self.archive, self.config, self.state, upload=upload)
        self.assertEqual(len(calls), 1)
        self.assertFalse(list(self.state.glob("*.lock")))

    def test_rejects_public_directory_and_symlink(self):
        self.state.chmod(0o755)
        with self.assertRaises(ValueError):
            _run_backup_with_evidence(self.archive, self.config, self.state)
        self.state.chmod(0o700)
        link = self.root / "link"
        link.symlink_to(self.state, target_is_directory=True)
        with self.assertRaises(ValueError):
            _run_backup_with_evidence(self.archive, self.config, link)
