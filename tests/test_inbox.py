import json
import os
import tempfile
import unittest
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from lifetxt import inbox
from lifetxt.parser import parse_text


class InboxTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = os.path.join(self.temp.name, "proposals.json")
        self.target = os.path.join(self.temp.name, "life.txt")
        self.config = {
            "inbox": {"proposals_file": self.store},
            "write_file": self.target,
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_stage_and_list(self):
        inbox.stage_create(
            self.config, "Buy milk", details={"project": "home"}, source="capture"
        )
        proposals = inbox.list_proposals(self.config)
        self.assertEqual(1, len(proposals))
        self.assertEqual("pending", proposals[0]["status"])
        self.assertEqual("capture", proposals[0]["source"])

    def test_proposal_to_line_roundtrips(self):
        proposal = inbox.stage_create(
            self.config, "Call Bob", details={"assignee": "bob"}
        )
        line = inbox.proposal_to_line(proposal)
        items, diags = parse_text("#! timezone: UTC\n%s\n" % line)
        self.assertFalse([d for d in diags if d.severity == "error"])
        self.assertEqual(["bob"], items[0].details.get("assignee"))

    def test_edit_pending_proposal(self):
        proposal = inbox.stage_create(self.config, "Task")
        inbox.edit_proposal(
            self.config, proposal["id"], title="Renamed", details={"project": "web"}
        )
        updated = inbox.get_proposal(self.config, proposal["id"])
        change = updated["changes"][0]
        self.assertEqual("Renamed", change["title"])
        self.assertEqual(["web"], change["details"]["project"])

    def test_accept_appends_and_marks_accepted(self):
        proposal = inbox.stage_create(self.config, "Ship", details={"project": "web"})
        result = inbox.accept(self.config, proposal["id"], self.target)
        self.assertTrue(result["applied"])
        with open(self.target, "r", encoding="utf-8") as handle:
            content = handle.read()
        self.assertIn("Ship", content)
        self.assertEqual(
            "accepted", inbox.get_proposal(self.config, proposal["id"])["status"]
        )

    def test_accept_twice_fails(self):
        proposal = inbox.stage_create(self.config, "Once")
        inbox.accept(self.config, proposal["id"], self.target)
        with self.assertRaises(ValueError):
            inbox.accept(self.config, proposal["id"], self.target)

    def test_reject_and_defer(self):
        p1 = inbox.stage_create(self.config, "A")
        p2 = inbox.stage_create(self.config, "B")
        inbox.reject(self.config, p1["id"])
        inbox.defer(self.config, p2["id"])
        self.assertEqual(
            "rejected", inbox.get_proposal(self.config, p1["id"])["status"]
        )
        self.assertEqual(
            "deferred", inbox.get_proposal(self.config, p2["id"])["status"]
        )

    def test_batch_apply(self):
        ids = [inbox.stage_create(self.config, "T%d" % i)["id"] for i in range(3)]
        report = inbox.batch_apply(self.config, ids, self.target)
        self.assertEqual(3, report["applied"])
        self.assertEqual(3, report["total"])
        with open(self.target, "r", encoding="utf-8") as handle:
            lines = [line for line in handle.read().splitlines() if line.strip()]
        self.assertEqual(3, len(lines))

    def test_batch_apply_reports_unknown(self):
        report = inbox.batch_apply(self.config, ["P-nope"], self.target)
        self.assertEqual(0, report["applied"])
        self.assertFalse(report["results"][0]["applied"])

    def test_filter_by_status(self):
        p1 = inbox.stage_create(self.config, "A")
        inbox.stage_create(self.config, "B")
        inbox.reject(self.config, p1["id"])
        self.assertEqual(1, len(inbox.list_proposals(self.config, status="rejected")))
        self.assertEqual(1, len(inbox.list_proposals(self.config, status="pending")))

    def test_summary_counts(self):
        p1 = inbox.stage_create(self.config, "A")
        inbox.stage_create(self.config, "B")
        inbox.accept(self.config, p1["id"], self.target)
        summary = inbox.inbox_summary(self.config)
        self.assertEqual(2, summary["total"])
        self.assertEqual(1, summary["counts"]["accepted"])
        self.assertEqual(1, summary["counts"]["pending"])

    def test_edit_non_pending_fails(self):
        proposal = inbox.stage_create(self.config, "A")
        inbox.reject(self.config, proposal["id"])
        with self.assertRaises(ValueError):
            inbox.edit_proposal(self.config, proposal["id"], title="X")

    def test_missing_store_is_empty(self):
        self.assertEqual([], inbox.list_proposals(self.config))

    def test_stage_create_captures_target_and_revision(self):
        with open(self.target, "w", encoding="utf-8") as handle:
            handle.write("#! timezone: UTC\n[ ] T Existing\n")

        proposal = inbox.stage_create(self.config, "New")

        self.assertEqual(self.target, proposal["staged_target"])
        self.assertTrue(proposal["expected_revision"])

    def test_stage_create_populates_provenance(self):
        proposal = inbox.stage_create(self.config, "New", source="mcp")
        self.assertEqual("mcp", proposal["provenance"]["source"])

    def test_accept_succeeds_when_target_unchanged_since_staging(self):
        proposal = inbox.stage_create(self.config, "Ship")
        result = inbox.accept(self.config, proposal["id"], self.target)
        self.assertTrue(result["applied"])

    def test_accept_refuses_when_target_changed_since_staging(self):
        proposal = inbox.stage_create(self.config, "Ship")
        with open(self.target, "a", encoding="utf-8") as handle:
            handle.write("[ ] T Interloper\n")

        with self.assertRaises(ValueError) as caught:
            inbox.accept(self.config, proposal["id"], self.target)

        self.assertIn("stale", str(caught.exception).lower())
        with open(self.target, "r", encoding="utf-8") as handle:
            content = handle.read()
        self.assertNotIn("Ship", content)
        self.assertEqual(
            "pending", inbox.get_proposal(self.config, proposal["id"])["status"]
        )

    def test_accept_with_explicit_revision_overrides_the_staged_one(self):
        proposal = inbox.stage_create(self.config, "Ship")
        with open(self.target, "a", encoding="utf-8") as handle:
            handle.write("[ ] T Interloper\n")

        # An explicit caller-supplied revision takes precedence over the
        # proposal's own stale stored one; using the file's real current
        # hash here proves the override, not the stored value, is honored.
        from lifetxt.write_operations import snapshot

        current = snapshot(self.target).content_hash
        result = inbox.accept(
            self.config, proposal["id"], self.target, expected_revision=current
        )
        self.assertTrue(result["applied"])

    def test_accept_into_a_different_target_skips_the_staleness_check(self):
        other = os.path.join(self.temp.name, "other.txt")
        with open(other, "w", encoding="utf-8") as handle:
            handle.write("#! timezone: UTC\n[ ] T Unrelated\n")
        proposal = inbox.stage_create(self.config, "Ship")

        result = inbox.accept(self.config, proposal["id"], other)

        self.assertTrue(result["applied"])

    def test_batch_apply_of_proposals_staged_before_any_were_applied_succeeds(self):
        # All three are staged against the same not-yet-existing target
        # before any of them is applied; only the first is checked against
        # its own stage-time snapshot, so the batch must still fully apply.
        ids = [inbox.stage_create(self.config, "T%d" % i)["id"] for i in range(3)]

        report = inbox.batch_apply(self.config, ids, self.target)

        self.assertEqual(3, report["applied"])
        self.assertEqual(3, report["total"])

    def test_batch_apply_reports_a_stale_first_proposal_without_crashing(self):
        proposal = inbox.stage_create(self.config, "Ship")
        with open(self.target, "a", encoding="utf-8") as handle:
            handle.write("[ ] T Interloper\n")

        report = inbox.batch_apply(self.config, [proposal["id"]], self.target)

        self.assertEqual(0, report["applied"])
        self.assertIn("stale", report["results"][0]["error"].lower())

    def test_accepting_a_ticket_shaped_proposal_writes_a_creation_event(self):
        proposal = inbox.stage_create(
            self.config,
            "Fix the bug",
            kind="T",
            details={
                "record": "ticket",
                "id": "TK-1",
                "project": "web",
                "tracker": "bug",
            },
            source="mcp",
        )

        result = inbox.accept(self.config, proposal["id"], self.target)

        self.assertIn("event_line", result)
        self.assertIn("record:ticket_event", result["event_line"])
        self.assertIn("event:created", result["event_line"])
        with open(self.target, "r", encoding="utf-8") as handle:
            content = handle.read()
        self.assertIn("record:ticket_event", content)
        self.assertIn("parent:TK-1", content)

    def test_accepting_a_non_ticket_proposal_never_adds_an_event(self):
        proposal = inbox.stage_create(self.config, "Buy milk")

        result = inbox.accept(self.config, proposal["id"], self.target)

        self.assertNotIn("event_line", result)
        with open(self.target, "r", encoding="utf-8") as handle:
            content = handle.read()
        self.assertNotIn("record:ticket_event", content)

    def test_ticket_shaped_proposal_without_an_id_is_treated_as_non_ticket(self):
        # A ticket contract requires id:, and staging does not auto-generate
        # one the way `ticket new` does; without it there is nothing
        # meaningful for a creation event to reference.
        proposal = inbox.stage_create(
            self.config, "Fix", kind="T", details={"record": "ticket"}
        )

        result = inbox.accept(self.config, proposal["id"], self.target)

        self.assertNotIn("event_line", result)


class InboxIdempotencyTests(unittest.TestCase):
    """stage_create()'s optional idempotency_key (#512/#514).

    Without a key, this project's existing behavior is unchanged: retrying
    stage_create() with identical arguments still creates a second, distinct
    proposal (this is the exact duplicate-staging gap #512 found, and is
    preserved here as a locked-in baseline rather than silently fixed by
    making the key mandatory).
    """

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = os.path.join(self.temp.name, "proposals.json")
        self.target = os.path.join(self.temp.name, "life.txt")
        self.config = {
            "inbox": {"proposals_file": self.store},
            "write_file": self.target,
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_omitting_the_key_preserves_todays_duplicate_staging_behavior(self):
        inbox.stage_create(self.config, "Buy milk", details={"project": "home"})
        inbox.stage_create(self.config, "Buy milk", details={"project": "home"})

        proposals = inbox.list_proposals(self.config)
        self.assertEqual(2, len(proposals))
        self.assertNotEqual(proposals[0]["id"], proposals[1]["id"])

    def test_repeating_the_same_key_and_content_does_not_duplicate(self):
        first = inbox.stage_create(
            self.config,
            "Buy milk",
            details={"project": "home"},
            idempotency_key="retry-1",
        )
        second = inbox.stage_create(
            self.config,
            "Buy milk",
            details={"project": "home"},
            idempotency_key="retry-1",
        )

        self.assertEqual(first["id"], second["id"])
        self.assertEqual(1, len(inbox.list_proposals(self.config)))

    def test_repeating_the_key_with_different_content_fails_loudly(self):
        inbox.stage_create(self.config, "Buy milk", idempotency_key="retry-1")

        with self.assertRaises(ValueError) as caught:
            inbox.stage_create(self.config, "Buy bread", idempotency_key="retry-1")

        self.assertIn("retry-1", str(caught.exception))
        self.assertEqual(1, len(inbox.list_proposals(self.config)))

    def test_key_is_persisted_on_the_proposal_record(self):
        proposal = inbox.stage_create(
            self.config, "Buy milk", idempotency_key="retry-1"
        )
        self.assertEqual("retry-1", proposal["idempotency_key"])

        no_key = inbox.stage_create(self.config, "Buy bread")
        self.assertEqual("", no_key["idempotency_key"])

    def test_reusing_a_key_after_the_original_was_accepted_returns_it_unchanged(self):
        first = inbox.stage_create(self.config, "Buy milk", idempotency_key="retry-1")
        inbox.accept(self.config, first["id"], self.target)

        second = inbox.stage_create(self.config, "Buy milk", idempotency_key="retry-1")

        self.assertEqual(first["id"], second["id"])
        self.assertEqual("accepted", second["status"])
        self.assertEqual(1, len(inbox.list_proposals(self.config)))

    def test_mcp_stage_proposal_tool_forwards_the_key(self):
        from lifetxt.mcp import McpContext, call_tool

        context = McpContext(
            paths=[self.target],
            writable_path=self.target,
            config=self.config,
            read_only=False,
        )
        first = call_tool(
            "stage_proposal",
            {"title": "Buy milk", "idempotency_key": "retry-1"},
            context,
        )
        second = call_tool(
            "stage_proposal",
            {"title": "Buy milk", "idempotency_key": "retry-1"},
            context,
        )

        self.assertEqual(first["proposal"]["id"], second["proposal"]["id"])
        self.assertEqual(1, len(inbox.list_proposals(self.config)))


class InboxEpistemicMetadataPreservationTests(unittest.TestCase):
    """#941: acceptance is a write-authority decision, not an epistemic
    reclassification. A candidate's ``epistemic:``/``confidence:`` custom
    Item details (the #936/#940 opt-in convention) must survive create ->
    stage -> accept -> reparse unchanged, and proposal-level operational
    ``source``/``provenance`` must never leak into the accepted record's
    details."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = os.path.join(self.temp.name, "proposals.json")
        self.target = os.path.join(self.temp.name, "life.txt")
        self.config = {
            "inbox": {"proposals_file": self.store},
            "write_file": self.target,
        }

    def tearDown(self):
        self.temp.cleanup()

    def _accepted_item(self, proposal):
        inbox.accept(self.config, proposal["id"], self.target)
        with open(self.target, "r", encoding="utf-8") as handle:
            content = handle.read()
        items, diags = parse_text("#! timezone: UTC\n%s" % content)
        self.assertFalse([d for d in diags if d.severity == "error"], diags)
        self.assertEqual(1, len(items))
        return items[0]

    def test_inferred_candidate_details_survive_accept_and_reparse(self):
        proposal = inbox.stage_create(
            self.config,
            "Likely prefers morning meetings",
            kind="N",
            details={
                "epistemic": "inferred",
                "confidence": "medium",
                "source": "conversation-123",
            },
            source="mcp",
        )

        item = self._accepted_item(proposal)

        self.assertEqual(["inferred"], item.details.get("epistemic"))
        self.assertEqual(["medium"], item.details.get("confidence"))
        self.assertEqual(["conversation-123"], item.details.get("source"))

    def test_acceptance_never_rewrites_inferred_to_explicit(self):
        proposal = inbox.stage_create(
            self.config,
            "Likely prefers morning meetings",
            kind="N",
            details={"epistemic": "inferred"},
        )

        item = self._accepted_item(proposal)

        self.assertEqual(["inferred"], item.details.get("epistemic"))
        self.assertNotIn("explicit", item.details.get("epistemic", []))

    def test_proposal_level_source_never_leaks_into_accepted_item_details(self):
        # The staged "source" argument is proposal-level operational
        # metadata (recorded under proposal["provenance"]["source"]); it
        # must not silently become or overwrite an epistemic-shaped detail
        # on the accepted record when the candidate itself carries none.
        proposal = inbox.stage_create(
            self.config,
            "Uses Python regularly",
            kind="N",
            details={},
            source="mcp-suggestion",
        )
        self.assertEqual("mcp-suggestion", proposal["provenance"]["source"])

        item = self._accepted_item(proposal)

        self.assertNotIn("epistemic", item.details)
        self.assertNotIn("confidence", item.details)
        self.assertNotIn("source", item.details)

    def test_proposal_level_provenance_does_not_overwrite_explicit_item_source(self):
        # When the candidate *does* carry its own source: detail, staging
        # under a different proposal-level source must not overwrite it.
        proposal = inbox.stage_create(
            self.config,
            "Alice says she lives in Tokyo",
            kind="N",
            details={"source": "message-42", "epistemic": "reported"},
            source="mcp-suggestion",
        )
        self.assertEqual("mcp-suggestion", proposal["provenance"]["source"])

        item = self._accepted_item(proposal)

        self.assertEqual(["message-42"], item.details.get("source"))
        self.assertEqual(["reported"], item.details.get("epistemic"))

    def test_reject_of_inferred_candidate_makes_no_authoritative_write(self):
        proposal = inbox.stage_create(
            self.config,
            "Likely prefers morning meetings",
            kind="N",
            details={"epistemic": "inferred", "confidence": "medium"},
        )

        inbox.reject(self.config, proposal["id"])

        self.assertFalse(os.path.exists(self.target))
        self.assertEqual(
            "rejected", inbox.get_proposal(self.config, proposal["id"])["status"]
        )

    def test_defer_of_inferred_candidate_makes_no_authoritative_write(self):
        proposal = inbox.stage_create(
            self.config,
            "Likely prefers morning meetings",
            kind="N",
            details={"epistemic": "inferred", "confidence": "medium"},
        )

        inbox.defer(self.config, proposal["id"])

        self.assertFalse(os.path.exists(self.target))
        self.assertEqual(
            "deferred", inbox.get_proposal(self.config, proposal["id"])["status"]
        )

    def test_explicit_reviewer_edit_before_accept_is_the_only_thing_that_changes(self):
        proposal = inbox.stage_create(
            self.config,
            "Likely prefers morning meetings",
            kind="N",
            details={"epistemic": "inferred", "confidence": "medium"},
        )

        # A deliberate, explicit reviewer edit through the existing
        # edit_proposal path is authoritative for the accepted record --
        # this is the human explicitly changing the value, not acceptance
        # itself performing an implicit reclassification.
        inbox.edit_proposal(
            self.config, proposal["id"], details={"epistemic": "explicit"}
        )
        edited = inbox.get_proposal(self.config, proposal["id"])

        item = self._accepted_item(edited)

        self.assertEqual(["explicit"], item.details.get("epistemic"))
        # The untouched confidence detail is preserved unchanged, proving
        # accept() itself did not touch either field on its own.
        self.assertEqual(["medium"], item.details.get("confidence"))


class InboxStoreConcurrencyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Path(self.temp.name) / "proposals.json"
        self.target = Path(self.temp.name) / "life.txt"
        self.config = {
            "inbox": {"proposals_file": str(self.store)},
            "write_file": str(self.target),
        }

    def parallel(self, functions):
        barrier = Barrier(len(functions))

        def run(function):
            barrier.wait(timeout=10)
            return function()

        with ThreadPoolExecutor(max_workers=len(functions)) as executor:
            return list(executor.map(run, functions))

    def stage(self, title, key=None):
        return inbox.stage_create(self.config, title, idempotency_key=key)

    def test_concurrent_same_key_returns_one_proposal(self):
        results = self.parallel([lambda: self.stage("one", "same")] * 8)
        self.assertEqual(1, len({result["id"] for result in results}))
        self.assertEqual(1, len(inbox.load_proposals(self.config)))
        self.assertFalse(self.target.exists())

    def test_concurrent_conflicting_key_keeps_one(self):
        def try_stage(title):
            try:
                return self.stage(title, "same")
            except ValueError:
                return None

        results = self.parallel([lambda: try_stage("a"), lambda: try_stage("b")])
        self.assertEqual(1, sum(result is not None for result in results))
        self.assertEqual(1, len(inbox.load_proposals(self.config)))

    def test_concurrent_distinct_keys_edit_and_status(self):
        edit = self.stage("edit")
        reject = self.stage("reject")
        funcs = [lambda i=i: self.stage(str(i), "key-%s" % i) for i in range(8)]
        funcs.extend(
            [
                lambda: inbox.edit_proposal(self.config, edit["id"], title="new"),
                lambda: inbox.reject(self.config, reject["id"]),
            ]
        )
        self.parallel(funcs)
        records = inbox.load_proposals(self.config)
        self.assertEqual(10, len(records))
        self.assertEqual(
            "new", inbox.get_proposal(self.config, edit["id"])["changes"][0]["title"]
        )
        self.assertEqual(
            "rejected", inbox.get_proposal(self.config, reject["id"])["status"]
        )
        self.assertEqual(
            {"key-%s" % i for i in range(8)},
            {r["idempotency_key"] for r in records if r["idempotency_key"]},
        )

    def test_invalid_store_not_overwritten_by_mutations(self):
        record = inbox.new_proposal("create", "manual", [inbox.build_create_change()])
        key_record = dict(record, idempotency_key="duplicate")
        other = dict(key_record, id="other")
        invalid = [
            b"",
            b"{",
            b"null",
            b"{}",
            b'{"proposals": 1}',
            b"[1]",
            b'{"proposals": [], "proposals": []}',
            json.dumps([record, record]).encode(),
            json.dumps([key_record, other]).encode(),
            json.dumps([dict(record, changes="invalid")]).encode(),
        ]
        for raw in invalid:
            with self.subTest(raw=raw):
                self.store.write_bytes(raw)
                for mutate in (
                    lambda: self.stage("new"),
                    lambda: inbox.edit_proposal(self.config, record["id"], title="new"),
                    lambda: inbox.reject(self.config, record["id"]),
                    lambda: inbox.accept(self.config, record["id"], str(self.target)),
                ):
                    with self.assertRaises(ValueError):
                        mutate()
                    self.assertEqual(raw, self.store.read_bytes())
                    self.assertFalse(self.target.exists())

    def test_legacy_wrapper_and_noop_retry_preserve_data(self):
        first = self.stage("one", "same")
        original = {"proposals": [first], "metadata": {"unknown": True}}
        raw = json.dumps(original, separators=(",", ":")).encode()
        self.store.write_bytes(raw)
        self.assertEqual(first["id"], self.stage("one", "same")["id"])
        self.assertEqual(raw, self.store.read_bytes())
        self.stage("two")
        updated = json.loads(self.store.read_bytes())
        self.assertEqual(original["metadata"], updated["metadata"])
        self.assertEqual(2, len(updated["proposals"]))

    def test_failed_persistence_leaves_original_and_retry_works(self):
        self.stage("original")
        raw = self.store.read_bytes()
        with patch(
            "lifetxt.mutation.atomic_write_bytes", side_effect=OSError("failed")
        ):
            with self.assertRaises(OSError):
                self.stage("new", "key")
        self.assertEqual(raw, self.store.read_bytes())
        self.stage("new", "key")
        self.assertEqual(2, len(inbox.load_proposals(self.config)))

    def test_generic_stage_reuses_key_and_rejects_different_changes(self):
        first = inbox.new_proposal(
            "create",
            "fixture",
            [inbox.build_create_change(title="one")],
            idempotency_key="generic",
        )
        second = dict(first, id="other")
        inbox.stage_proposal(self.config, first)
        self.assertEqual(first["id"], inbox.stage_proposal(self.config, second)["id"])
        third = dict(second, changes=[inbox.build_create_change(title="two")])
        with self.assertRaises(ValueError):
            inbox.stage_proposal(self.config, third)
        self.assertEqual(1, len(inbox.load_proposals(self.config)))


if __name__ == "__main__":
    unittest.main()
