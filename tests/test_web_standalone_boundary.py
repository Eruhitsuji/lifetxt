"""Characterize the standalone (non-shared-workspace) Web protection boundary (#2061)."""

import tempfile
import unittest
from pathlib import Path

try:
    from fastapi.testclient import TestClient
except ImportError:
    TestClient = None

from lifetxt.webapp import create_app

TEXT = "[ ] T Buy milk\n"


@unittest.skipIf(TestClient is None, "Web dependencies are not installed")
class StandaloneWebBoundaryTests(unittest.TestCase):
    def client(self, config=None, read_only=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "life.txt"
        path.write_text(TEXT, encoding="utf-8")
        app = create_app([path], path, config=config, read_only=read_only)
        return TestClient(app), path

    def test_health_is_reachable_without_credentials_when_token_set(self):
        client, _ = self.client({"api": {"token": "s3cret"}})
        self.assertEqual(200, client.get("/api/health").status_code)

    def test_bearer_token_gates_api_reads_and_writes(self):
        client, path = self.client({"api": {"token": "s3cret"}})
        self.assertEqual(401, client.get("/api/items").status_code)
        body = {"title": "x", "type": "T"}
        self.assertEqual(401, client.post("/api/items", json=body).status_code)
        self.assertEqual(
            401,
            client.get(
                "/api/items", headers={"Authorization": "Bearer wrong"}
            ).status_code,
        )
        self.assertEqual(TEXT, path.read_text(encoding="utf-8"))
        ok = client.get("/api/items", headers={"Authorization": "Bearer s3cret"})
        self.assertEqual(200, ok.status_code)

    def test_read_only_refuses_every_mutation_regardless_of_token(self):
        client, path = self.client(read_only=True)
        response = client.post("/api/items", json={"title": "x", "type": "T"})
        self.assertEqual(403, response.status_code)
        self.assertEqual("READ_ONLY", response.json()["error"])
        self.assertEqual(TEXT, path.read_text(encoding="utf-8"))

    def test_upload_rejects_cross_origin_browser_requests(self):
        client, _ = self.client()
        base = {
            "X-Lifetxt-Upload": "1",
            "Content-Type": "application/octet-stream",
        }
        for extra in (
            {"Origin": "https://evil.example"},
            {"Sec-Fetch-Site": "cross-site"},
        ):
            with self.subTest(extra=extra):
                response = client.post(
                    "/api/attachments/upload", content=b"x", headers={**base, **extra}
                )
                self.assertIn(response.status_code, (403, 400, 422))
                self.assertNotEqual(201, response.status_code)

    def test_untrusted_peer_cannot_spoof_forwarded_origin(self):
        from types import SimpleNamespace

        from lifetxt.web_transport import expected_origin

        class H(dict):
            def getlist(self, key):
                return [self[key]] if key in self else []

        request = SimpleNamespace(
            headers=H({"host": "127.0.0.1:8000", "x-forwarded-host": "evil.test"}),
            client=SimpleNamespace(host="203.0.113.9"),
            url=SimpleNamespace(scheme="http", netloc="127.0.0.1:8000"),
        )
        self.assertEqual("http://127.0.0.1:8000", expected_origin(request, {}))


if __name__ == "__main__":
    unittest.main()


class AllowedHostsTests(unittest.TestCase):
    def _client(self, hosts):
        import tempfile
        from pathlib import Path

        d = tempfile.mkdtemp()
        path = Path(d) / "life.txt"
        path.write_text("[ ] T a id:a\n", encoding="utf-8")
        cfg = {"web": {"allowed_hosts": hosts}} if hosts is not None else {}
        try:
            from fastapi.testclient import TestClient
        except ImportError:
            self.skipTest("Web extras not installed")
        from lifetxt.webapp import create_app

        return TestClient(create_app([path], path, config=cfg, read_only=False))

    def test_default_is_unrestricted(self):
        c = self._client(None)
        self.assertEqual(c.get("/api/health", headers={"Host": "evil.test"}).status_code, 200)

    def test_unknown_host_rejected(self):
        c = self._client(["localhost"])
        self.assertEqual(c.get("/api/health", headers={"Host": "evil.test"}).status_code, 421)
        self.assertEqual(c.get("/api/health", headers={"Host": "localhost:8000"}).status_code, 200)

    def test_cross_origin_write_rejected(self):
        c = self._client(["localhost"])
        r = c.post("/api/items/raw", json={"line": "[ ] T x"}, headers={"Host": "localhost", "Origin": "http://evil.test"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["error"], "ORIGIN_NOT_ALLOWED")
