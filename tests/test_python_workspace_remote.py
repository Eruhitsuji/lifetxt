"""Installed-library workspace and authenticated Remote facade contract."""

import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import lifetxt


class PythonWorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / "workspace.json"
        self.a = self.root / "a.life.txt"
        self.b = self.root / "b.life.txt"
        self.hidden = self.root / "archive.life.txt"
        self.a.write_text(
            "#! timezone: Asia/Tokyo\n[ ] T A id:a due:2027-01-03\n", encoding="utf-8"
        )
        self.b.write_text(
            "[ ] T B id:b depends_on:a due:2027-01-03\n[ ] E Meeting id:e from:2027-01-03T00:00Z to:2027-01-03T01:00Z\n",
            encoding="utf-8",
        )
        self.hidden.write_text("[ ] T Hidden id:hidden\n", encoding="utf-8")
        self.definition = {
            "default_workspace": "work",
            "workspaces": {
                "work": {
                    "sources": [
                        {"path": "b.life.txt", "required": True},
                        {"path": "a.life.txt", "priority": 1},
                        {"path": "archive.life.txt", "role": "archive"},
                        "future.life.txt",
                    ]
                },
                "other": {"sources": ["archive.life.txt"]},
            },
        }
        self.write_config()

    def write_config(self):
        self.config.write_text(json.dumps(self.definition), encoding="utf-8")

    def test_selection_core_and_snapshot(self):
        original = {
            p: p.read_bytes() for p in (self.config, self.a, self.b, self.hidden)
        }
        work = lifetxt.LifeWorkspace(self.config)
        self.assertEqual(work.name, "work")
        self.assertEqual([item.title for item in work.items()], ["A", "B", "Meeting"])
        self.assertEqual(work.get("b").source, str(self.b))
        self.assertTrue(work.source_revisions[str(self.a)])
        self.assertIn(str(self.root / "future.life.txt"), work.source_revisions)
        self.assertEqual(work.check(), [])
        self.assertEqual([item.title for item in work.next_actions()], ["A"])
        self.assertEqual([item.title for item in work.query("type:task")], ["A", "B"])
        rows = work.agenda("2027-01-03T08:30", "2027-01-03T09:30")
        self.assertIn("e", [row.get("source_id") for row in rows])
        self.assertIn("Statistics", work.report(anchor_date="2027-01-03"))
        self.assertTrue(work.stats("2027-01-01", "2027-01-03"))
        self.assertTrue(work.review("2027-01-01", "2027-01-03"))
        self.assertTrue(work.priority_matrix())
        self.assertFalse(hasattr(work, "add"))
        self.assertFalse(hasattr(work, "update"))
        self.assertFalse(hasattr(work, "log_habit"))
        self.assertEqual({p: p.read_bytes() for p in original}, original)
        work.items()[0].title = "Changed in memory"
        work.manifest["sources"].clear()
        self.assertEqual(work.get("a").title, "A")
        revision = work.revision
        self.a.write_text("[x] T A id:a done:2027-01-03\n", encoding="utf-8")
        self.assertEqual(work.get("a").status, "[ ]")
        self.assertIs(work.reload(), work)
        self.assertNotEqual(work.revision, revision)
        self.assertEqual([item.title for item in work.next_actions()], ["B"])

    def test_hidden_and_readonly(self):
        work = lifetxt.LifeWorkspace(self.config, include_hidden=True)
        self.assertIsNotNone(work.get("hidden"))
        other = lifetxt.LifeWorkspace(self.config, workspace="other")
        self.assertEqual(other.get("hidden").source, str(self.hidden))
        self.definition["workspaces"]["readonly"] = {
            "sources": [{"path": "a.life.txt", "role": "readonly"}]
        }
        self.write_config()
        self.assertIsNotNone(
            lifetxt.LifeWorkspace(self.config, workspace="readonly").get("a")
        )

    def test_cross_file_duplicate_and_failed_reload(self):
        work = lifetxt.LifeWorkspace(self.config)
        previous = work.revision
        self.b.unlink()
        with self.assertRaises(lifetxt.WorkspaceError):
            work.reload()
        self.assertEqual(work.revision, previous)
        self.assertEqual(work.get("b").title, "B")
        self.b.write_text("[ ] T Duplicate id:a\n", encoding="utf-8")
        work.reload()
        self.assertIn("W213", {row.code for row in work.check()})
        with self.assertRaises(lifetxt.WorkspaceError):
            work.items()

    def test_manifest_fail_closed_and_byte_bound(self):
        with self.assertRaises(lifetxt.WorkspaceError):
            lifetxt.LifeWorkspace(self.config, workspace="unknown")
        self.definition["workspaces"]["work"]["sources"].append("a.life.txt")
        self.write_config()
        with self.assertRaises(lifetxt.WorkspaceError):
            lifetxt.LifeWorkspace(self.config)
        self.definition = {"paths": ["a.life.txt"]}
        self.write_config()
        with self.assertRaises(lifetxt.MutationError):
            lifetxt.LifeWorkspace(self.config, max_bytes=30)
        self.a.write_text("#! format_version: 999\n[ ] T A id:a\n", encoding="utf-8")
        work = lifetxt.LifeWorkspace(self.config)
        with self.assertRaises(lifetxt.WorkspaceError):
            work.items()

    def test_optional_missing_and_generated_source(self):
        self.definition = {
            "workspaces": {
                "work": {
                    "sources": [
                        "a.life.txt",
                        {
                            "path": "archive.life.txt",
                            "role": "generated",
                            "default_visible": True,
                        },
                    ]
                }
            }
        }
        self.write_config()
        work = lifetxt.LifeWorkspace(self.config)
        self.assertTrue(work.get("hidden").generated)


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        self._handle()

    def do_POST(self):
        self._handle()

    def _handle(self):
        path = urlsplit(self.path)
        body = (
            json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
            if self.command == "POST"
            else None
        )
        self.server.calls.append(
            (self.command, path.path, parse_qs(path.query), dict(self.headers), body)
        )
        if self.server.redirect:
            self.send_response(302)
            self.send_header("Location", "/unexpected")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        code = 200
        if path.path.endswith("/capabilities"):
            body = {
                "features": ["item-mutations"],
                "mutation_policy": {
                    "item_mutations_enabled": self.server.enabled,
                    "item_operations": ["create", "update"],
                },
            }
        elif self.command == "POST":
            if self.headers.get("If-Match") != '"' + "a" * 64 + '"':
                code, body = (
                    409,
                    {
                        "error": "REVISION_CONFLICT",
                        "message": "private server text SECRET",
                    },
                )
            else:
                body = {"revision_after": "b" * 64, "item_id": "new"}
        else:
            body = {"revision": "a" * 64, "data": {"items": []}, "items": []}
        raw = json.dumps(body).encode()
        if self.server.invalid_json:
            raw = b"not-json-SECRET"
        self.send_response(code)
        self.send_header("X-LIFETXT-REMOTE-VERSION", self.server.protocol)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class PythonRemoteTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.server.calls = []
        self.server.redirect = False
        self.server.enabled = True
        self.server.protocol = "2"
        self.server.invalid_json = False
        thread = threading.Thread(
            target=self.server.serve_forever,
            kwargs={"poll_interval": 0.01},
            daemon=True,
        )
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(thread.join, 2)
        self.addCleanup(self.server.shutdown)
        self.url = "http://127.0.0.1:%d" % self.server.server_port
        env = patch.dict(os.environ, {"PYTHON_REMOTE_TEST_TOKEN": "test-only-token"})
        env.start()
        self.addCleanup(env.stop)

    def client(self, **options):
        return lifetxt.RemoteClient(
            self.url, token_env="PYTHON_REMOTE_TEST_TOKEN", **options
        )

    def test_endpoint_calls_and_no_implicit_network(self):
        remote = self.client()
        self.assertEqual(self.server.calls, [])
        with patch.dict(
            os.environ, {"http_proxy": "http://127.0.0.1:1", "no_proxy": ""}
        ):
            self.assertEqual(remote.snapshot()["revision"], "a" * 64)
        remote.items(q="日本語", limit=3)
        remote.agenda(after="2027-01-01")
        remote.next_actions(project="work")
        remote.tickets(cursor="abc")
        remote.ticket_detail("I-1")
        remote.notes(limit=2)
        remote.projects()
        remote.resources()
        remote.diagnostics()
        remote.session()
        remote.search("hello")
        self.assertEqual(self.server.calls[1][2], {"q": ["日本語"], "limit": ["3"]})
        for call in self.server.calls:
            self.assertIn(call[0], ("GET",))
            self.assertEqual(call[3]["Authorization"], "Bearer test-only-token")
            self.assertEqual(call[3]["X-Lifetxt-Remote-Version"], "2")
            self.assertIn("X-Lifetxt-Client-Time", call[3])
        with self.assertRaises(ValueError):
            remote.resource("../session")

    def test_url_invalid_and_token_missing(self):
        for url in (
            "http://evil.example/127.0.0.1",
            "http://localhost.evil.test",
            "http://localhost",
            "https://user:password@example.test",
            "https://example.test/path/../x",
            "https://example.test?token=bad",
            "https://example.test/#bad",
            "file:///tmp/a",
            "https://example.test/%2e%2e",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                lifetxt.RemoteClient(url)
        self.assertEqual(self.server.calls, [])
        with patch.dict(os.environ, {"PYTHON_REMOTE_TEST_TOKEN": ""}):
            with self.assertRaises(lifetxt.RemoteError) as caught:
                self.client().snapshot()
        self.assertEqual(caught.exception.code, "REMOTE_CREDENTIAL_UNAVAILABLE")
        self.assertEqual(self.server.calls, [])

    def test_transport_refuses_redirect_protocol_invalid_json_and_bound(self):
        remote = self.client()
        self.server.redirect = True
        with self.assertRaises(lifetxt.RemoteError) as caught:
            remote.snapshot()
        self.assertEqual(caught.exception.code, "REMOTE_REDIRECT_REFUSED")
        self.assertEqual(len(self.server.calls), 1)
        self.server.redirect = False
        self.server.protocol = "1"
        with self.assertRaises(lifetxt.RemoteError) as caught:
            remote.snapshot()
        self.assertEqual(caught.exception.code, "REMOTE_PROTOCOL_MISMATCH")
        self.server.protocol = "2"
        self.server.invalid_json = True
        with self.assertRaises(lifetxt.RemoteError) as caught:
            remote.snapshot()
        self.assertNotIn("SECRET", str(caught.exception))
        self.server.invalid_json = False
        with patch("lifetxt.remote_client._STRICT_RESPONSE_BYTES", 20):
            with self.assertRaises(lifetxt.RemoteError) as caught:
                remote.snapshot()
        self.assertEqual(caught.exception.code, "REMOTE_RESPONSE_TOO_LARGE")

    def test_writes_explicit_capability_and_cas(self):
        revision = "a" * 64
        with self.assertRaises(lifetxt.RemoteError):
            self.client().create_item(
                "task", "new", revision=revision, transaction_id="tx"
            )
        with self.assertRaises(ValueError):
            self.client(allow_writes=True).create_item(
                "task", "new", revision="bad", transaction_id="tx"
            )
        self.assertEqual(self.server.calls, [])
        remote = self.client(allow_writes=True)
        self.server.enabled = False
        with self.assertRaises(lifetxt.RemoteError):
            remote.create_item("task", "new", revision=revision, transaction_id="tx")
        self.assertEqual(len(self.server.calls), 1)
        self.server.enabled = True
        result = remote.create_item(
            "task",
            "new",
            revision=revision,
            transaction_id="tx",
            details={"project": "work"},
        )
        self.assertEqual(result["item_id"], "new")
        call = self.server.calls[-1]
        self.assertEqual(call[0], "POST")
        self.assertEqual(call[3]["If-Match"], '"' + revision + '"')
        self.assertEqual(call[4]["transaction_id"], "tx")
        self.assertEqual(call[4]["item"]["type"], "T")
        hit_count = len(self.server.calls)
        with self.assertRaises(lifetxt.RemoteError) as caught:
            remote.update_item(
                "new", revision="b" * 64, transaction_id="tx-update", status="[x]"
            )
        self.assertEqual(caught.exception.status, 409)
        self.assertEqual(caught.exception.code, "REVISION_CONFLICT")
        self.assertNotIn("SECRET", str(caught.exception))
        self.assertEqual(
            len(self.server.calls), hit_count + 2
        )  # capability then one POST
        self.assertEqual(self.server.calls[-1][4]["item"], {"status": "[x]"})
        self.assertFalse(hasattr(remote, "delete_item"))

    def test_cold_import_boundaries(self):
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import sys, lifetxt
from lifetxt import RemoteClient, LifeWorkspace, RemoteError
client = RemoteClient("https://example.test")
for module in ("lifetxt.cli", "lifetxt.webapp", "lifetxt.surface_runtime", "lifetxt._legacy_bootstrap", "fastapi"):
    assert module not in sys.modules, module
""",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class PythonRemoteServerIntegrationTests(unittest.TestCase):
    def test_actual_remote_server_with_editor_reader_and_replay(self):
        import importlib.util

        if not all(
            importlib.util.find_spec(name) for name in ("fastapi", "uvicorn", "httpx")
        ):
            self.skipTest(
                "Web extras unavailable; wire-contract tests require no extras."
            )
        # Fresh process: legacy server startup must not contaminate other
        # import-boundary tests. Only temporary fictional data is served.
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import os, socket, tempfile, threading, time
from pathlib import Path
import lifetxt
lifetxt.bootstrap_legacy_surfaces()
from lifetxt.webapp import create_app
import uvicorn
os.environ['PY_PHASE4_EDITOR'] = 'fixture-editor'
os.environ['PY_PHASE4_READER'] = 'fixture-reader'
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / 'life.txt'
    path.write_text('[ ] T Existing id:I-1 visibility:shared\\n[ ] T Private id:I-private visibility:private owner:bob\\n', encoding='utf-8')
    config = {
        'paths': [str(path)], 'write_file': str(path),
        'remote': {'enabled': True, 'allow_loopback_http': True, 'item_writes_enabled': True,
                   'principals': [{'id': 'alice', 'role': 'editor', 'token_env': 'PY_PHASE4_EDITOR'},
                                  {'id': 'reader', 'role': 'reader', 'token_env': 'PY_PHASE4_READER'}]},
    }
    app = create_app(paths=[str(path)], writable_path=str(path), config=config)
    sock = socket.socket()
    sock.bind(('127.0.0.1', 0))
    sock.listen()
    url = 'http://127.0.0.1:%s' % sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level='error'))
    thread = threading.Thread(target=server.run, kwargs={'sockets': [sock]}, daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(.05)
        assert server.started
        editor = lifetxt.RemoteClient(url, token_env='PY_PHASE4_EDITOR', allow_writes=True)
        reader = lifetxt.RemoteClient(url, token_env='PY_PHASE4_READER', allow_writes=True)
        before = editor.snapshot()
        assert 'Private' not in str(before)
        assert editor.items()['data']['items']
        revision = before['revision']
        created = editor.create_item('T', 'Created', revision=revision, transaction_id='phase4-create', details={'project': ['demo']})
        assert created['item_id']
        replay = editor.create_item('T', 'Created', revision=revision, transaction_id='phase4-create', details={'project': ['demo']})
        assert replay['replayed']
        updated = editor.update_item(created['item_id'], revision=created['revision_after'], transaction_id='phase4-edit', title='Updated')
        assert updated['item_id'] == created['item_id']
        try:
            editor.update_item(created['item_id'], revision=revision, transaction_id='phase4-stale', status='[x]')
        except lifetxt.RemoteError as exc:
            assert exc.status == 409 and exc.code == 'REVISION_CONFLICT', (exc.status, exc.code)
        else:
            raise AssertionError('stale write accepted')
        try:
            reader.create_item('T', 'Forbidden', revision=updated['revision_after'], transaction_id='phase4-deny')
        except lifetxt.RemoteError as exc:
            assert exc.status == 403, (exc.status, exc.code)
        else:
            raise AssertionError('reader write accepted')
        assert 'Updated' in path.read_text(encoding='utf-8') and 'Forbidden' not in path.read_text(encoding='utf-8')
    finally:
        server.should_exit = True
        thread.join(5)
        sock.close()
""",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
