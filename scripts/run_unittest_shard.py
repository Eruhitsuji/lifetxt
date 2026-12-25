#!/usr/bin/env python3
"""Run a stable, deterministic shard of the discovered unittest suite."""

from __future__ import annotations

import argparse
import hashlib
import unittest
from collections.abc import Iterable


def partition_test_ids(test_ids: Iterable[str], shard_count: int) -> list[list[str]]:
    """Keep each test class together in a stable shard, preserving every test."""
    if shard_count < 1:
        raise ValueError("shard_count must be at least 1")
    shards = [[] for _ in range(shard_count)]
    for test_id in test_ids:
        class_id = test_id.rpartition(".")[0] or test_id
        if shard_count > 1 and "browser" in class_id.casefold():
            shard = 0
        else:
            digest = hashlib.sha256(class_id.encode("utf-8")).digest()
            shard = (
                0
                if shard_count == 1
                else 1 + int.from_bytes(digest[:8], "big") % (shard_count - 1)
            )
        shards[shard].append(test_id)
    return shards


def iter_test_cases(suite: unittest.TestSuite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from iter_test_cases(test)
        else:
            yield test


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shard-index", type=int, required=True)
    parser.add_argument("--shard-count", type=int, required=True)
    args = parser.parse_args()
    if args.shard_count < 1:
        parser.error("--shard-count must be at least 1")
    if not 0 <= args.shard_index < args.shard_count:
        parser.error("--shard-index must be in [0, shard-count)")

    discovered = list(iter_test_cases(unittest.defaultTestLoader.discover(start_dir='.')))
    assignments = partition_test_ids(
        (test.id() for test in discovered), args.shard_count
    )[args.shard_index]
    selected_ids = set(assignments)
    selected = unittest.TestSuite(
        test for test in discovered if test.id() in selected_ids
    )
    if not discovered:
        parser.error("unittest discovery found no tests")
    if not assignments:
        parser.error(
            f"shard {args.shard_index} of {args.shard_count} contains no tests"
        )

    print(
        f"Running shard {args.shard_index + 1}/{args.shard_count}: "
        f"{len(assignments)} of {len(discovered)} tests"
    )
    result = unittest.TextTestRunner(verbosity=2).run(selected)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
