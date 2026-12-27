"""Public API acceptance and data-safety tests (no Web extras required)."""

import codecs
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import lifetxt


class PythonLibraryTests(unittest.TestCase):
    def test_public_imports_and_operation_do_not_bootstrap_cli_or_web(self):
        script = """
from pathlib import Path
import sys, tempfile
import lifetxt
from lifetxt import *
with tempfile.TemporaryDirectory() as directory:
    life = LifeFile(Path(directory) / 'life.txt', create=True)
    life.add('task', 'A', details={'id': 'a'})
    life.update('a', status='done')
    assert life.query('type:task', sort='title', limit=1)[0].status == '[x]'
    assert life.convert('json').item_count == 3
for name in ('lifetxt.cli', 'lifetxt.webapp', 'lifetxt.surface_runtime',
             'lifetxt.remote_client', 'fastapi', 'uvicorn'):
    assert name not in sys.modules, name
"""
        subprocess.run([sys.executable, "-c", script], check=True)
        self.assertIn("LifeFile", dir(lifetxt))
        self.assertIn("parse_text", lifetxt.__all__)

    def test_pure_core_exports(self):
        text = '[ ] T "資料作成" id:a due:2027-01-05\n[x] T B id:b done:2026-12-01\n'
        parsed = lifetxt.parse_text(text)
        self.assertIsInstance(parsed, lifetxt.ParseResult)
        self.assertEqual(lifetxt.check_text(text), [])
        self.assertEqual(lifetxt.check_text("bogus")[0].severity, "error")
        items, diagnostics = lifetxt.run_query(parsed[0], "type:task open")
        self.assertEqual([item.title for item in items], ["資料作成"])
        self.assertEqual(diagnostics, [])
        self.assertIn("資料作成", lifetxt.convert_text("life", "json", text).content)
        self.assertEqual(lifetxt.convert_text("life", "csv", text).item_count, 2)
        self.assertIn("life", lifetxt.conversion_capabilities()["source_formats"])
        with self.assertRaises(lifetxt.ConversionError):
            lifetxt.convert_text("not-a-format", "life", text)


class LifeFileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "life.txt"

    def write(self, text):
        self.path.write_bytes(text.encode("utf-8"))

    def test_reads_are_snapshot_only_and_independent(self):
        self.write("#! format_version: 1\n# comment\n[ ] T A id:a\n[ ] T B id:b\n")
        life = lifetxt.LifeFile(self.path)
        original = self.path.read_bytes()
        self.assertEqual(life.parse().format_version_state, "current")
        self.assertEqual(life.check(), [])
        self.assertEqual(life.get("a").title, "A")
        self.assertIsNone(life.get("missing"))
        life.items()[0].title = "not persisted"
        self.assertEqual(life.get("a").title, "A")
        self.assertEqual(
            [i.title for i in life.query("open", sort="title", order="desc", limit=1)],
            ["B"],
        )
        with self.assertRaises(lifetxt.QueryError) as error:
            life.query("typo:task")
        self.assertTrue(error.exception.diagnostics)
        self.assertEqual(self.path.read_bytes(), original)
        self.write("[ ] T C id:c\n")
        self.assertEqual(life.get("a").title, "A")
        self.assertIs(life.reload(), life)
        self.assertEqual(life.get("c").title, "C")

    def test_create_opt_in_and_explicit_add(self):
        with self.assertRaises(FileNotFoundError):
            lifetxt.LifeFile(self.path)
        life = lifetxt.LifeFile(self.path, create=True)
        self.assertFalse(life.exists)
        self.assertFalse(self.path.exists())
        item = life.add(
            "note", "日本語", details={"body": "first\nsecond", "meta": {"n": 2}}
        )
        self.assertTrue(life.exists)
        self.assertEqual(item.kind, "N")
        self.assertEqual(item.status, "[N]")
        self.assertEqual(item.details["body"], ["first\nsecond"])
        self.assertEqual(item.details["meta"], [{"n": 2}])
        self.assertTrue(item.details["id"])
        self.assertIn("event:created", life.text)
        self.assertEqual(life.get(item.details["id"][0]).title, "日本語")
        other = life.add("note", "Another")
        self.assertNotEqual(item.details["id"], other.details["id"])

    def test_updates_preserve_unrelated_source_bom_crlf_and_typed_details(self):
        prefix = "#! format_version: 1\r\n# user comment\r\n"
        original = (
            prefix
            + '[ ] T A id:a custom:json<< {"v": 1} >> tag:old\r\n[N] N "Unchanged" id:b\r\n'
        )
        self.path.write_bytes(codecs.BOM_UTF8 + original.encode())
        life = lifetxt.LifeFile(self.path)
        old_revision = life.revision
        updated = life.update(
            "a",
            status="x",
            title="Changed",
            details={"tag": None, "body": "first\nsecond", "due": "2027-01-01"},
        )
        self.assertNotEqual(old_revision, life.revision)
        self.assertEqual(updated.details["custom"], [{"v": 1}])
        self.assertEqual(updated.details["body"], ["first\nsecond"])
        self.assertNotIn("tag", updated.details)
        self.assertEqual(updated.status, "[x]")
        payload = self.path.read_bytes()
        self.assertTrue(payload.startswith(codecs.BOM_UTF8 + prefix.encode()))
        self.assertIn(b'[N] N "Unchanged" id:b\r\n', payload)
        self.assertNotIn(b"\n", payload.replace(b"\r\n", b""))
        self.assertIn("event:completed", life.text)
        self.assertIn("event:schedule_changed", life.text)
        life.update("a", status="x")
        self.assertEqual(self.path.read_bytes(), payload)  # no-op

    def test_stale_update_and_add_fail_without_overwriting(self):
        self.write("[ ] T A id:a\n")
        first = lifetxt.LifeFile(self.path)
        second = lifetxt.LifeFile(self.path)
        second.update("a", title="Other writer")
        before = self.path.read_bytes()
        for operation in (
            lambda: first.update("a", status="x"),
            lambda: first.add("T", "New"),
        ):
            with self.assertRaises(lifetxt.MutationConflict):
                operation()
            self.assertEqual(self.path.read_bytes(), before)
        first.reload().update("a", status="x")
        self.assertEqual(first.get("a").title, "Other writer")

    def test_creation_race_refuses_overwrite(self):
        first = lifetxt.LifeFile(self.path, create=True)
        self.write("[ ] T Other id:other\n")
        with self.assertRaises(lifetxt.MutationConflict):
            first.add("task", "A")
        self.assertEqual(self.path.read_text(), "[ ] T Other id:other\n")

    def test_invalid_unsupported_duplicate_and_mixed_newline_refused(self):
        for text in (
            "not a record\n",
            "#! format_version: 900\n[ ] T A id:a\n",
            "#! format_version: 900\n#! format_version: 1\n[ ] T A id:a\n",
            "[ ] T A id:a\n[ ] T B id:a\n",
            "[ ] T A id:a\r\n# comment\n",
        ):
            with self.subTest(text=text):
                self.write(text)
                life = lifetxt.LifeFile(self.path)
                before = self.path.read_bytes()
                with self.assertRaises(lifetxt.LifeFileError):
                    life.add("task", "New")
                self.assertEqual(self.path.read_bytes(), before)

    def test_invalid_changes_do_not_commit(self):
        self.write("[ ] T A id:a\n[ ] T Ticket id:t record:ticket\n")
        life = lifetxt.LifeFile(self.path)
        before = self.path.read_bytes()
        for operation in (
            lambda: life.add("T", "duplicate", details={"id": "a"}),
            lambda: life.add("T", "bad", details={"due": "not-a-date"}),
            lambda: life.add("T", "bad\n[ ] T injected"),
            lambda: life.add("T", "ticket", details={"record": "ticket"}),
            lambda: life.update("missing", status="x"),
            lambda: life.update("a", details={"id": "other"}),
            lambda: life.update("a", details={"record": "ticket"}),
            lambda: life.update("t", status="x"),
            lambda: life.update("a", status="[ ] T injected"),
        ):
            with self.subTest(operation=operation):
                with self.assertRaises(ValueError):
                    operation()
                self.assertEqual(self.path.read_bytes(), before)

    def test_invalid_utf8(self):
        self.path.write_bytes(b"\xff")
        with self.assertRaises(lifetxt.MutationError):
            lifetxt.LifeFile(self.path)


if __name__ == "__main__":
    unittest.main()
