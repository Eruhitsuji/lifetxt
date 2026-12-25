from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from lifetxt import inbox, mutation
from lifetxt import write_operations


class InboxRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        self.target = root / "life.txt"
        self.store = root / "proposals.json"
        self.config = {
            "write_file": str(self.target),
            "inbox": {"proposals_file": str(self.store)},
        }
        self.pid = inbox.stage_create(self.config, "Once")["id"]

    def accept(self):
        return inbox.accept(self.config, self.pid, str(self.target))

    def interrupted_after_append(self):
        original = mutation.atomic_write_bytes

        def fail(path, data):
            if Path(path) == self.store and self.target.exists():
                raise OSError("injected finalization failure")
            return original(path, data)

        with patch("lifetxt.mutation.atomic_write_bytes", side_effect=fail):
            with self.assertRaises(OSError):
                self.accept()

    def test_reconcile_after_target_commit_without_duplicate(self):
        self.interrupted_after_append()
        original = self.target.read_bytes()
        self.assertEqual("pending", inbox.get_proposal(self.config, self.pid)["status"])
        self.assertIn("acceptance_intent", inbox.get_proposal(self.config, self.pid))
        result = self.accept()
        self.assertTrue(result["recovered"])
        self.assertEqual(original, self.target.read_bytes())
        self.assertEqual(
            "accepted", inbox.get_proposal(self.config, self.pid)["status"]
        )

    def test_retry_before_target_commit(self):
        with patch.object(
            write_operations, "append_life_records", side_effect=OSError("injected")
        ):
            with self.assertRaises(OSError):
                self.accept()
        self.assertFalse(self.target.exists())
        with self.assertRaises(inbox.InboxRecoveryError):
            inbox.reject(self.config, self.pid)
        with self.assertRaises(inbox.InboxRecoveryError):
            inbox.edit_proposal(self.config, self.pid, title="Other")
        self.assertTrue(self.accept()["applied"])
        self.assertEqual(1, self.target.read_text().count("Once"))

    def test_unknown_outcome_stops_batch_and_target_change(self):
        self.interrupted_after_append()
        self.target.write_text(self.target.read_text() + '[ ] T "Other"\n')
        raw = self.target.read_bytes()
        store = self.store.read_bytes()
        with self.assertRaises(inbox.InboxRecoveryError):
            self.accept()
        with self.assertRaises(inbox.InboxRecoveryError):
            inbox.accept(self.config, self.pid, str(self.target.with_name("other.txt")))
        self.assertEqual(raw, self.target.read_bytes())
        self.assertEqual(store, self.store.read_bytes())
        other = inbox.stage_create(self.config, "Later")["id"]
        report = inbox.batch_apply(self.config, [self.pid, other], str(self.target))
        self.assertEqual(0, report["applied"])
        self.assertEqual(raw, self.target.read_bytes())

    def test_concurrent_accept_once_even_with_explicit_revision_override(self):
        def attempt(_):
            try:
                return self.accept()["applied"]
            except ValueError:
                return False

        with ThreadPoolExecutor(max_workers=4) as executor:
            self.assertEqual(1, sum(executor.map(attempt, range(4))))
        self.assertEqual(1, self.target.read_text().count("Once"))

    def test_corrupt_intent_refused(self):
        import json

        rows = json.loads(self.store.read_text())
        rows[0]["acceptance_intent"] = None
        self.store.write_text(json.dumps(rows))
        original = self.store.read_bytes()
        with self.assertRaises(inbox.InboxRecoveryError):
            self.accept()
        self.assertFalse(self.target.exists())
        self.assertEqual(original, self.store.read_bytes())
