import argparse
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from lifetxt import cli, server_init


class ServerInitEmailTests(unittest.TestCase):
    def config(self, root, **settings):
        root = Path(root)
        data = {
            "install_root": str(root / "source"), "data_root": str(root / "data"),
            "python": str(root / "venv/bin/python"),
            "service_user": "lifetxt", "service_group": "lifetxt",
            "systemd": {"unit_dir": str(root / "units"), "enable": True},
            "email_notify": {"enabled": True, "environment_file": str(root / "private.env"),
                             **settings},
        }
        path = root / "server.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return server_init.load_config(path)

    @unittest.skipUnless(os.name == "posix", "Ubuntu filesystem integration")
    def test_opt_in_plan_and_update_units(self):
        with tempfile.TemporaryDirectory() as root:
            config = self.config(root, smtp_port=587)
            with mock.patch("subprocess.run", side_effect=AssertionError("process")):
                plan = server_init.run_server_init(config)
            unit = next(s for s in plan["steps"] if s.get("path", "").endswith("email-notify.service"))
            self.assertIn("--email-to-env LIFETXT_NOTIFY_TO", unit["content"])
            self.assertIn("StateDirectoryMode=0700", unit["content"])
            self.assertIn("--smtp-verify-tls", unit["content"])
            self.assertIn("--smtp-port 587", unit["content"])
            self.assertIn("lifetxt-email-notify.service", server_init._managed_service_units(config))
            self.assertFalse((Path(root) / "units").exists())
            self.assertTrue(any(s.get("name") == "systemd:enable:lifetxt-email-notify.service"
                                for s in plan["steps"]))

    @unittest.skipUnless(os.name == "posix", "Ubuntu filesystem integration")
    def test_apply_requires_private_environment_before_any_commands(self):
        with tempfile.TemporaryDirectory() as root:
            config = self.config(root)
            env = Path(root) / "private.env"
            with mock.patch("lifetxt.server_update._run") as run:
                with self.assertRaises(server_init.ServerInitError):
                    server_init.run_server_init(config, yes=True)
                env.write_text("LIFETXT_NOTIFY_TO=private@example.com", encoding="utf-8")
                env.chmod(0o644)
                with self.assertRaises(server_init.ServerInitError):
                    server_init.run_server_init(config, yes=True)
                run.assert_not_called()
            env.chmod(0o600)
            server_init._check_email_environment(env)

    @unittest.skipUnless(os.name == "posix", "Ubuntu filesystem integration")
    def test_conflicts_and_explicit_disable(self):
        with tempfile.TemporaryDirectory() as root:
            config = self.config(root)
            plan = server_init.build_plan(config)
            step = next(s for s in plan["steps"] if s.get("path", "").endswith("email-notify.service"))
            path = Path(step["path"])
            path.parent.mkdir()
            path.write_text(step["content"], encoding="utf-8")
            self.assertEqual(server_init.annotate_plan(server_init.build_plan(config))["conflicts"], [])
            disabled = self.config(root, enabled=False, disable_existing=True)
            commands = [s for s in server_init.build_plan(disabled)["steps"] if s.get("verify_unit")]
            self.assertEqual([s["argv"][-2] for s in commands], ["stop", "disable"])
            path.write_text("unrecognized", encoding="utf-8")
            with self.assertRaises(server_init.ServerInitError):
                server_init.build_plan(disabled)
            with mock.patch("lifetxt.server_update._run") as run:
                with self.assertRaises(server_init.ServerInitError):
                    server_init.apply_plan({"steps": commands})
                run.assert_not_called()

    @unittest.skipUnless(os.name == "posix", "Ubuntu filesystem integration")
    def test_invalid_and_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            for settings in ({"interval": True}, {"smtp_port": 0}, {"enabled": "yes"},
                             {"disable_existing": True}, {"environment_file": "/etc/%h"}):
                with self.subTest(settings=settings), self.assertRaises(server_init.ServerInitError):
                    self.config(root, **settings)
            config = self.config(root)
            directory = Path(root) / "units"
            directory.mkdir()
            (directory / "lifetxt-email-notify.service").symlink_to(Path(root) / "missing")
            with self.assertRaises(server_init.ServerInitError):
                server_init.build_plan(config)

    def test_target_paths_are_posix_on_every_host(self):
        config = {
            "data_root": "/srv/lifetxt", "python": "/opt/lifetxt/bin/python",
            "service_user": "lifetxt", "service_group": "lifetxt",
            "systemd": {"enabled": True, "install_units": True, "unit_dir": "/etc/systemd/system"},
            "email_notify": {"enabled": True, "disable_existing": False,
                             "environment_file": "/etc/lifetxt/notify.env", "interval": 30},
        }
        with mock.patch("os.path.abspath", side_effect=AssertionError("host path resolution")):
            server_init._validate_email_notify_config(config, "<test>")
            config["email_notify"]["environment_file"] = "/srv/lifetxt/notify.env"
            with self.assertRaises(server_init.ServerInitError):
                server_init._validate_email_notify_config(config, "<test>")
            config["email_notify"]["environment_file"] = "/srv/lifetxt-other/notify.env"
            server_init._validate_email_notify_config(config, "<test>")

    @unittest.skipUnless(os.name == "posix", "Ubuntu filesystem integration")
    def test_start_checks_service_account_access_before_systemd(self):
        with tempfile.TemporaryDirectory() as root:
            config = self.config(root)
            config["systemd"]["start"] = True
            plan = server_init.build_plan(config)
            access = next(s for s in plan["steps"] if s["kind"] == "email_access")
            self.assertIn(["-r", server_init._application_config_path(config)], access["checks"])
            self.assertLess(plan["steps"].index(access), next(
                i for i, s in enumerate(plan["steps"])
                if s.get("name", "").startswith("systemd:enable:")))
            with mock.patch("lifetxt.server_update._run") as run:
                run.return_value.returncode = 1
                with self.assertRaisesRegex(server_init.ServerInitError, "cannot access"):
                    server_init.apply_plan({"steps": [access, {
                        "kind": "command", "name": "start", "argv": ["systemctl", "start"]
                    }]})
                self.assertEqual(run.call_count, 1)
                self.assertEqual(run.call_args.args[0][:6],
                                 ["/usr/sbin/runuser", "-u", "lifetxt", "-g", "lifetxt", "--"])
                run.return_value.returncode = 0
                run.reset_mock()
                server_init._check_email_service_access(access)
                self.assertEqual(run.call_count, len(access["checks"]))
            config["systemd"]["start"] = False
            self.assertFalse(any(s["kind"] == "email_access" for s in
                                 server_init.build_plan(config)["steps"]))

    def test_access_check_unavailable_fails_closed(self):
        with mock.patch("lifetxt.server_update._run",
                        side_effect=server_init.server_update.ServerUpdateError("missing", step="test")):
            with self.assertRaisesRegex(server_init.ServerInitError, "Cannot verify"):
                server_init._check_email_service_access({
                    "user": "lifetxt", "group": "lifetxt", "checks": [["-r", "/srv/config"]]
                })

    def test_verified_smtp_uses_a_validating_context(self):
        import ssl

        from lifetxt.mail_delivery import _deliver_smtp_message

        with mock.patch("smtplib.SMTP") as smtp:
            client = smtp.return_value.__enter__.return_value
            _deliver_smtp_message(mock.Mock(), ["test@example.com"], "host", "user", "pass",
                                  verify_tls=True)
            context = client.starttls.call_args.kwargs["context"]
            self.assertTrue(context.check_hostname)
            self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
            client.login.assert_called_once()

    def test_recipient_environment_never_appears_in_unit(self):
        args = argparse.Namespace(email_to_env="LIFETXT_NOTIFY_TO", dry_run=True)
        records = [{"notification_id": "one", "title": "test"}]
        with mock.patch.dict(os.environ, {"LIFETXT_NOTIFY_TO": "private@example.com"}):
            output = io.StringIO()
            self.assertTrue(cli._send_notification_email_batch(
                records, "self", args, {}, output=output))
        args.email_to_env = "BAD;NAME"
        with self.assertRaises(ValueError):
            cli._send_notification_email_batch(records, "self", args, {}, output=io.StringIO())
