import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from lifetxt import cli
from lifetxt.deployment_profile import plan_profile


class DeploymentProfileTests(unittest.TestCase):
    def config(self, root, **overrides):
        data = {
            "install_root": str(Path(root) / "install"),
            "data_root": str(Path(root) / "data"),
            "python": str(Path(root) / "venv" / "bin" / "python"),
            "service_user": "lifetxt",
            "service_group": "lifetxt",
            "systemd": {"unit_dir": str(Path(root) / "units")},
        }
        data.update(overrides)
        path = Path(root) / "server.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_catalog_distinguishes_preview_from_installation(self):
        report, _ = plan_profile(services=("email-notify", "ics-sync"))
        services = {item["id"]: item for item in report["options"]["services"]}
        self.assertIn("preview", services["email-notify"]["requirement"])
        self.assertIn("preview", services["ics-sync"]["requirement"])
        self.assertFalse(report["selection_applied"])

    def test_default_is_local_and_does_not_start_services(self):
        with mock.patch("subprocess.run", side_effect=AssertionError("process")), mock.patch(
            "socket.create_connection", side_effect=AssertionError("network")
        ):
            report, code = plan_profile()
        self.assertEqual(code, 0)
        self.assertEqual(report["mode"], "beginner-local")
        self.assertTrue(report["read_only"])
        self.assertIn("backup", report["operations"])
        self.assertIn("no off-host", report["backup"])
        self.assertTrue(all(not f["automatic_setup"] for f in report["optional_features"]))

    def test_invalid_and_unsupported_modes(self):
        for mode in ("cloud-vm", "team"):
            report, code = plan_profile(mode)
            self.assertEqual((report["status"], code), ("unsupported", 1))
        report, code = plan_profile("secret-unknown")
        self.assertEqual((report["status"], code), ("invalid", 1))
        self.assertNotIn("secret-unknown", json.dumps(report))
        self.assertEqual(plan_profile("beginner-local", "ignored")[1], 1)
        self.assertEqual(plan_profile("dedicated-ubuntu")[0]["status"], "config-required")

    def test_dedicated_plan_does_not_apply_or_check_health(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.config(tmp, health_url="https://secret.example/token")
            before = set(Path(tmp).iterdir())
            with mock.patch("lifetxt.server_init.apply_plan", side_effect=AssertionError("apply")), mock.patch(
                "subprocess.run", side_effect=AssertionError("process")
            ), mock.patch("socket.create_connection", side_effect=AssertionError("network")):
                report, code = plan_profile("dedicated-ubuntu", path)
            self.assertEqual(code, 0, report)
            self.assertGreater(report["artifacts"]["create"], 0)
            self.assertGreater(report["planned_health_checks"], 0)
            self.assertNotIn("secret.example", json.dumps(report))
            self.assertNotIn(tmp, json.dumps(report))
            self.assertEqual(before, set(Path(tmp).iterdir()))

    def test_conflicting_and_identical_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.config(tmp)
            target = Path(tmp) / "data" / "life.txt"
            target.parent.mkdir()
            target.write_text("", encoding="utf-8")
            report, code = plan_profile("dedicated-ubuntu", path)
            self.assertEqual(code, 0, report)
            self.assertGreater(report["artifacts"]["no-op"], 0)
            target.write_text("private content", encoding="utf-8")
            report, code = plan_profile("dedicated-ubuntu", path)
            self.assertEqual((report["status"], code), ("conflict", 1))
            self.assertNotIn("private content", json.dumps(report))
            self.assertEqual(target.read_text(), "private content")

    def test_artifact_summary_and_migration_are_private_and_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = self.config(tmp)
            target = Path(tmp) / "data" / "life.txt"
            target.parent.mkdir()
            target.write_text("private data", encoding="utf-8")
            with mock.patch("lifetxt.server_init.apply_plan", side_effect=AssertionError("apply")), mock.patch(
                "subprocess.run", side_effect=AssertionError("process")
            ):
                report, code = plan_profile("dedicated-ubuntu", config)
            self.assertEqual(code, 1)
            self.assertEqual(report["artifact_changes"]["file"]["conflict"], 1)
            self.assertFalse(report["migration_automatic"])
            self.assertEqual(len(report["migration_plan"]), 4)
            self.assertNotIn(tmp, json.dumps(report))
            self.assertNotIn("private data", json.dumps(report))
            self.assertEqual(target.read_text(), "private data")

    def test_invalid_config_and_symlink_are_safe(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "private-secret.json"
            path.write_text("{invalid", encoding="utf-8")
            report, code = plan_profile("dedicated-ubuntu", path)
            self.assertEqual((report["status"], code), ("invalid", 1))
            self.assertNotIn(str(path), json.dumps(report))
            path = self.config(tmp)
            target = Path(tmp) / "data" / "life.txt"
            target.parent.mkdir()
            try:
                target.symlink_to(path)
            except OSError:
                self.skipTest("Symlink creation is unavailable")
            report, code = plan_profile("dedicated-ubuntu", path)
            self.assertEqual((report["status"], code), ("conflict", 1))

    def test_cli_text_json_and_exit_codes(self):
        for args, expected in (
            (["server-profile"], 0),
            (["server-profile", "--format", "json"], 0),
            (["server-profile", "--mode", "team", "--format", "json"], 1),
        ):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = cli.main(args)
            self.assertEqual(code, expected)
            self.assertTrue(out.getvalue())
            if "json" in args:
                self.assertTrue(json.loads(out.getvalue())["read_only"])


    def test_option_selection_is_guidance_and_preserves_defaults(self):
        report, code = plan_profile(
            backups=("drive", "s3", "drive"), services=("email-notify", "ics-sync")
        )
        self.assertEqual(code, 0)
        self.assertFalse(report["selection_applied"])
        self.assertTrue(report["requires_separate_configuration"])
        selected = {
            group: [item["id"] for item in entries if item["selected"]]
            for group, entries in report["options"].items()
        }
        self.assertEqual(selected["backup"], ["drive", "s3"])
        self.assertEqual(selected["services"], ["email-notify", "ics-sync"])
        self.assertTrue(any("one remote" in warning for warning in report["warnings"]))
        self.assertTrue(any("watcher" in warning for warning in report["warnings"]))
        default, _ = plan_profile()
        self.assertFalse(default["requires_separate_configuration"])

    def test_access_and_invalid_selections(self):
        for access in ("lan-https", "vpn-https", "public-https"):
            report, code = plan_profile(access=access)
            self.assertEqual((report["status"], code), ("migration-required", 1))
        report, code = plan_profile("dedicated-ubuntu", access="public-https")
        self.assertEqual((report["status"], code), ("config-required", 1))
        self.assertTrue(any("human security approval" in w for w in report["warnings"]))
        self.assertEqual(plan_profile(proxy="nginx")[1], 1)
        self.assertEqual(plan_profile(access="ssh-tunnel")[1], 0)
        for kwargs in ({"access": "secret"}, {"proxy": "secret"},
                       {"backups": ("secret",)}, {"services": ("secret",)}):
            report, code = plan_profile(**kwargs)
            self.assertEqual((report["status"], code), ("invalid", 1))
            self.assertNotIn("secret", json.dumps(report))

    def test_cli_repeated_options(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main([
                "server-profile", "--mode", "dedicated-ubuntu",
                "--access", "vpn-https", "--proxy", "nginx",
                "--backup", "drive", "--backup", "s3",
                "--enable", "email-report", "--enable", "ics-sync",
                "--format", "json",
            ])
        report = json.loads(out.getvalue())
        self.assertEqual((report["status"], code), ("config-required", 1))
        self.assertFalse(report["selection_applied"])
        self.assertTrue(any(x["selected"] and x["id"] == "nginx"
                            for x in report["options"]["proxy"]))


if __name__ == "__main__":
    unittest.main()
