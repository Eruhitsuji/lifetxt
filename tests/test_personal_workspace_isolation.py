import copy
import os
from pathlib import Path
import tempfile
import unittest

from lifetxt.collaboration import validate_personal_workspaces, resolve_membership
from lifetxt.remote_access import RemoteAccessError


class PersonalWorkspaceIsolationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.personal = self.root / "personal.txt"
        self.shared = self.root / "shared.txt"
        self.personal.touch()
        self.shared.touch()
        self.config = {
            "remote": {"principals": [{"id": "alice"}, {"id": "bob"}]},
            "workspaces": {
                "personal": {"sources": [str(self.personal)], "personal_owner": "alice",
                             "collaboration": {"members": {"alice": {"role": "owner"}}}},
                "team": {"sources": [str(self.shared)],
                         "collaboration": {"members": {"bob": {"role": "owner"}}}},
            },
        }

    def test_separate_and_nonmember(self):
        validate_personal_workspaces(self.config)
        with self.assertRaises(RemoteAccessError):
            resolve_membership(self.config, {"id": "bob", "scopes": ["read"]}, "personal")

    def test_duplicate_path(self):
        self.config["workspaces"]["team"]["sources"] = [str(self.personal)]
        with self.assertRaises(RemoteAccessError):
            validate_personal_workspaces(self.config)

    def test_hardlink(self):
        self.shared.unlink()
        os.link(self.personal, self.shared)
        with self.assertRaises(RemoteAccessError):
            validate_personal_workspaces(self.config)

    def test_symlink(self):
        self.shared.unlink()
        try:
            self.shared.symlink_to(self.personal)
        except OSError:
            self.skipTest("symlinks unavailable")
        with self.assertRaises(RemoteAccessError):
            validate_personal_workspaces(self.config)

    def test_extra_member_rejected(self):
        self.config["workspaces"]["personal"]["collaboration"]["members"]["bob"] = {"role": "viewer"}
        with self.assertRaises(RemoteAccessError):
            validate_personal_workspaces(self.config)

    def test_legacy_unchanged(self):
        config = copy.deepcopy(self.config)
        del config["workspaces"]["personal"]["personal_owner"]
        validate_personal_workspaces(config)

    def test_web_rejects_mismatched_paths_and_missing_auth(self):
        try:
            from lifetxt import bootstrap_legacy_surfaces
            bootstrap_legacy_surfaces()
            from lifetxt.webapp import create_app
            import fastapi
        except ImportError:
            self.skipTest("Web extras unavailable")
        self.config["default_workspace"] = "personal"
        with self.assertRaises(RuntimeError):
            create_app(paths=[str(self.personal)], config=self.config)
        self.config["remote"]["enabled"] = True
        with self.assertRaises(RuntimeError):
            create_app(paths=[str(self.shared)], config=self.config)
