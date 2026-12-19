import unittest

from lifetxt._ics_feed_items import _ics_feed_items
from lifetxt._ics_feed_merge import _IcsMergeError, _merge_ics_feed
from lifetxt.serializer import item_to_line
from tests.test_ics_feed_items import calendar, event


def items(*events, name="work"):
    return _ics_feed_items(
        calendar(*events), feed_name=name, timezone_name="UTC"
    )


class IcsFeedMergeTests(unittest.TestCase):
    def test_updates_only_owned_events_and_preserves_comments_and_missing(self):
        first, missing = items(event("one"), event("two"))
        original = "# Feed output\n" + item_to_line(first) + "\n\n" + item_to_line(missing) + "\n"
        updated = items(event("one"), event("three"))
        updated[0].title = "Updated"
        result = _merge_ics_feed(original, updated, feed_name="work")
        self.assertIn("# Feed output\n", result["text"])
        self.assertIn("Updated", result["text"])
        self.assertIn(item_to_line(missing), result["text"])
        self.assertEqual(result["missing_ids"], missing.details["id"])
        again = _merge_ics_feed(result["text"], updated, feed_name="work")
        self.assertEqual(again, result)

    def test_mixed_or_foreign_content_is_rejected(self):
        own = items(event("one"))[0]
        foreign = items(event("one"), name="home")[0]
        for text in (
            item_to_line(foreign) + "\n",
            item_to_line(own) + "\n" + item_to_line(foreign) + "\n",
            item_to_line(own) + "\n" + item_to_line(own) + "\n",
            '[ ] T "Personal task" id:personal\n',
            "not valid life text\n",
            "@unexpected directive\n",
        ):
            with self.subTest(text=text):
                with self.assertRaises(_IcsMergeError):
                    _merge_ics_feed(text, [own], feed_name="work")

    def test_incoming_ownership_and_duplicates_are_checked(self):
        own = items(event("one"))[0]
        foreign = items(event("one"), name="home")[0]
        with self.assertRaises(_IcsMergeError):
            _merge_ics_feed("", [foreign], feed_name="work")
        with self.assertRaises(_IcsMergeError):
            _merge_ics_feed("", [own, own], feed_name="work")
        own.details["source"] = ["manual"]
        with self.assertRaises(_IcsMergeError):
            _merge_ics_feed("", [own], feed_name="work")

    def test_empty_snapshot_never_deletes(self):
        own = items(event("one"))[0]
        original = item_to_line(own) + "\n"
        result = _merge_ics_feed(original, [], feed_name="work")
        self.assertEqual(result["text"], original)
        self.assertEqual(result["missing_ids"], own.details["id"])

    def test_append_after_unterminated_comment(self):
        own = items(event("one"))[0]
        result = _merge_ics_feed("# header", [own], feed_name="work")
        self.assertTrue(result["text"].startswith("# header\n"))
        self.assertEqual(result["missing_ids"], [])


if __name__ == "__main__":
    unittest.main()
