import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from lifetxt import cli
from lifetxt.backup_plan import (
    BackupPlanError,
    inspect_backup_plan,
    validate_backup_destinations,
)


def configuration(**schedule):
    return {"backup_schedule": schedule}


def destination(name="drive", variable="LIFETXT_DRIVE_TARGET", backend="rclone"):
    return {"name": name, "backend": backend, "target_env": variable}


class BackupPlanTests(unittest.TestCase):
    def test_legacy_and_no_destinations(self):
        legacy = configuration(remote={"backend": "rclone", "target": "secret:private"})
        report = validate_backup_destinations(legacy)
        self.assertEqual((report["format"], report["destination_count"]), ("legacy", 1))
        self.assertTrue(report["server_init_support"])
        self.assertNotIn("secret", json.dumps(report))
        self.assertEqual(validate_backup_destinations(configuration())["format"], "none")
        self.assertEqual(validate_backup_destinations(configuration(remote=None))["destination_count"], 0)

    def test_multiple_is_proposed_and_does_not_resolve_targets(self):
        config = configuration(
            remote=None,
            remotes=[destination(), destination("s3", "LIFETXT_S3_TARGET")],
        )
        with mock.patch("os.getenv", side_effect=AssertionError("environment")), mock.patch(
            "subprocess.run", side_effect=AssertionError("process")
        ), mock.patch("socket.create_connection", side_effect=AssertionError("network")):
            report = validate_backup_destinations(config)
        self.assertEqual(report["destination_count"], 2)
        self.assertFalse(report["server_init_support"])
        self.assertFalse(report["remote_verified"])
        self.assertNotIn("LIFETXT", json.dumps(report))

    def test_invalid_shapes_and_duplicates(self):
        invalid = [
            {},
            {"backup_schedule": []},
            configuration(remote={"backend": "rclone", "target": "r:p"}, remotes=[]),
            configuration(remotes=None),
            configuration(remotes={}),
            configuration(remotes=[{}]),
            configuration(remotes=[dict(destination(), target="secret")]),
            configuration(remotes=[destination("Bad")]),
            configuration(remotes=[destination("")]),
            configuration(remotes=[destination(variable="secret-value")]),
            configuration(remotes=[destination(variable="")]),
            configuration(remotes=[destination(backend="other")]),
            configuration(remotes=[destination(), destination(variable="OTHER")]),
            configuration(remotes=[destination(), destination("s3")]),
            configuration(remote={"backend": "rclone", "target": "secret:"}),
            configuration(remote={"backend": "rclone", "target": None}),
            configuration(remote={"backend": "other", "target": "secret:path"}),
        ]
        for config in invalid:
            with self.subTest(config=config):
                with self.assertRaises(BackupPlanError) as caught:
                    validate_backup_destinations(config)
                self.assertNotIn("secret", str(caught.exception))

    def test_file_errors_are_redacted_and_duplicate_keys_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "secret.json"
            for contents in (
                '{"backup_schedule":',
                '{"backup_schedule": {}, "backup_schedule": {}}',
                '{"backup_schedule": {"remotes": NaN}}',
                '{"backup_schedule": {"remote": {"backend": "rclone", "target": "secret:"}}}',
            ):
                path.write_text(contents, encoding="utf-8")
                report, code = inspect_backup_plan(path)
                self.assertEqual((report["status"], code), ("invalid", 1))
                self.assertNotIn("secret", json.dumps(report))
            report, code = inspect_backup_plan(Path(tmp) / "missing-secret")
            self.assertEqual(code, 1)
            self.assertNotIn(tmp, json.dumps(report))

    def test_cli_preview_never_changes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "secret.json"
            contents = json.dumps(configuration(remotes=[destination()]))
            path.write_text(contents, encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = cli.main(["server-profile", "--backup-plan", str(path), "--format", "json"])
            report = json.loads(output.getvalue())
            self.assertEqual(code, 0)
            self.assertEqual(report["backup_plan"]["format"], "multiple-proposed")
            self.assertNotIn(str(path), output.getvalue())
            self.assertNotIn("LIFETXT_DRIVE_TARGET", output.getvalue())
            self.assertEqual(path.read_text(encoding="utf-8"), contents)

    def test_cli_invalid_plan_returns_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "secret.json"
            path.write_text("{}", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = cli.main(["server-profile", "--backup-plan", str(path), "--format", "json"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(output.getvalue())["status"], "invalid")


if __name__ == "__main__":
    unittest.main()
