import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from lifetxt._email_watcher_plan import _email_watcher_plan, _WatcherPlanError
from lifetxt.notifier import watch_notifications


def options(**overrides):
    values = {
        "enabled": True,
        "data_root": "/srv/lifetxt",
        "executable": "/opt/lifetxt/bin/lifetxt",
        "input_path": "/srv/lifetxt/life.txt",
        "application_config": "/srv/lifetxt/.lifetxt.json",
        "environment_file": "/etc/lifetxt/notify.env",
        "service_user": "lifetxt",
        "service_group": "lifetxt",
    }
    values.update(overrides)
    return values


class EmailWatcherPlanTests(unittest.TestCase):
    def test_disabled_is_empty(self):
        self.assertEqual(
            _email_watcher_plan(),
            {"status": "disabled", "steps": [], "apply_allowed": False},
        )

    def test_plan_is_pure_and_hardened(self):
        with mock.patch("builtins.open", side_effect=AssertionError("file access")), mock.patch(
            "subprocess.run", side_effect=AssertionError("process access")
        ), mock.patch("os.getenv", side_effect=AssertionError("environment access")):
            plan = _email_watcher_plan(**options(interval=45))
        self.assertFalse(plan["apply_allowed"])
        directory, unit = plan["steps"]
        self.assertEqual(directory["mode"], "0700")
        self.assertFalse(unit["overwrite"])
        content = unit["content"]
        for expected in (
            "EnvironmentFile=/etc/lifetxt/notify.env",
            "notify /srv/lifetxt/life.txt --config /srv/lifetxt/.lifetxt.json --watch --email",
            "--interval 45",
            "StateDirectoryMode=0700",
            "Restart=on-failure",
            "NoNewPrivileges=true",
            "ProtectSystem=strict",
            "StandardOutput=null",
            "StandardError=null",
        ):
            self.assertIn(expected, content)
        self.assertIn("--email-to-env LIFETXT_NOTIFY_TO", content)
        self.assertNotIn("@", content)
        self.assertNotIn("SMTP_PASS=", json.dumps(plan))
        self.assertIn("verify-unit-ownership-and-conflicts", plan["preconditions"])

    def test_injection_and_unsafe_paths_rejected_without_echo(self):
        for field, value in (
            ("data_root", "/srv/../secret"),
            ("input_path", "/srv/a\nExecStart=/bin/evil"),
            ("application_config", "/srv/%h/config"),
            ("environment_file", "/etc/$SECRET"),
            ("executable", "lifetxt"),
            ("executable", "/home/user/bin/lifetxt"),
            ("service_user", "root"),
            ("service_group", "bad;name"),
            ("interval", True),
            ("interval", 0),
            ("interval", 86401),
            ("enabled", "true"),
        ):
            with self.subTest(field=field, value=value):
                with self.assertRaises(_WatcherPlanError) as caught:
                    _email_watcher_plan(**options(**{field: value}))
                self.assertNotIn("SECRET", str(caught.exception))
                self.assertNotIn("ExecStart", str(caught.exception))

    def test_delivery_failure_leaves_state_for_retry(self):
        records = [{"notification_id": "one", "title": "test"}]
        delivered = []

        def fail(_records):
            raise RuntimeError("SMTP unavailable")

        with tempfile.TemporaryDirectory() as directory:
            state = str(Path(directory) / "seen.json")
            with self.assertRaises(RuntimeError):
                watch_notifications(
                    lambda: records, deliver=fail, once=True,
                    state_file=state, output=io.StringIO(),
                )
            self.assertFalse(Path(state).exists())
            for _ in range(2):
                watch_notifications(
                    lambda: records, deliver=lambda batch: delivered.extend(batch),
                    once=True, state_file=state, output=io.StringIO(),
                )
            self.assertEqual(delivered, records)

    def test_state_write_failure_can_repeat_delivery(self):
        records = [{"notification_id": "one", "title": "test"}]
        delivered = []
        with tempfile.TemporaryDirectory() as directory:
            state = str(Path(directory) / "seen.json")
            arguments = {
                "deliver": lambda batch: delivered.extend(batch),
                "once": True, "state_file": state, "output": io.StringIO(),
            }
            with mock.patch("lifetxt.notifier.save_notification_state", side_effect=OSError):
                with self.assertRaises(OSError):
                    watch_notifications(lambda: records, **arguments)
            watch_notifications(lambda: records, **arguments)
            self.assertEqual(delivered, records + records)

    def test_existing_unit_is_never_overwritten(self):
        with self.assertRaises(_WatcherPlanError):
            _email_watcher_plan(
                **options(existing_units=["lifetxt-email-notify.service"])
            )
        self.assertEqual(
            _email_watcher_plan(**options(existing_units=["other.service"]))["status"],
            "planned",
        )


if __name__ == "__main__":
    unittest.main()
