"""Signing configuration and verification boundaries for Desktop preflight."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import release_preflight_desktop as desktop  # noqa: E402


class DesktopSigningTests(unittest.TestCase):
    def test_windows_requires_thumbprint(self):
        for value in ("", "abc", "g" * 40, "a" * 41):
            with self.subTest(value=value), self.assertRaises(ValueError):
                desktop.signing_config(
                    "desktop-windows-x86_64", {"DESKTOP_SIGNING_THUMBPRINT": value}
                )
        config = desktop.signing_config(
            "desktop-windows-x86_64", {"DESKTOP_SIGNING_THUMBPRINT": "A" * 40}
        )
        self.assertEqual(config["bundle"]["windows"]["digestAlgorithm"], "sha256")
        self.assertEqual(config["bundle"]["windows"]["certificateThumbprint"], "A" * 40)

    def test_mac_uses_ad_hoc_and_linux_is_unchanged(self):
        self.assertEqual(
            desktop.signing_config("desktop-macos-arm64", {})["bundle"]["macOS"]
            ["signingIdentity"],
            "-",
        )
        self.assertEqual(desktop.signing_config("desktop-linux-x86_64", {}), {})

    def test_missing_native_outputs_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            for target in ("desktop-windows-x86_64", "desktop-macos-arm64"):
                with self.subTest(target=target), self.assertRaises(ValueError):
                    desktop.verify_self_signatures(Path(tmp), target)

    def test_mac_rejects_non_ad_hoc_signature(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "desktop/src-tauri/target/release/bundle/macos/Test.app").mkdir(
                parents=True
            )
            result = subprocess.CompletedProcess([], 0, stdout="", stderr="Authority=Test")
            with (
                patch.object(desktop.subprocess, "run", return_value=result),
                self.assertRaises(ValueError),
            ):
                desktop.verify_self_signatures(work, "desktop-macos-arm64")

    def test_windows_verifies_core_and_each_installer(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            release = work / "desktop/src-tauri/target/release"
            (release / "bundle/nsis").mkdir(parents=True)
            (release / "bundle/msi").mkdir(parents=True)
            runtime = desktop.runtime_path(work, "desktop-windows-x86_64")
            runtime.parent.mkdir(parents=True)
            (release / "lifetxt_desktop.exe").touch()  # Tauri restores this unsigned file.
            paths = [
                runtime,
                release / "bundle/msi/setup.msi",
                release / "bundle/nsis/setup.exe",
            ]
            for path in paths:
                path.touch()
            with patch.object(desktop.subprocess, "run") as run:
                desktop.verify_self_signatures(work, "desktop-windows-x86_64")
            self.assertEqual(run.call_count, len(paths))
            self.assertEqual(
                [call.args[0][-1] for call in run.call_args_list],
                [str(path) for path in paths],
            )
            self.assertTrue(all(call.kwargs["check"] for call in run.call_args_list))
            runtime.unlink()
            with self.assertRaisesRegex(ValueError, "missing signed Windows files"):
                desktop.verify_self_signatures(work, "desktop-windows-x86_64")


if __name__ == "__main__":
    unittest.main()
