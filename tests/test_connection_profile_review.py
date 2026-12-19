import json
import unittest
from unittest import mock

from lifetxt._connection_profile_review import _assess_connection_profile


def config():
    return {
        "web": {"bind": "127.0.0.1", "allowed_hosts": ["life.example"]},
        "remote": {
            "enabled": True,
            "browser_ui": True,
            "principals": [{"id": "owner", "token_env": "LIFETXT_TOKEN"}],
            "trusted_proxies": ["127.0.0.1"],
        },
    }


def facts():
    return {
        "origin": "https://life.example",
        "proxy_bind": "10.1.2.3",
        "proxy_peer": "127.0.0.1",
        "forwarded_headers": True,
        "proxy_sanitizes_headers": True,
        "authentication_enforced": True,
        "tls_configured": True,
        "firewall_configured": True,
        "asgi_proxy_headers_disabled": True,
        "vpn_address": "10.1.2.3",
        "vpn_ready_before_proxy": True,
    }


def assess(access="vpn-https", proxy="nginx", cfg=None, declared=None):
    return _assess_connection_profile(
        access=access, proxy=proxy,
        config=config() if cfg is None else cfg,
        facts=facts() if declared is None else declared,
    )


class ConnectionProfileReviewTests(unittest.TestCase):
    def test_valid_declarations_still_require_review(self):
        with mock.patch("builtins.open", side_effect=AssertionError("file access")), mock.patch(
            "os.getenv", side_effect=AssertionError("environment access")
        ), mock.patch("subprocess.run", side_effect=AssertionError("process")), mock.patch(
            "socket.create_connection", side_effect=AssertionError("network")
        ):
            result = assess()
        self.assertEqual(result["status"], "review-required")
        self.assertFalse(result["apply_allowed"])
        self.assertEqual(result["findings"], [])
        for secret in ("life.example", "LIFETXT_TOKEN", "10.1.2.3", "127.0.0.1"):
            self.assertNotIn(secret, json.dumps(result))

    def test_loopback_and_ssh_require_no_proxy(self):
        cfg = {"web": {"bind": "127.0.0.1"}}
        for access in ("loopback", "ssh-tunnel"):
            self.assertEqual(assess(access, "none", cfg, {})["findings"], [])
        self.assertIn("unexpected-proxy", assess("loopback", "nginx")["findings"])

    def test_direct_http_and_authentication_are_blocked(self):
        cfg = config()
        cfg["web"]["bind"] = "0.0.0.0"
        cfg["web"]["allowed_hosts"] = ["*"]
        cfg["remote"]["enabled"] = False
        declared = facts()
        declared["origin"] = "http://secret.example"
        declared["authentication_enforced"] = False
        result = assess("public-https", "none", cfg, declared)
        for code in (
            "application-must-bind-loopback", "external-access-requires-https-proxy",
            "https-origin-required", "explicit-host-allowlist-required",
            "authenticated-remote-principal-required", "authentication-enforcement-unconfirmed",
        ):
            self.assertIn(code, result["findings"])
        self.assertNotIn("secret.example", json.dumps(result))
        self.assertIn("explicit-public-exposure-approval", result["runtime_checks"])

    def test_host_origin_and_proxy_boundaries(self):
        cfg = config()
        cfg["remote"]["trusted_proxies"] = ["10.0.0.0/8"]
        declared = facts()
        declared["origin"] = "https://other.example"
        declared["proxy_sanitizes_headers"] = False
        result = assess(cfg=cfg, declared=declared)
        for code in (
            "origin-host-not-allowed", "trusted-proxy-must-be-exact-addresses",
            "trusted-proxy-must-match-immediate-peer",
            "forwarded-header-sanitization-unconfirmed",
        ):
            self.assertIn(code, result["findings"])

    def test_proxy_must_preserve_effective_https_origin(self):
        declared = facts()
        declared["forwarded_headers"] = False
        self.assertIn("forwarded-origin-required-for-loopback-http", assess(declared=declared)["findings"])
        declared = facts()
        declared["proxy_peer"] = "10.1.2.4"
        cfg = config()
        cfg["remote"]["trusted_proxies"] = ["10.1.2.4"]
        self.assertIn("proxy-peer-must-be-loopback", assess(cfg=cfg, declared=declared)["findings"])

    def test_vpn_fixed_bind_requires_startup_order(self):
        declared = facts()
        declared["vpn_ready_before_proxy"] = False
        self.assertIn("vpn-startup-order-unconfirmed", assess(declared=declared)["findings"])
        declared["proxy_bind"] = "0.0.0.0"
        result = assess(declared=declared)
        self.assertIn("restricted-listener-address-required", result["findings"])
        self.assertIn("vpn-listener-address-mismatch", result["findings"])

    def test_vpn_shared_address_space_and_origin_allowlist(self):
        declared = facts()
        declared["proxy_bind"] = declared["vpn_address"] = "100.64.1.2"
        self.assertEqual(assess(declared=declared)["findings"], [])
        cfg = config()
        cfg["remote"]["allowed_origins"] = ["http://other.example"]
        self.assertIn("invalid-allowed-origins", assess(cfg=cfg)["findings"])
        cfg["remote"]["browser_ui"] = False
        self.assertIn("browser-session-not-enabled", assess(cfg=cfg)["findings"])

    def test_public_never_approved_and_all_proxies_reviewed(self):
        for proxy in ("nginx", "apache", "caddy"):
            result = assess("public-https", proxy)
            self.assertEqual(result["status"], "review-required")
            self.assertFalse(result["apply_allowed"])
            self.assertIn("explicit-public-exposure-approval", result["runtime_checks"])

    def test_malformed_values_fail_closed(self):
        for declared in ({}, {"origin": 123}, {"origin": "https://user:secret@host"},
                         {"origin": "https://host/path"}):
            result = assess(declared=declared)
            self.assertEqual(result["status"], "blocked")
            self.assertNotIn("secret", json.dumps(result))
        self.assertIn("invalid-config", assess(cfg=[])["findings"])


if __name__ == "__main__":
    unittest.main()
