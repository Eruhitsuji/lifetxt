"""GET /api/freebusy contract: read-only, all-day items never block time."""

import tempfile
import unittest
from pathlib import Path

try:
    from fastapi.testclient import TestClient
except ImportError:
    TestClient = None

from lifetxt import webapp


@unittest.skipIf(TestClient is None, "FastAPI web extras unavailable")
class FreebusyWebTests(unittest.TestCase):  # pragma: no cover -- Web extras CI
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "life.txt"
        self.path.write_text(
            "[ ] E Holiday id:h on:2031-02-03\n"
            "[ ] E Meet id:m from:2031-02-03T10:00 to:2031-02-03T11:00\n",
            encoding="utf-8",
        )
        self.client = TestClient(
            webapp.create_app(paths=[str(self.path)], config={}, read_only=True)
        )

    def test_all_day_item_does_not_block_time_and_file_is_unchanged(self):
        before = self.path.read_bytes()
        r = self.client.get(
            "/api/freebusy",
            params={"date": "2031-02-03", "day_start": "09:00", "day_end": "18:00"},
        )
        self.assertEqual(200, r.status_code)
        self.assertEqual("no-store", r.headers["cache-control"])
        busy = [(b["start"], b["end"]) for b in r.json()["busy"]]
        self.assertEqual([("2031-02-03T10:00", "2031-02-03T11:00")], busy)
        self.assertEqual(before, self.path.read_bytes())

    def test_invalid_input_is_rejected(self):
        for params in (
            {"date": "nope"},
            {"date": "2031-02-03", "day_start": "18:00", "day_end": "09:00"},
        ):
            self.assertEqual(
                400, self.client.get("/api/freebusy", params=params).status_code
            )


if __name__ == "__main__":
    unittest.main()
