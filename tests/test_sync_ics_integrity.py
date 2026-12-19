import http.client
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from lifetxt import cli
from lifetxt.ics import validate_ics_snapshot
from tests.test_lifetxt import run_cli


CALENDAR = (
    "BEGIN:VCALENDAR\nVERSION:2.0\nBEGIN:VEVENT\nUID:one\n"
    "SUMMARY:One\nDTSTART:20260608T100000\nEND:VEVENT\nEND:VCALENDAR\n"
)


class SyncIcsIntegrityTests(unittest.TestCase):
    def test_rejects_invalid_and_incomplete_envelopes(self):
        for text in ("", "  ", "<html>error</html>", "SUMMARY:bad\n",
                     "BEGIN:VCALENDAR\nBEGIN:VEVENT\nEND:VCALENDAR\n",
                     CALENDAR.replace("END:VCALENDAR", ""),
                     CALENDAR + "X:outside\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                validate_ics_snapshot(text)

    def test_soft_delete_requires_nonempty_unique_event_ids(self):
        for text in ("BEGIN:VCALENDAR\nEND:VCALENDAR\n",
                     CALENDAR.replace("UID:one\n", ""),
                     CALENDAR.replace("END:VCALENDAR", "BEGIN:VEVENT\nUID:one\nEND:VEVENT\nEND:VCALENDAR")):
            with self.assertRaises(ValueError):
                validate_ics_snapshot(text, require_events=True)
        validate_ics_snapshot(CALENDAR, require_events=True)

    def test_empty_response_never_changes_output_or_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "empty.ics"
            source.write_bytes(b"")
            output = root / "existing.life.txt"
            original = "[ ] E Old id:one source:ics uid:one from:2026-06-08T10:00\n"
            output.write_text(original, encoding="utf-8")
            cache = root / "cache"
            stdout, stderr, code = run_cli(
                "sync-ics", "--url", source.as_uri(), "-o", str(output),
                "--cache-dir", str(cache), "--merge-existing", "--soft-delete-missing",
            )
            self.assertNotEqual(code, 0)
            self.assertIn("iCalendar source #1", stderr)
            self.assertEqual(stdout, "")
            self.assertEqual(output.read_text(encoding="utf-8"), original)
            self.assertFalse(cache.exists())

    def test_later_bad_source_does_not_write_first_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first, second = root / "ok.ics", root / "bad.ics"
            first.write_text(CALENDAR, encoding="utf-8")
            second.write_bytes(b"not a calendar")
            output = root / "out.txt"
            cache = root / "cache"
            _, stderr, code = run_cli("sync-ics", "--url", first.as_uri(),
                                      "--url", second.as_uri(), "-o", str(output),
                                      "--cache-dir", str(cache))
            self.assertNotEqual(code, 0)
            self.assertIn("source #2", stderr)
            self.assertFalse(output.exists())
            self.assertFalse(cache.exists())

    def test_incomplete_read_is_a_sanitized_fetch_error(self):
        response = mock.MagicMock()
        response.__enter__.return_value.read.side_effect = http.client.IncompleteRead(b"secret", 10)
        with mock.patch("lifetxt.cli.urlopen", return_value=response):
            with self.assertRaises(ValueError) as caught:
                cli.fetch_url("https://example.invalid/private", 1, "test", 2)
        self.assertIn("Failed to fetch iCalendar source #2", str(caught.exception))
        self.assertNotIn("secret", str(caught.exception))
