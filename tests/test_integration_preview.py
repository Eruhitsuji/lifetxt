import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from lifetxt.conversion import SOURCE_FORMATS, convert_text
from lifetxt.integration_preview import (
    IntegrationPreviewError,
    adapters,
    preview,
    read_local_file,
)


ICAL = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:test@example.invalid
DTSTART:20261225T100000Z
DTEND:20261225T110000Z
SUMMARY:Calendar test
END:VEVENT
END:VCALENDAR
"""
HEALTH = b"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE HealthData [<!ELEMENT HealthData ANY>]>
<HealthData>
<Record type="HKQuantityTypeIdentifierStepCount" startDate="2026-12-25 12:00:00 +0900" value="54321" sourceName="private-device"/>
<Record type="HKQuantityTypeIdentifierStepCount" startDate="2026-12-24 12:00:00 +0900" value="12345"/>
</HealthData>"""


class IntegrationPreviewTests(unittest.TestCase):
    def test_registry_covers_shared_converter(self):
        self.assertEqual(
            {a.adapter_id for a in adapters()},
            set(SOURCE_FORMATS)
            | {"eml", "eml-text", "apple-health-xml", "apple-health-daily"},
        )
        self.assertTrue(all(a.mode == "local-preview" for a in adapters()))

    def test_ics_preview_and_explicit_disclosure(self):
        result = preview("ics", ICAL)
        self.assertEqual(result.item_count, 1)
        self.assertNotIn("candidate_text", result.as_dict())
        self.assertIn(
            "Calendar test", result.as_dict(show_candidates=True)["candidate_text"]
        )
        self.assertEqual(result, preview("ics", ICAL))
        with self.assertRaises(IntegrationPreviewError):
            preview("ics", ICAL.replace(b"END:VCALENDAR", b""))

    def test_existing_text_formats(self):
        examples = {
            "life": b'[ ] T "Test"\n',
            "todo": b"Test\n",
            "markdown-task-list": b"- [ ] Test\n",
        }
        for adapter_id, data in examples.items():
            with self.subTest(adapter=adapter_id):
                self.assertEqual(preview(adapter_id, data).item_count, 1)

    def test_json_jsonl_csv_use_existing_conversion_contract(self):
        for adapter in ("json", "jsonl", "csv"):
            with self.subTest(adapter=adapter):
                payload = convert_text(
                    "life", adapter, '[ ] T "Test" due:2026-12-25\n'
                ).content
                result = preview(adapter, payload.encode("utf-8"))
                self.assertEqual(result.item_count, 1)
                self.assertIn("due:2026-12-25", result.candidate_text)

    def test_header_only_email(self):
        data = b"Subject: =?utf-8?b?44OG44K544OI?=\r\nFrom: private@example.invalid\r\n\r\nprivate body"
        result = preview("eml", data)
        self.assertEqual(result.item_count, 1)
        self.assertIn("テスト", result.candidate_text)
        self.assertNotIn("private", json.dumps(result.as_dict(show_candidates=True)))
        for invalid in (
            b"Subject: x\nSubject: y\n\nbody",
            b"From: x\n\nbody",
            b"Subject: x",
        ):
            with self.assertRaises(IntegrationPreviewError):
                preview("eml", invalid)

    def test_email_text_adapter_decodes_plain_text_only(self):
        data = (
            b"Subject: Prepare report\r\nMIME-Version: 1.0\r\n"
            b'Content-Type: multipart/mixed; boundary="mail-boundary"\r\n\r\n'
            b"--mail-boundary\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n"
            b"Draft the first page.\r\n"
            b"--mail-boundary\r\nContent-Type: text/html; charset=utf-8\r\n\r\n"
            b"<b>hidden html</b>\r\n"
            b"--mail-boundary\r\nContent-Type: text/plain\r\n"
            b'Content-Disposition: attachment; filename="private.txt"\r\n\r\n'
            b"hidden attachment\r\n--mail-boundary--\r\n"
        )
        result = preview("eml-text", data).as_dict(show_candidates=True)
        self.assertEqual(1, result["item_count"])
        self.assertIn("Prepare report", result["candidate_text"])
        self.assertIn("Draft the first page.", result["candidate_text"])
        self.assertNotIn("hidden html", result["candidate_text"])
        self.assertNotIn("hidden attachment", result["candidate_text"])
        self.assertNotIn("private.txt", result["candidate_text"])

    def test_email_text_ignores_nested_forwarded_message(self):
        data = (
            b"Subject: Review request\\r\\nMIME-Version: 1.0\\r\\n"
            b'Content-Type: multipart/mixed; boundary="outer-boundary"\\r\\n\\r\\n'
            b"--outer-boundary\\r\\nContent-Type: text/plain; charset=utf-8\\r\\n\\r\\n"
            b"Please see the forwarded message.\\r\\n"
            b"--outer-boundary\\r\\nContent-Type: message/rfc822\\r\\n\\r\\n"
            b"From: someone@example.invalid\\r\\n"
            b"Subject: Forwarded confidential note\\r\\n"
            b"Content-Type: text/plain; charset=utf-8\\r\\n\\r\\n"
            b"Nested private body.\\r\\n"
            b"--outer-boundary--\\r\\n"
        )
        result = preview("eml-text", data).as_dict(show_candidates=True)
        self.assertEqual(1, result["item_count"])
        self.assertIn("Please see the forwarded message.", result["candidate_text"])
        self.assertNotIn("Forwarded confidential note", result["candidate_text"])
        self.assertNotIn("Nested private body.", result["candidate_text"])

    def test_health_daily_groups_by_type_day_and_unit(self):
        data = b"""<!DOCTYPE HealthData [<!ELEMENT HealthData ANY>]>
<HealthData>
<Record type="HKQuantityTypeIdentifierStepCount" startDate="2026-12-25 10:00:00 +0900" value="10" unit="count" sourceName="private-device"/>
<Record type="HKQuantityTypeIdentifierStepCount" startDate="2026-12-25 11:00:00 -0800" value="30" unit="count" sourceName="private-device"/>
<Record type="HKQuantityTypeIdentifierStepCount" startDate="2026-12-26 01:00:00 +0900" value="5" unit="count"/>
</HealthData>"""
        result = preview("apple-health-daily", data).as_dict(show_candidates=True)
        self.assertEqual(2, result["item_count"])
        self.assertEqual(3, result["source_record_count"])
        self.assertIn("samples=2; unit=count; sum=40; mean=20; min=10; max=30", result["candidate_text"])
        self.assertIn("2026-12-25", result["candidate_text"])
        self.assertIn("2026-12-26", result["candidate_text"])
        self.assertNotIn("private-device", result["candidate_text"])

    def test_health_metadata_only(self):
        result = preview("apple-health-xml", HEALTH).as_dict(show_candidates=True)
        self.assertEqual(result["item_count"], 0)
        self.assertEqual(result["source_record_count"], 2)
        self.assertEqual(
            result["summary"],
            [
                {
                    "type": "HKQuantityTypeIdentifierStepCount",
                    "count": 2,
                    "first_day": "2026-12-24",
                    "last_day": "2026-12-25",
                }
            ],
        )
        self.assertNotIn("candidate_text", result)
        self.assertNotIn("54321", json.dumps(result))
        self.assertNotIn("private-device", json.dumps(result))

    def test_health_external_entities_and_invalid_inputs(self):
        for data in (
            b'<!DOCTYPE HealthData SYSTEM "https://example.invalid/private"><HealthData/>',
            b'<!DOCTYPE HealthData [<!ENTITY secret SYSTEM "file:///tmp/private">]><HealthData>&secret;</HealthData>',
            b'<!DOCTYPE HealthData [<!ENTITY secret "private">]><HealthData>&secret;</HealthData>',
            b"<wrong/>",
            b"<HealthData><Record type='HKTest' startDate='private'/></HealthData>",
        ):
            with (
                self.subTest(data=data),
                self.assertRaises(IntegrationPreviewError) as caught,
            ):
                preview("apple-health-xml", data)
            self.assertNotIn("private", str(caught.exception))

    def test_bounds_and_invalid_input(self):
        with patch("lifetxt.integration_preview.MAX_BYTES", 3):
            with self.assertRaises(IntegrationPreviewError):
                preview("life", b"1234")
        with patch("lifetxt.integration_preview.MAX_ITEMS", 0):
            with self.assertRaises(IntegrationPreviewError):
                preview("ics", ICAL)
        with patch("lifetxt.integration_preview.MAX_XML_DEPTH", 1):
            with self.assertRaises(IntegrationPreviewError):
                preview("apple-health-xml", HEALTH)
        with self.assertRaises(IntegrationPreviewError) as caught:
            preview("json", b"private rejected")
        self.assertNotIn("private", str(caught.exception))
        with self.assertRaises(IntegrationPreviewError):
            preview("unknown", b"")

    def test_local_read_refuses_non_regular_and_url(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample"
            path.write_bytes(b"1234")
            self.assertEqual(read_local_file(str(path)), b"1234")
            with patch("lifetxt.integration_preview.MAX_BYTES", 3):
                with self.assertRaises(IntegrationPreviewError):
                    read_local_file(str(path))
            for bad in (directory, "-", "https://example.invalid/test"):
                with self.assertRaises(IntegrationPreviewError):
                    read_local_file(bad)

    def test_cli_is_read_only(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.ics"
            path.write_bytes(ICAL)
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "lifetxt",
                    "integration",
                    "preview",
                    str(path),
                    "--adapter",
                    "ics",
                ],
                cwd=root,
                capture_output=True,
                check=True,
                text=True,
            )
            self.assertEqual(json.loads(result.stdout)["item_count"], 1)
            self.assertEqual(list(Path(directory).iterdir()), [path])
            self.assertEqual(path.read_bytes(), ICAL)


if __name__ == "__main__":
    unittest.main()
