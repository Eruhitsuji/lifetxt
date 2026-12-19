import unittest

from lifetxt._ics_feed_preview import _ics_merge_preview
from tests.test_ics_feed_items import calendar, event


class IcsFeedPreviewTests(unittest.TestCase):
    def test_complete_snapshot_merges_without_removing_missing(self):
        first = _ics_merge_preview(calendar(event("one"), event("two")), "",
                                  feed_name="work", timezone_name="UTC", complete=True)
        second = _ics_merge_preview(calendar(event("one")), first["text"],
                                   feed_name="work", timezone_name="UTC", complete=True)
        self.assertEqual(second["text"], first["text"])
        self.assertEqual(len(second["missing_ids"]), 1)

    def test_incomplete_snapshot_is_rejected(self):
        with self.assertRaises(ValueError):
            _ics_merge_preview(calendar(), "", feed_name="work", timezone_name="UTC")
