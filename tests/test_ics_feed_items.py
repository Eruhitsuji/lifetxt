import unittest

from lifetxt._ics_feed_items import _IcsFeedError, _ics_feed_items


def calendar(*events):
    return "BEGIN:VCALENDAR\nVERSION:2.0\n" + "".join(events) + "END:VCALENDAR\n"


def event(uid="uid-1", start="DTSTART:20260101T120000Z", extra=""):
    uid_line = "UID:" + uid + "\n" if uid is not None else ""
    return "BEGIN:VEVENT\n" + uid_line + start + "\nSUMMARY:Meeting\n" + extra + "END:VEVENT\n"


def convert(text, name="work", zone="Asia/Tokyo"):
    return _ics_feed_items(text, feed_name=name, timezone_name=zone, tags=["calendar"])


class IcsFeedItemTests(unittest.TestCase):
    def test_stable_ids_are_scoped_to_feed_and_uid_preserved(self):
        data = calendar(event())
        first = convert(data)[0]
        second = convert(data, name="home")[0]
        self.assertEqual(first.details["id"], convert(data)[0].details["id"])
        self.assertNotEqual(first.details["id"], second.details["id"])
        self.assertEqual(first.details["uid"], ["uid-1"])
        self.assertEqual(first.details["source"], ["ics"])
        self.assertEqual(first.details["tag"], ["calendar"])
        self.assertEqual(first.details["from"], ["2026-01-01T21:00"])

    def test_named_timezone_and_all_day(self):
        item = convert(calendar(event(start="DTSTART;TZID=America/New_York:20260101T090000")))[0]
        self.assertEqual(item.details["from"], ["2026-01-01T23:00"])
        day = convert(calendar(event(start="DTSTART;VALUE=DATE:20260101")))[0]
        self.assertEqual(day.details["on"], ["2026-01-01"])

    def test_floating_time_uses_selected_zone(self):
        item = convert(calendar(event(start="DTSTART:20260101T090000")))[0]
        self.assertEqual(item.details["from"], ["2026-01-01T09:00"])

    def test_invalid_or_unsupported_events_rejected_as_a_batch(self):
        cases = [
            calendar(event(uid=None)),
            calendar(event(), event()),
            calendar(event(start="DTSTART;TZID=Unknown/Zone:20260101T090000")),
            calendar(event(start="DTSTART;TZID=America/New_York:20261101T013000")),
            calendar(event(start="DTSTART;TZID=America/New_York:20260308T023000")),
            calendar(event(extra="RECURRENCE-ID:20260101T120000Z\n")),
            calendar(event(extra="EXDATE:20260101T120000Z\n")),
            calendar(event(extra="RRULE:FREQ=DAILY\n")),
            calendar(event(start="DTSTART;VALUE=DATE:20260101T120000")),
            calendar(event(start="DTSTART:20260101T120001Z")),
            "BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:secret\n",
        ]
        for data in cases:
            with self.subTest(data=data):
                with self.assertRaises(_IcsFeedError) as caught:
                    convert(data)
                self.assertNotIn("secret", str(caught.exception))

    def test_utc_to_ambiguous_destination_is_rejected(self):
        with self.assertRaises(_IcsFeedError):
            convert(calendar(event(start="DTSTART:20261101T063000Z")), zone="America/New_York")

    def test_same_zone_recurring_event_is_preserved(self):
        item = convert(calendar(event(
            start="DTSTART;TZID=Asia/Tokyo:20260101T090000",
            extra="RRULE:FREQ=DAILY;COUNT=3\n",
        )))[0]
        self.assertEqual(item.details["repeat"], ["RRULE:FREQ=DAILY;COUNT=3"])

    def test_nested_alarm_does_not_override_event_properties(self):
        item = convert(calendar(event(
            extra="BEGIN:VALARM\nSUMMARY:alarm\nEND:VALARM\n"
        )))[0]
        self.assertEqual(item.title, "Meeting")

    def test_invalid_parameters_do_not_echo_values(self):
        for kwargs in (
            {"feed_name": "../secret", "timezone_name": "UTC"},
            {"feed_name": "work", "timezone_name": "Secret/Zone"},
            {"feed_name": "work", "timezone_name": "UTC", "tags": ["secret\n"]},
            {"feed_name": "work", "timezone_name": "UTC", "tags": ["a", "a"]},
        ):
            with self.assertRaises(_IcsFeedError) as caught:
                _ics_feed_items(calendar(event()), **kwargs)
            self.assertNotIn("secret", str(caught.exception).lower())


if __name__ == "__main__":
    unittest.main()
