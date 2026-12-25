import unittest

from scripts.run_unittest_shard import partition_test_ids


class PartitionTestIdsTests(unittest.TestCase):
    def test_assignments_are_stable_and_cover_each_test_once(self):
        test_ids = [f"tests.example.ExampleTests.test_{index}" for index in range(100)]
        first = partition_test_ids(test_ids, 8)
        second = partition_test_ids(test_ids, 8)

        self.assertEqual(first, second)
        self.assertCountEqual(test_ids, [test_id for shard in first for test_id in shard])
        self.assertEqual(8, len(first))

    def test_tests_in_one_class_stay_in_one_shard(self):
        test_ids = [
            "tests.example.ExampleTests.test_first",
            "tests.example.ExampleTests.test_second",
        ]
        shards = partition_test_ids(test_ids, 8)
        self.assertEqual(1, sum(bool(shard) for shard in shards))
        self.assertCountEqual(test_ids, next(shard for shard in shards if shard))

    def test_browser_classes_share_the_dedicated_first_shard(self):
        test_ids = [
            "tests.test_web_state_ui.StateBrowserTests.test_native",
            "tests.test_web_desk_browser.DeskBrowserTests.test_layout",
        ]
        shards = partition_test_ids(test_ids, 8)
        self.assertEqual(1, sum(bool(shard) for shard in shards))
        self.assertEqual(test_ids, shards[0])

    def test_single_shard_keeps_the_entire_suite(self):
        test_ids = ["tests.a.Test.test_one", "tests.b.Test.test_two"]
        self.assertEqual([test_ids], partition_test_ids(test_ids, 1))

    def test_invalid_shard_count_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "at least 1"):
            partition_test_ids([], 0)


if __name__ == "__main__":
    unittest.main()
