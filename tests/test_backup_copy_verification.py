import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from lifetxt._backup_copy_verification import _check_backup_copy
from lifetxt.backup import create_backup


class BackupCopyVerificationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        source = self.root / "life.txt"
        source.write_text("private", encoding="utf-8")
        self.archive = self.root / "test.ltbackup"
        create_backup([str(source)], str(self.archive))
        self.script = self.root / "fake_rclone.py"
        self.script.write_text(
            "import json, pathlib, shutil, sys\n"
            "root = pathlib.Path(__file__).parent\n"
            "args = sys.argv[1:]\n"
            "if args[0] == 'lsjson':\n"
            "    print(json.dumps({'IsDir': False, 'Size': (root / 'remote.ltbackup').stat().st_size}))\n"
            "    sys.exit(0)\n"
            "(root / 'args.json').write_text(json.dumps(args))\n"
            "if (root / 'fail').exists():\n"
            "    print('secret output', file=sys.stderr)\n"
            "    sys.exit(1)\n"
            "shutil.copyfile(root / 'remote.ltbackup', args[2])\n",
            encoding="utf-8",
        )
        self.binary = [sys.executable, str(self.script)]
        self.remote = self.root / "remote.ltbackup"
        self.remote.write_bytes(self.archive.read_bytes())

    def check(self, target="drive:private"):
        return _check_backup_copy(self.archive, target, rclone_bin=self.binary)

    def assert_staging_removed(self):
        args = json.loads((self.root / "args.json").read_text(encoding="utf-8"))
        self.assertEqual(args[0:2], ["copyto", "drive:private/test.ltbackup"])
        self.assertEqual(args[3], "--max-size")
        self.assertFalse(Path(args[2]).parent.exists())

    def test_verified_copy_and_cleanup(self):
        result = self.check()
        self.assertEqual(result, {"status": "verified", "remote_verified": True})
        self.assert_staging_removed()
        self.assertNotIn("private", json.dumps(result))

    def test_download_failure_is_redacted_and_cleaned(self):
        (self.root / "fail").touch()
        result = self.check()
        self.assertEqual(result["status"], "download_failed")
        self.assertNotIn("secret", json.dumps(result))
        self.assert_staging_removed()

    def test_corrupt_copy_and_different_valid_archive(self):
        self.remote.write_bytes(b"corrupt")
        self.assertEqual(self.check()["status"], "copy_invalid")
        self.assertFalse((self.root / "args.json").exists())
        source = self.root / "other.txt"
        source.write_text("different", encoding="utf-8")
        self.remote.unlink()
        create_backup([str(source)], str(self.remote))
        self.assertEqual(self.check()["status"], "copy_invalid")

    def test_equal_size_valid_but_different_archive(self):
        original = self.archive.read_bytes()
        # ZIP comments do not affect the backup manifest checks.
        import zipfile

        with zipfile.ZipFile(self.archive, "a") as archive:
            archive.comment = b"AAAA"
        self.remote.write_bytes(self.archive.read_bytes())
        with zipfile.ZipFile(self.remote, "a") as archive:
            archive.comment = b"BBBB"
        self.assertNotEqual(original, self.archive.read_bytes())
        self.assertEqual(self.check()["status"], "mismatch")
        self.assert_staging_removed()

    def test_invalid_input_never_runs_transport(self):
        with mock.patch("lifetxt._backup_copy_verification._run") as run:
            self.assertEqual(self.check("drive:")["status"], "invalid_target")
            self.archive.write_bytes(b"bad")
            self.assertEqual(self.check()["status"], "invalid_local")
        run.assert_not_called()

    def test_source_change_during_download(self):
        from lifetxt.backup_remote import RcloneResult

        def changed(_prefix, args, _timeout):
            if args[0] == "lsjson":
                metadata = {"IsDir": False, "Size": self.archive.stat().st_size}
                return RcloneResult(True, json.dumps(metadata), "", 0)
            Path(args[2]).write_bytes(self.archive.read_bytes())
            self.archive.write_bytes(b"changed")
            return RcloneResult(True, "", "", 0)

        with mock.patch("lifetxt._backup_copy_verification._run", side_effect=changed):
            self.assertEqual(self.check()["status"], "source_changed")

    def test_source_removed_during_download(self):
        from lifetxt.backup_remote import RcloneResult

        def removed(_prefix, args, _timeout):
            if args[0] == "lsjson":
                metadata = {"IsDir": False, "Size": self.archive.stat().st_size}
                return RcloneResult(True, json.dumps(metadata), "", 0)
            Path(args[2]).write_bytes(self.archive.read_bytes())
            self.archive.unlink()
            return RcloneResult(True, "", "", 0)

        with mock.patch("lifetxt._backup_copy_verification._run", side_effect=removed):
            self.assertEqual(self.check()["status"], "source_changed")

    def test_directory_and_malformed_stat_never_download(self):
        from lifetxt.backup_remote import RcloneResult

        for output in ('{"IsDir": true, "Size": 1}', "not json"):
            with self.subTest(output=output), mock.patch(
                "lifetxt._backup_copy_verification._run",
                return_value=RcloneResult(True, output, "", 0),
            ) as run:
                self.assertEqual(self.check()["status"], "download_failed")
                self.assertEqual(run.call_count, 1)

    def test_corrupt_equal_size_copy_is_rejected(self):
        data = bytearray(self.remote.read_bytes())
        data[0] ^= 255
        self.remote.write_bytes(data)
        self.assertEqual(self.check()["status"], "copy_invalid")
        self.assert_staging_removed()

    def test_missing_binary(self):
        result = _check_backup_copy(self.archive, "drive:private", rclone_bin="missing-rclone-xyz")
        self.assertEqual(result["status"], "download_failed")


    def test_isolated_restore_verified_and_removed(self):
        result = _check_backup_copy(
            self.archive, "drive:private", rclone_bin=self.binary, verify_restore=True
        )
        self.assertTrue(result["isolated_restore_verified"])
        self.assert_staging_removed()


if __name__ == "__main__":
    unittest.main()
