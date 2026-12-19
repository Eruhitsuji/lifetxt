import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from lifetxt._deployment_integration import _integration_preview


class DeploymentIntegrationTests(unittest.TestCase):
    def test_composed_preview_redacts_paths_and_never_applies(self):
        declarations = {
            "email": {
                "data_root": "/srv/private-data", "executable": "/opt/lifetxt/bin/lifetxt",
                "input_path": "/srv/private-data/life.txt",
                "application_config": "/srv/private-data/config.json",
                "environment_file": "/etc/lifetxt/private.env",
                "service_user": "lifetxt", "service_group": "lifetxt",
            },
            "ics": {
                "data_root": "/srv/private-data", "executable": "/opt/lifetxt/bin/lifetxt",
                "environment_file": "/etc/lifetxt/private.env",
                "service_user": "lifetxt", "service_group": "lifetxt",
                "feeds": [{"name": "work", "url_env": "PRIVATE_ICS_URL",
                           "interval_minutes": 30, "tags": ["work"], "timezone": "UTC"}],
            },
            "backup": {"backup_schedule": {"remotes": [
                {"name": "drive", "backend": "rclone", "target_env": "PRIVATE_TARGET"}
            ]}},
        }
        result = _integration_preview(declarations, access="loopback", proxy="none",
                                      services=["email-notify", "ics-sync"])
        self.assertFalse(result["apply_allowed"])
        self.assertEqual(result["ics"]["feed_count"], 1)
        self.assertEqual(result["email"]["artifact_count"], 2)
        self.assertNotIn("private", json.dumps(result).lower())

    def test_selection_and_connection_fail_closed(self):
        with self.assertRaises(ValueError):
            _integration_preview({}, access="loopback", proxy="none", services=["ics-sync"])
        with self.assertRaises(ValueError):
            _integration_preview({"email": {}}, access="loopback", proxy="none", services=[])
        result = _integration_preview({}, access="vpn-https", proxy="nginx", services=[])
        self.assertEqual(result["status"], "blocked")
        result = _integration_preview({"connection": {"config": {}, "facts": {}}},
                                      access="vpn-https", proxy="nginx", services=[])
        self.assertEqual(result["connection"]["status"], "blocked")

    def test_cli_rejects_duplicate_keys_without_echo(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.json"
            path.write_text('{"secret":1,"secret":2}', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "lifetxt", "server-profile", "--integration-plan",
                 str(path), "--format", "json"], capture_output=True, text=True, check=False
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("secret", result.stdout + result.stderr)
            self.assertEqual(json.loads(result.stdout)["integration"]["status"], "invalid")

    def test_cli_dedicated_preview_is_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            server = root / "server.json"
            server.write_text(json.dumps({
                "install_root": str(root / "install"), "data_root": str(root / "data"),
                "python": str(root / "venv" / "bin" / "python"),
                "service_user": "lifetxt", "service_group": "lifetxt",
                "systemd": {"unit_dir": str(root / "units")},
            }), encoding="utf-8")
            plan = root / "plan.json"
            plan.write_text('{"connection":{"config":{},"facts":{}}}', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "lifetxt", "server-profile", "--mode", "dedicated-ubuntu",
                 "--server-config", str(server), "--integration-plan", str(plan), "--format", "json"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertFalse(json.loads(result.stdout)["integration"]["apply_allowed"])
            self.assertEqual(set(root.iterdir()), {server, plan})
