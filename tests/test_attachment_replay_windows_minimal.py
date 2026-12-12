"""#298 minimal replay check: one representative Web attachment write route.

Disposable workspace and synthetic data only. Verifies that reusing a
transaction ID after the transaction committed -- with the identical request
or with different content -- is rejected with structured state and never
re-applies or overwrites anything.
"""

import os
import tempfile
import unittest

from lifetxt import mutation, webapp


class AttachmentTransactionReplayTests(unittest.TestCase):
    def setUp(self):
        try:
            from fastapi.testclient import TestClient
        except ImportError:
            self.skipTest("FastAPI test dependencies unavailable")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = self.root = self.temp.name
        self.life = os.path.join(root, "life.txt")
        with open(self.life, "w", encoding="utf-8") as handle:
            handle.write("[ ] T Task id:t1\n")
        for name, text in (("source", "alpha"), ("other", "different")):
            os.makedirs(os.path.join(root, name))
            with open(
                os.path.join(root, name, "a.txt"), "w", encoding="utf-8"
            ) as handle:
                handle.write(text)
        config = {
            "attachments": {
                "root": root,
                "remote_source_root": root,
                "max_files": 20,
                "max_bytes": 1024 * 1024,
                "max_file_bytes": 1024 * 1024,
            },
            "transactions": {"journal_dir": os.path.join(root, "journals")},
        }
        self.client = TestClient(
            webapp.create_app([self.life], writable_path=self.life, config=config)
        )

    def body(self, source="./source", item_revision=None):
        return {
            "id": "t1",
            "source": source,
            "path": "./bundle.zip",
            "item_revision": item_revision
            or mutation.read_text_snapshot(self.life).content_hash,
            "attachment_revision": mutation.MISSING_HASH,
            "transaction_id": "replay-1",
        }

    def read(self, path):
        with open(path, "rb") as handle:
            return handle.read()

    def test_same_transaction_id_is_never_applied_twice(self):
        first_body = self.body()
        first = self.client.post("/api/attachments/package", json=first_body)
        self.assertEqual(200, first.status_code, first.text)
        bundle = os.path.join(self.root, "bundle.zip")
        life_after_first = self.read(self.life)
        bundle_after_first = self.read(bundle)

        # Identical request replayed (client crashed before the acknowledgement):
        # its revisions are stale after the commit, so it is rejected, not re-applied.
        same = self.client.post("/api/attachments/package", json=first_body)
        self.assertEqual(409, same.status_code, same.text)
        self.assertIn(same.json()["error"], ("CONFLICT", "DUPLICATE_TRANSACTION_ID"))

        # Same ID and same content, but with the current revisions: duplicate ID.
        current = self.body(item_revision=first.json()["item_revision"])
        current["attachment_revision"] = first.json()["attachment_revision"]
        dup = self.client.post("/api/attachments/package", json=current)
        self.assertEqual(409, dup.status_code, dup.text)
        self.assertEqual("DUPLICATE_TRANSACTION_ID", dup.json()["error"])

        # Same ID, different content and current revisions: still refused.
        changed = dict(current, source="./other")
        other = self.client.post("/api/attachments/package", json=changed)
        self.assertEqual(409, other.status_code, other.text)
        self.assertEqual("DUPLICATE_TRANSACTION_ID", other.json()["error"])

        # Neither replay changed the item or the bundle.
        self.assertEqual(life_after_first, self.read(self.life))
        self.assertEqual(bundle_after_first, self.read(bundle))

        # Lookup after the fact still reports the same recorded state.
        status = self.client.get("/api/attachments/transactions/replay-1")
        self.assertEqual("committed", status.json()["state"])


if __name__ == "__main__":
    unittest.main()
