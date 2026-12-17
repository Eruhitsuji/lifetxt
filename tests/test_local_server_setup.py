"""Regression coverage for the beginner Linux server helper."""

import shutil
import socket
import sys
import subprocess
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts import local_server as local


def _result(stdout="", *, code=0, stderr=""):
    return subprocess.CompletedProcess([], code, stdout, stderr)


@unittest.skipUnless(sys.platform == "linux", "requires Linux directory permissions")
class LocalServerSetupTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.workspace = self.root / "life % data"
        self.environment = self.root / "Web runtime"
        self.unit = self.root / "systemd/user" / local.UNIT
        self.systemctl = stack.enter_context(patch.object(local, "_systemctl"))
        self.install = stack.enter_context(patch.object(local, "_install_runtime"))
        self.health = stack.enter_context(patch.object(local, "_wait_for_health"))
        self.systemctl.side_effect = self.systemctl_result
        with socket.socket() as sock:
            sock.bind((local.HOST, 0))
            self.port = sock.getsockname()[1]

    def systemctl_result(self, action, *args):
        if action == "show":
            state = f"FragmentPath={self.unit}\nLoadState=loaded\n"
            if self.unit.exists():
                return _result(state)
            return _result("FragmentPath=\nLoadState=not-found\n", code=1)
        if action == "is-active":
            return _result(code=3)
        return _result()

    def setup_service(self):
        return local.setup(self.environment, self.workspace, self.unit, self.port)

    def test_first_start_and_retry_keep_workspace_and_unit(self):
        url = self.setup_service()
        self.assertEqual(url, f"http://127.0.0.1:{self.port}/")
        self.health.assert_called_with(url)
        self.install.assert_called_with(self.environment)
        self.assertEqual(self.workspace.joinpath(".lifetxt.json").read_bytes(), b"{}\n")
        self.assertEqual(self.workspace.joinpath("life.txt").read_bytes(), b"")
        unit_contents = self.unit.read_text()
        self.assertIn(f"--host 127.0.0.1 --port {self.port}", unit_contents)
        self.assertIn(
            "WorkingDirectory=" + str(self.workspace).replace("%", "%%"), unit_contents
        )
        self.assertIn("WantedBy=default.target", unit_contents)
        self.assertIn("UMask=0077", unit_contents)
        self.assertEqual(
            [call.args[0] for call in self.systemctl.call_args_list],
            ["show", "is-active", "daemon-reload", "enable"],
        )
        self.workspace.joinpath("life.txt").write_bytes(b"[ ] T Keep_me\n")
        self.workspace.joinpath(".lifetxt.json").write_bytes(b'{"web": {}}\n')
        self.setup_service()
        self.assertEqual(
            self.workspace.joinpath("life.txt").read_bytes(), b"[ ] T Keep_me\n"
        )
        self.assertEqual(
            self.workspace.joinpath(".lifetxt.json").read_bytes(), b'{"web": {}}\n'
        )
        self.assertEqual(self.unit.read_text(), unit_contents)

    def test_conflicting_unit_is_rejected_before_install(self):
        self.unit.parent.mkdir(parents=True)
        self.unit.write_text("user managed service")
        with self.assertRaisesRegex(RuntimeError, "Existing service differs"):
            self.setup_service()
        self.assertEqual(self.unit.read_text(), "user managed service")
        self.assertFalse(self.workspace.exists())
        self.install.assert_not_called()

    def test_missing_user_bus_is_reported_before_install(self):
        self.systemctl.side_effect = None
        self.systemctl.return_value = _result(code=1, stderr="Failed to connect to bus")
        with self.assertRaisesRegex(RuntimeError, "Failed to connect to bus"):
            self.setup_service()
        self.install.assert_not_called()

    def test_busy_port_is_reported_before_install(self):
        with socket.socket() as listener:
            listener.bind((local.HOST, 0))
            self.port = listener.getsockname()[1]
            listener.listen()
            with self.assertRaisesRegex(RuntimeError, "Free the port"):
                self.setup_service()
        self.install.assert_not_called()

    @unittest.skipUnless(shutil.which("systemd-analyze"), "requires systemd-analyze")
    def test_systemd_accepts_paths_with_spaces_and_specifiers(self):
        self.environment = self.root / 'Web "$%" runtime'
        self.setup_service()
        executable = self.environment / "bin/lifetxt"
        executable.parent.mkdir()
        executable.symlink_to(shutil.which("true"))
        result = subprocess.run(
            ["systemd-analyze", "verify", str(self.unit)],
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_running_service_is_resumed_after_backup_or_copy_failure(self):
        self.workspace.mkdir(mode=0o700)
        data = self.workspace / "life.txt"
        data.write_text("[ ] T Keep_me\n")
        self.workspace.joinpath("attachments").mkdir()
        self.workspace.joinpath("attachments/example.txt").write_text("example")
        self.systemctl.side_effect = [_result("active\n"), _result(), _result()]
        destination = self.root / "backups"
        saved = local.backup(self.workspace, destination)
        self.assertEqual(saved.joinpath("life.txt").read_text(), data.read_text())
        self.assertEqual(
            saved.joinpath("attachments/example.txt").read_text(), "example"
        )
        self.assertEqual(
            [call.args[0] for call in self.systemctl.call_args_list],
            ["show", "stop", "start"],
        )

        self.systemctl.reset_mock()
        self.systemctl.side_effect = [_result("active\n"), _result(), _result()]
        with patch.object(local.shutil, "copytree", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                local.backup(self.workspace, destination)
        self.assertEqual(list(destination.iterdir()), [saved])
        self.assertEqual(self.systemctl.call_args.args, ("start", local.UNIT))

    def test_inactive_service_stays_stopped_after_backup(self):
        self.workspace.mkdir(mode=0o700)
        self.workspace.joinpath("life.txt").touch()
        self.systemctl.side_effect = [_result("inactive\n")]
        local.backup(self.workspace, self.root / "backups")
        self.systemctl.assert_called_once_with(
            "show", "--property=ActiveState", "--value", local.UNIT
        )

    def test_setup_rejects_a_shared_workspace_without_changing_its_mode(self):
        self.workspace.mkdir()
        self.workspace.chmod(0o755)
        self.workspace.joinpath("life.txt").write_text("[ ] T Keep_me\n")
        with self.assertRaisesRegex(RuntimeError, "chmod 700"):
            self.setup_service()
        self.assertEqual(self.workspace.stat().st_mode & 0o777, 0o755)
        self.assertEqual(
            self.workspace.joinpath("life.txt").read_text(), "[ ] T Keep_me\n"
        )
        self.install.assert_not_called()

    def test_setup_rejects_a_symlinked_runtime_before_installing(self):
        other = self.root / "other"
        other.mkdir(mode=0o700)
        self.environment.symlink_to(other, target_is_directory=True)
        with self.assertRaisesRegex(RuntimeError, "real directory"):
            self.setup_service()
        self.install.assert_not_called()
        self.assertEqual(list(other.iterdir()), [])

    def test_other_owner_is_rejected(self):
        with (
            patch.object(
                Path, "lstat", return_value=SimpleNamespace(st_uid=123, st_mode=0o40700)
            ),
            patch.object(local.os, "geteuid", return_value=456),
        ):
            with self.assertRaisesRegex(RuntimeError, "belong to the current user"):
                local._owned_directory(self.workspace)

    def test_backup_rejects_exposed_or_symlinked_destination_before_service_calls(self):
        self.workspace.mkdir(mode=0o700)
        self.workspace.joinpath("life.txt").touch()
        shared = self.root / "shared"
        shared.mkdir()
        shared.chmod(0o755)
        linked = self.root / "linked"
        linked.symlink_to(shared, target_is_directory=True)
        for destination, message in ((shared, "chmod 700"), (linked, "real directory")):
            with self.subTest(destination=destination):
                with self.assertRaisesRegex(RuntimeError, message):
                    local.backup(self.workspace, destination)
        self.systemctl.assert_not_called()
        self.assertEqual(list(shared.iterdir()), [])
