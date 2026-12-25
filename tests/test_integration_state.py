import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from lifetxt import inbox, integration_state as state, mutation


class IntegrationStateTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.target = self.root / "life.txt"
        self.config = {"write_file": str(self.target)}
        self.mail = self.root / "example.eml"
        self.mail.write_bytes(
            b"Subject: Test message\r\nFrom: private@example.invalid\r\n\r\nprivate body"
        )
        self.profile = state.create_profile(self.config, "eml")["id"]

    def enable(self):
        return state.set_enabled(self.config, self.profile, True)["generation"]

    def stage(self, generation):
        return state.stage_local(self.config, self.profile, generation, str(self.mail))

    def test_disabled_then_explicit_stage_and_accept(self):
        with self.assertRaises(ValueError):
            self.stage(1)
        gen = self.enable()
        first = self.stage(gen)
        self.assertEqual(1, len(first["proposal_ids"]))
        self.assertFalse(self.target.exists())
        self.assertEqual(first["proposal_ids"], self.stage(gen)["proposal_ids"])
        self.assertTrue(self.stage(gen)["replayed"])
        listing = state.list_proposals(self.config, self.profile)
        self.assertNotIn("Test message", json.dumps(listing))
        review = state.list_proposals(self.config, self.profile, True)
        self.assertIn("Test message", json.dumps(review))
        result = state.accept_local(
            self.config, self.profile, gen, first["proposal_ids"][0]
        )
        self.assertTrue(result["applied"])
        self.assertIn("Test message", self.target.read_text())
        self.assertNotIn("private", self.target.read_text())
        _, _, metadata, queue = state._paths(self.config)
        self.assertNotIn("Test message", metadata.read_text())
        self.assertNotIn("private", queue.read_text())
        self.assertNotIn(str(self.mail), metadata.read_text())
        self.assertEqual(first["proposal_ids"], self.stage(gen)["proposal_ids"])
        with self.assertRaises(ValueError):
            state.accept_local(self.config, self.profile, gen, first["proposal_ids"][0])

    def test_health_daily_candidate_requires_explicit_accept(self):
        source = self.root / "health.xml"
        source.write_bytes(
            b'<HealthData><Record type="HKQuantityTypeIdentifierStepCount" '
            b'startDate="2026-12-25 10:00:00 +0900" value="12" unit="count"/>'
            b'</HealthData>'
        )
        profile = state.create_profile(self.config, "apple-health-daily")["id"]
        generation = state.set_enabled(self.config, profile, True)["generation"]

        staged = state.stage_local(self.config, profile, generation, str(source))
        self.assertEqual(1, len(staged["proposal_ids"]))
        self.assertFalse(self.target.exists())
        candidates = state.list_proposals(self.config, profile, show_candidates=True)
        self.assertIn("Apple Health", candidates["proposals"][0]["candidate"])

        accepted = state.accept_local(
            self.config, profile, generation, staged["proposal_ids"][0]
        )
        self.assertTrue(accepted["applied"])
        self.assertIn("Apple Health", self.target.read_text())

    def test_generation_workspace_and_target_binding(self):
        gen = self.enable()
        candidate = self.stage(gen)["proposal_ids"][0]
        state.set_enabled(self.config, self.profile, False)
        with self.assertRaises(ValueError):
            state.accept_local(self.config, self.profile, gen, candidate)
        new_gen = self.enable()
        with self.assertRaises(ValueError):
            self.stage(gen)
        with self.assertRaises(ValueError):
            state.accept_local(self.config, self.profile, new_gen, candidate)
        other = dict(self.config, write_file=str(self.root / "other.txt"))
        self.assertEqual([], state.list_profiles(other))
        with self.assertRaises(ValueError):
            state.stage_local(other, self.profile, new_gen, str(self.mail))
        self.assertFalse(self.target.exists())
        self.assertFalse((self.root / "other.txt").exists())
        # Generic Inbox accept does not have the profile authority.
        _, target, _, queue = state._paths(self.config)
        with self.assertRaises(ValueError):
            inbox.accept(
                state._queue_config(self.config, target, queue), candidate, target
            )

    def test_profile_scope_uses_named_workspace_even_with_same_target(self):
        cfg = {
            "write_file": str(self.target),
            "_active_workspace": "a",
            "workspaces": {
                "a": {"sources": [str(self.target)], "write_file": str(self.target)},
                "b": {"sources": [str(self.target)], "write_file": str(self.target)},
            },
        }
        self.target.write_text("")
        first = state.create_profile(cfg, "eml")["id"]
        self.assertEqual([first], [r["id"] for r in state.list_profiles(cfg)])
        self.assertEqual([], state.list_profiles(dict(cfg, _active_workspace="b")))

    def test_receipt_failure_and_retry(self):
        gen = self.enable()
        _, _, metadata, queue = state._paths(self.config)
        original = mutation.atomic_write_bytes

        def fail(path, data):
            if Path(path) == metadata:
                raise OSError("injected metadata failure")
            return original(path, data)

        with patch("lifetxt.mutation.atomic_write_bytes", side_effect=fail):
            with self.assertRaises(OSError):
                self.stage(gen)
        previous = json.loads(queue.read_text())[0]["id"]
        result = self.stage(gen)
        self.assertEqual([previous], result["proposal_ids"])
        self.assertEqual(1, len(json.loads(queue.read_text())))
        self.assertFalse(self.target.exists())

    def test_concurrent_replay(self):
        gen = self.enable()
        with ThreadPoolExecutor(max_workers=4) as executor:
            rows = list(executor.map(self.stage, [gen] * 4))
        self.assertEqual(1, len({tuple(row["proposal_ids"]) for row in rows}))
        self.assertEqual(
            1, len(state.list_proposals(self.config, self.profile)["proposals"])
        )

    def test_receipt_without_queue_fails_closed(self):
        gen = self.enable()
        self.stage(gen)
        _, _, _, queue = state._paths(self.config)
        queue.unlink()
        with self.assertRaises(ValueError):
            self.stage(gen)
        self.assertFalse(queue.exists())

    def test_corrupt_profile_and_health_refused(self):
        gen = self.enable()
        with self.assertRaises(ValueError):
            state.create_profile(self.config, "apple-health-xml")
        _, _, metadata, queue = state._paths(self.config)
        metadata.write_text("{")
        with self.assertRaises(ValueError):
            self.stage(gen)
        self.assertEqual("{", metadata.read_text())
        self.assertFalse(queue.exists())

    @unittest.skipIf(os.name == "nt", "POSIX private permissions")
    def test_unsafe_state_permissions_refused(self):
        _, _, metadata, _ = state._paths(self.config)
        metadata.chmod(0o644)
        with self.assertRaises(ValueError):
            state.list_profiles(self.config)

    def test_explicit_reject_and_receipts(self):
        gen = self.enable()
        candidate = self.stage(gen)["proposal_ids"][0]
        self.assertEqual(
            [candidate], state.receipts(self.config, self.profile)[0]["proposal_ids"]
        )
        state.reject_local(self.config, self.profile, gen, candidate)
        self.assertEqual(
            "rejected",
            state.list_proposals(self.config, self.profile)["proposals"][0]["status"],
        )
        with self.assertRaises(ValueError):
            state.accept_local(self.config, self.profile, gen, candidate)
        self.assertFalse(self.target.exists())

    def test_capacity_refuses_before_staging(self):
        gen = self.enable()
        _, _, _, queue = state._paths(self.config)
        with patch("lifetxt.integration_state.MAX_RECEIPTS", 0):
            with self.assertRaises(ValueError):
                self.stage(gen)
        self.assertFalse(queue.exists())

    def test_multiple_items_explicit_revision_override(self):
        data = self.root / "two.txt"
        data.write_text('[ ] T "First"\n[ ] T "Second"\n')
        pid = state.create_profile(self.config, "life")["id"]
        gen = state.set_enabled(self.config, pid, True)["generation"]
        ids = state.stage_local(self.config, pid, gen, str(data))["proposal_ids"]
        state.accept_local(self.config, pid, gen, ids[0])
        with self.assertRaises(ValueError):
            state.accept_local(self.config, pid, gen, ids[1])
        review = state.list_proposals(self.config, pid, True)
        state.accept_local(self.config, pid, gen, ids[1], review["target_revision"])
        self.assertIn("First", self.target.read_text())
        self.assertIn("Second", self.target.read_text())


class IcsProfileIdentityTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.target = self.root / "life.txt"
        self.config = {"write_file": str(self.target)}
        self.source = self.root / "calendar.ics"
        self.profile = state.create_profile(self.config, "ics")["id"]
        self.generation = state.set_enabled(self.config, self.profile, True)[
            "generation"
        ]

    @staticmethod
    def calendar(*events):
        return "BEGIN:VCALENDAR\nVERSION:2.0\n" + "".join(events) + "END:VCALENDAR\n"

    @staticmethod
    def event(uid, title="Meeting", date="20270101T120000Z"):
        return (
            "BEGIN:VEVENT\nUID:"
            + uid
            + "\nDTSTART:"
            + date
            + "\nSUMMARY:"
            + title
            + "\nEND:VEVENT\n"
        )

    def stage(self, text, profile=None):
        self.source.write_text(text)
        return state.stage_local(
            self.config, profile or self.profile, self.generation, str(self.source)
        )

    def test_changed_snapshot_keeps_existing_uid_and_stages_new_uid(self):
        first = self.stage(self.calendar(self.event("event-1")))
        old_id = first["proposal_ids"][0]
        changed = self.stage(
            self.calendar(self.event("event-1"), self.event("event-2", "Review"))
        )
        self.assertEqual(old_id, changed["proposal_ids"][0])
        self.assertNotEqual(old_id, changed["proposal_ids"][1])
        self.assertEqual(
            2, len(state.list_proposals(self.config, self.profile)["proposals"])
        )
        self.assertEqual(
            changed["proposal_ids"],
            self.stage(
                self.calendar(self.event("event-1"), self.event("event-2", "Review"))
            )["proposal_ids"],
        )

    def test_changed_item_with_same_uid_fails_without_staging_any_item(self):
        first = self.stage(self.calendar(self.event("event-1", "Before")))
        rows = state.list_proposals(self.config, self.profile)["proposals"]
        original = json.dumps(rows, sort_keys=True)
        with self.assertRaisesRegex(ValueError, "conflicts"):
            self.stage(
                self.calendar(self.event("event-1", "After"), self.event("event-2"))
            )
        self.assertEqual(
            original,
            json.dumps(
                state.list_proposals(self.config, self.profile)["proposals"],
                sort_keys=True,
            ),
        )

    def test_accepted_uid_is_not_reappended_when_snapshot_grows(self):
        first = self.stage(self.calendar(self.event("event-1")))
        first_id = first["proposal_ids"][0]
        state.accept_local(self.config, self.profile, self.generation, first_id)
        previous = self.target.read_text()
        grown = self.stage(self.calendar(self.event("event-1"), self.event("event-2")))
        self.assertEqual(first_id, grown["proposal_ids"][0])
        self.assertEqual(2, len(grown["proposal_ids"]))
        self.assertEqual(previous, self.target.read_text())
        self.assertEqual(
            2, len(state.list_proposals(self.config, self.profile)["proposals"])
        )

    def test_upgrade_reuses_legacy_snapshot_slot_proposals(self):
        from lifetxt.inbox import _mutate_store

        first = self.stage(self.calendar(self.event("event-1")))
        old_id = first["proposal_ids"][0]
        scope, target, _, queue = state._paths(self.config)

        def migrate_key(proposals):
            proposal = next(p for p in proposals if p["id"] == old_id)
            proposal["idempotency_key"] = "integration:" + "a" * 64

        _mutate_store(
            state._queue_config(self.config, target, queue),
            "test.legacy_key",
            migrate_key,
        )
        changed = self.stage(
            self.calendar(self.event("event-1"), self.event("event-2"))
        )
        self.assertEqual(old_id, changed["proposal_ids"][0])
        self.assertNotEqual(old_id, changed["proposal_ids"][1])
        self.assertEqual(
            2, len(state.list_proposals(self.config, self.profile)["proposals"])
        )

    def test_missing_or_duplicate_uid_rejected(self):
        for data in (
            self.calendar(self.event("event-1", "One"), self.event("event-1", "Two")),
            self.calendar(self.event("", "Missing")),
        ):
            with self.subTest(data=data):
                with self.assertRaisesRegex(ValueError, "unique stable event UIDs"):
                    self.stage(data)
        self.assertEqual(
            [], state.list_proposals(self.config, self.profile)["proposals"]
        )

    def test_uid_identity_is_isolated_between_profiles(self):
        first = self.stage(self.calendar(self.event("same-uid")))
        other = state.create_profile(self.config, "ics")["id"]
        state.set_enabled(self.config, other, True)
        second = self.stage(self.calendar(self.event("same-uid")), other)
        self.assertNotEqual(first["proposal_ids"], second["proposal_ids"])
        self.assertEqual(
            1, len(state.list_proposals(self.config, self.profile)["proposals"])
        )
        self.assertEqual(1, len(state.list_proposals(self.config, other)["proposals"]))


class IntegrationMinimumAcceptanceTests(unittest.TestCase):
    """Exercise the same explicit lifecycle through multiple fixed adapters."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)

    def test_multiple_file_adapters_share_profile_stage_and_accept_path(self):
        fixtures = {
            "eml": (
                "message.eml",
                (
                    b"Subject: Email task\r\nFrom: ignored@example.invalid"
                    b"\r\n\r\nprivate body"
                ),
                "Email task",
            ),
            "ics": (
                "calendar.ics",
                (
                    b"BEGIN:VCALENDAR\nVERSION:2.0\nBEGIN:VEVENT\n"
                    b"UID:minimum-acceptance\nDTSTART:20270101T120000Z\n"
                    b"SUMMARY:Calendar task\nEND:VEVENT\nEND:VCALENDAR\n"
                ),
                "Calendar task",
            ),
            "json": (
                "items.json",
                b'[{"status":"[ ]","type":"T","title":"JSON task"}]',
                "JSON task",
            ),
            "csv": (
                "items.csv",
                b"status,type,title\n[ ],T,CSV task\n",
                "CSV task",
            ),
        }
        for adapter, (filename, content, title) in fixtures.items():
            with self.subTest(adapter=adapter):
                folder = self.root / adapter
                folder.mkdir()
                target = folder / "life.txt"
                source = folder / filename
                source.write_bytes(content)
                config = {"write_file": str(target)}
                profile = state.create_profile(config, adapter)["id"]
                generation = state.set_enabled(config, profile, True)["generation"]

                staged = state.stage_local(config, profile, generation, str(source))
                self.assertEqual(1, len(staged["proposal_ids"]))
                self.assertFalse(target.exists(), "stage must not write the target")
                self.assertEqual(
                    staged["proposal_ids"],
                    state.stage_local(config, profile, generation, str(source))[
                        "proposal_ids"
                    ],
                )
                reviewed = state.list_proposals(config, profile, show_candidates=True)
                self.assertIn(title, reviewed["proposals"][0]["candidate"])
                self.assertEqual(generation, reviewed["proposals"][0]["generation"])

                accepted = state.accept_local(
                    config, profile, generation, staged["proposal_ids"][0]
                )
                self.assertTrue(accepted["applied"])
                self.assertIn(title, target.read_text(encoding="utf-8"))
                self.assertEqual(
                    staged["proposal_ids"],
                    state.stage_local(config, profile, generation, str(source))[
                        "proposal_ids"
                    ],
                )
                self.assertEqual(
                    1, len(state.list_proposals(config, profile)["proposals"])
                )

    def test_apple_health_inventory_cannot_enter_persistent_candidate_flow(self):
        from lifetxt.integration_preview import preview

        xml = (
            b'<HealthData><Record type="HKQuantityTypeIdentifierStepCount" '
            b'startDate="2026-12-25 10:00:00 +0900" value="9876"/></HealthData>'
        )
        inventory = preview("apple-health-xml", xml).as_dict(show_candidates=True)
        self.assertEqual("apple-health-xml", inventory["adapter"])
        self.assertEqual(0, inventory["item_count"])
        self.assertEqual(1, inventory["source_record_count"])
        self.assertNotIn("candidate_text", inventory)
        self.assertNotIn("9876", json.dumps(inventory))

        target = self.root / "health" / "life.txt"
        config = {"write_file": str(target)}
        with self.assertRaisesRegex(ValueError, "cannot stage items"):
            state.create_profile(config, "apple-health-xml")
        self.assertFalse(target.parent.exists())
