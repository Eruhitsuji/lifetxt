import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from lifetxt import inbox, integration_state as state, mutation


class IntegrationStateTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.target = self.root / "life.txt"
        self.config = {"write_file": str(self.target)}
        self.mail = self.root / "example.eml"
        self.mail.write_bytes(
            b"Subject: Test message\r\nFrom: private@example.invalid\r\n\r\nprivate body"
        )
        self.profile = state.create_profile(self.config, "eml")["id"]

    def enable(self):
        return state.set_enabled(self.config, self.profile, True)["generation"]

    def stage(self, generation):
        return state.stage_local(self.config, self.profile, generation, str(self.mail))

    def test_disabled_then_explicit_stage_and_accept(self):
        with self.assertRaises(ValueError):
            self.stage(1)
        gen = self.enable()
        first = self.stage(gen)
        self.assertEqual(1, len(first["proposal_ids"]))
        self.assertFalse(self.target.exists())
        self.assertEqual(first["proposal_ids"], self.stage(gen)["proposal_ids"])
        self.assertTrue(self.stage(gen)["replayed"])
        listing = state.list_proposals(self.config, self.profile)
        self.assertNotIn("Test message", json.dumps(listing))
        review = state.list_proposals(self.config, self.profile, True)
        self.assertIn("Test message", json.dumps(review))
        result = state.accept_local(
            self.config, self.profile, gen, first["proposal_ids"][0]
        )
        self.assertTrue(result["applied"])
        self.assertIn("Test message", self.target.read_text())
        self.assertNotIn("private", self.target.read_text())
        _, _, metadata, queue = state._paths(self.config)
        self.assertNotIn("Test message", metadata.read_text())
        self.assertNotIn("private", queue.read_text())
        self.assertNotIn(str(self.mail), metadata.read_text())
        self.assertEqual(first["proposal_ids"], self.stage(gen)["proposal_ids"])
        with self.assertRaises(ValueError):
            state.accept_local(self.config, self.profile, gen, first["proposal_ids"][0])

    def test_generation_workspace_and_target_binding(self):
        gen = self.enable()
        candidate = self.stage(gen)["proposal_ids"][0]
        state.set_enabled(self.config, self.profile, False)
        with self.assertRaises(ValueError):
            state.accept_local(self.config, self.profile, gen, candidate)
        new_gen = self.enable()
        with self.assertRaises(ValueError):
            self.stage(gen)
        with self.assertRaises(ValueError):
            state.accept_local(self.config, self.profile, new_gen, candidate)
        other = dict(self.config, write_file=str(self.root / "other.txt"))
        self.assertEqual([], state.list_profiles(other))
        with self.assertRaises(ValueError):
            state.stage_local(other, self.profile, new_gen, str(self.mail))
        self.assertFalse(self.target.exists())
        self.assertFalse((self.root / "other.txt").exists())
        # Generic Inbox accept does not have the profile authority.
        _, target, _, queue = state._paths(self.config)
        with self.assertRaises(ValueError):
            inbox.accept(
                state._queue_config(self.config, target, queue), candidate, target
            )

    def test_profile_scope_uses_named_workspace_even_with_same_target(self):
        cfg = {
            "write_file": str(self.target),
            "_active_workspace": "a",
            "workspaces": {
                "a": {"sources": [str(self.target)], "write_file": str(self.target)},
                "b": {"sources": [str(self.target)], "write_file": str(self.target)},
            },
        }
        self.target.write_text("")
        first = state.create_profile(cfg, "eml")["id"]
        self.assertEqual([first], [r["id"] for r in state.list_profiles(cfg)])
        self.assertEqual([], state.list_profiles(dict(cfg, _active_workspace="b")))

    def test_receipt_failure_and_retry(self):
        gen = self.enable()
        _, _, metadata, queue = state._paths(self.config)
        original = mutation.atomic_write_bytes

        def fail(path, data):
            if Path(path) == metadata:
                raise OSError("injected metadata failure")
            return original(path, data)

        with patch("lifetxt.mutation.atomic_write_bytes", side_effect=fail):
            with self.assertRaises(OSError):
                self.stage(gen)
        previous = json.loads(queue.read_text())[0]["id"]
        result = self.stage(gen)
        self.assertEqual([previous], result["proposal_ids"])
        self.assertEqual(1, len(json.loads(queue.read_text())))
        self.assertFalse(self.target.exists())

    def test_concurrent_replay(self):
        gen = self.enable()
        with ThreadPoolExecutor(max_workers=4) as executor:
            rows = list(executor.map(self.stage, [gen] * 4))
        self.assertEqual(1, len({tuple(row["proposal_ids"]) for row in rows}))
        self.assertEqual(
            1, len(state.list_proposals(self.config, self.profile)["proposals"])
        )

    def test_receipt_without_queue_fails_closed(self):
        gen = self.enable()
        self.stage(gen)
        _, _, _, queue = state._paths(self.config)
        queue.unlink()
        with self.assertRaises(ValueError):
            self.stage(gen)
        self.assertFalse(queue.exists())

    def test_corrupt_profile_and_health_refused(self):
        gen = self.enable()
        with self.assertRaises(ValueError):
            state.create_profile(self.config, "apple-health-xml")
        _, _, metadata, queue = state._paths(self.config)
        metadata.write_text("{")
        with self.assertRaises(ValueError):
            self.stage(gen)
        self.assertEqual("{", metadata.read_text())
        self.assertFalse(queue.exists())

    @unittest.skipIf(os.name == "nt", "POSIX private permissions")
    def test_unsafe_state_permissions_refused(self):
        _, _, metadata, _ = state._paths(self.config)
        metadata.chmod(0o644)
        with self.assertRaises(ValueError):
            state.list_profiles(self.config)

    def test_explicit_reject_and_receipts(self):
        gen = self.enable()
        candidate = self.stage(gen)["proposal_ids"][0]
        self.assertEqual(
            [candidate], state.receipts(self.config, self.profile)[0]["proposal_ids"]
        )
        state.reject_local(self.config, self.profile, gen, candidate)
        self.assertEqual(
            "rejected",
            state.list_proposals(self.config, self.profile)["proposals"][0]["status"],
        )
        with self.assertRaises(ValueError):
            state.accept_local(self.config, self.profile, gen, candidate)
        self.assertFalse(self.target.exists())

    def test_capacity_refuses_before_staging(self):
        gen = self.enable()
        _, _, _, queue = state._paths(self.config)
        with patch("lifetxt.integration_state.MAX_RECEIPTS", 0):
            with self.assertRaises(ValueError):
                self.stage(gen)
        self.assertFalse(queue.exists())

    def test_multiple_items_explicit_revision_override(self):
        data = self.root / "two.txt"
        data.write_text('[ ] T "First"\n[ ] T "Second"\n')
        pid = state.create_profile(self.config, "life")["id"]
        gen = state.set_enabled(self.config, pid, True)["generation"]
        ids = state.stage_local(self.config, pid, gen, str(data))["proposal_ids"]
        state.accept_local(self.config, pid, gen, ids[0])
        with self.assertRaises(ValueError):
            state.accept_local(self.config, pid, gen, ids[1])
        review = state.list_proposals(self.config, pid, True)
        state.accept_local(self.config, pid, gen, ids[1], review["target_revision"])
        self.assertIn("First", self.target.read_text())
        self.assertIn("Second", self.target.read_text())
