import json
from pathlib import Path
import tempfile
import sys
import unittest
from types import SimpleNamespace

from lifetxt._backup_transfer import _TransferSession
from lifetxt.backup import create_backup
from lifetxt.backup_plan import BackupPlanError
from lifetxt.backup_remote import RcloneError, upload_backup


def plan(*names):
    return {
        "backup_schedule": {
            "remotes": [
                {"name": name, "backend": "rclone", "target_env": name.upper()}
                for name in names
            ]
        }
    }


class BackupTransferTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        self.source = root / "life.txt"
        self.source.write_text("private data", encoding="utf-8")
        self.archive = root / "test.ltbackup"
        create_backup([str(self.source)], str(self.archive))

    def test_partial_failure_and_selective_retry(self):
        calls = []

        def upload(path, target):
            calls.append(target)
            self.assertEqual(path, str(self.archive))
            if target == "s3:private" and calls.count(target) == 1:
                raise RcloneError("secret target and credentials")
            return SimpleNamespace(ok=True)

        session = _TransferSession(
            self.archive,
            plan("drive", "s3"),
            environ={"DRIVE": "drive:private", "S3": "s3:private"},
            upload=upload,
        )
        first = session.run()
        self.assertEqual(first["local_verification"], "verified")
        self.assertFalse(first["all_uploaded"])
        self.assertEqual(first["destinations"]["drive"]["status"], "uploaded")
        self.assertEqual(first["destinations"]["s3"]["status"], "transfer_failed")
        self.assertNotIn("private", json.dumps(first))
        self.assertNotIn("secret", json.dumps(first))
        second = session.run()
        self.assertTrue(second["all_uploaded"])
        self.assertEqual(calls, ["drive:private", "s3:private", "s3:private"])
        self.assertEqual(second["destinations"]["s3"]["attempts"], 2)
        self.assertEqual(second["destinations"]["drive"]["attempts"], 1)
        self.assertEqual(second["destinations"]["drive"]["verification"], "unverified")
        session.run()
        self.assertEqual(len(calls), 3)
        first["destinations"]["drive"]["status"] = "changed"
        self.assertEqual(session.result()["destinations"]["drive"]["status"], "uploaded")

    def test_missing_or_unsafe_targets_do_not_block_other_destinations(self):
        calls = []

        def upload(_path, target):
            calls.append(target)
            return SimpleNamespace(ok=True)

        session = _TransferSession(
            self.archive,
            plan("missing", "unsafe", "good"),
            environ={"UNSAFE": "remote:../private", "GOOD": "remote:backups"},
            upload=upload,
        )
        result = session.run()
        self.assertEqual(calls, ["remote:backups"])
        self.assertFalse(result["all_uploaded"])
        for name in ("missing", "unsafe"):
            self.assertEqual(result["destinations"][name]["status"], "invalid_target")
            self.assertEqual(result["destinations"][name]["attempts"], 0)

    def test_duplicate_resolved_targets_rejected_before_upload(self):
        with self.assertRaises(BackupPlanError) as caught:
            _TransferSession(
                self.archive,
                plan("one", "two"),
                environ={"ONE": "remote:private", "TWO": "remote:private/"},
            )
        self.assertNotIn("private", str(caught.exception))

    def test_invalid_archive_never_uploaded(self):
        self.archive.write_bytes(b"not an archive")
        calls = []
        session = _TransferSession(
            self.archive,
            plan("drive"),
            environ={"DRIVE": "drive:private"},
            upload=lambda *args: calls.append(args),
        )
        result = session.run()
        self.assertEqual(result["local_verification"], "invalid")
        self.assertFalse(result["all_uploaded"])
        self.assertEqual(calls, [])

    def test_source_changed_during_upload_invalidates_success(self):
        def upload(_path, _target):
            self.archive.write_bytes(b"changed")
            return SimpleNamespace(ok=True)

        session = _TransferSession(
            self.archive,
            plan("one", "two"),
            environ={"ONE": "one:path", "TWO": "two:path"},
            upload=upload,
        )
        result = session.run()
        self.assertEqual(result["local_verification"], "source_changed")
        self.assertFalse(result["all_uploaded"])
        self.assertEqual(result["destinations"]["two"]["attempts"], 0)
        self.assertEqual(result["destinations"]["one"]["status"], "source_changed")

    def test_source_changed_before_retry_does_not_upload(self):
        calls = []

        def upload(*args):
            calls.append(args)
            return SimpleNamespace(ok=False)

        session = _TransferSession(
            self.archive,
            plan("drive"),
            environ={"DRIVE": "drive:private"},
            upload=upload,
        )
        session.run()
        self.archive.unlink()
        self.assertEqual(session.run()["local_verification"], "source_changed")
        self.assertEqual(len(calls), 1)

    def test_legacy_and_empty_configuration(self):
        config = {"backup_schedule": {"remote": {"backend": "rclone", "target": "r:path"}}}
        session = _TransferSession(
            self.archive, config, upload=lambda *_: SimpleNamespace(ok=True)
        )
        self.assertTrue(session.run()["all_uploaded"])
        empty = _TransferSession(self.archive, {"backup_schedule": {}})
        self.assertFalse(empty.run()["all_uploaded"])
        self.assertEqual(empty.result()["destinations"], {})

    def test_rclone_adapter_with_local_fake_executable(self):
        script = self.archive.parent / "fake_rclone.py"
        record = self.archive.parent / "calls.json"
        script.write_text(
            "import json, pathlib, sys\n"
            "pathlib.Path(__file__).with_name('calls.json').write_text(json.dumps(sys.argv[1:]))\n",
            encoding="utf-8",
        )

        def upload(path, target):
            return upload_backup(
                path, target, rclone_bin=[sys.executable, str(script)]
            )

        session = _TransferSession(
            self.archive,
            plan("drive"),
            environ={"DRIVE": "drive:backups"},
            upload=upload,
        )
        self.assertTrue(session.run()["all_uploaded"])
        self.assertEqual(
            json.loads(record.read_text(encoding="utf-8")),
            ["copyto", str(self.archive), "drive:backups/test.ltbackup"],
        )

    def test_transport_oserror_is_redacted_and_independent(self):
        def upload(_path, target):
            if target == "one:path":
                raise OSError("sensitive output")
            return SimpleNamespace(ok=True)

        session = _TransferSession(
            self.archive,
            plan("one", "two"),
            environ={"ONE": "one:path", "TWO": "two:path"},
            upload=upload,
        )
        result = session.run()
        self.assertEqual(result["destinations"]["one"]["status"], "transfer_failed")
        self.assertEqual(result["destinations"]["two"]["status"], "uploaded")
        self.assertNotIn("sensitive", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
