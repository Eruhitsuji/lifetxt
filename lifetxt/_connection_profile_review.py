"""Static review of declared connection profiles. Never applies or probes them.

A clean result is a request for review, not proof of a secure deployment.
"""

import ipaddress
import re

from .web_transport import origin_parts

_ACCESS = {"loopback", "ssh-tunnel", "lan-https", "vpn-https", "public-https"}
_PROXY = {"none", "nginx", "apache", "caddy"}
_ENV = re.compile(r"[A-Z_][A-Z0-9_]*", re.ASCII)


def _address(value):
    try:
        return ipaddress.ip_address(value) if isinstance(value, str) else None
    except ValueError:
        return None


def _principal_configured(remote):
    rows = remote.get("principals")
    if isinstance(rows, dict):
        rows = [dict(row, id=key) for key, row in rows.items() if isinstance(row, dict)]
    if not isinstance(rows, list):
        return False
    return any(
        isinstance(row, dict)
        and isinstance(row.get("id"), str) and bool(row["id"].strip())
        and not row.get("disabled", False)
        and isinstance(row.get("token_env"), str)
        and bool(_ENV.fullmatch(row["token_env"]))
        for row in rows
    )


def _exact_peers(values):
    if not isinstance(values, (list, tuple)):
        return None
    peers = set()
    for value in values:
        if not isinstance(value, str):
            return None
        try:
            network = ipaddress.ip_network(value, strict=False)
        except ValueError:
            return None
        if network.prefixlen != network.max_prefixlen:
            return None
        peers.add(network.network_address)
    return peers


def _assess_connection_profile(*, access, proxy, config, facts=None):
    """Assess declared settings without reading credentials or probing services."""
    findings = []

    def add(code):
        if code not in findings:
            findings.append(code)

    if not isinstance(access, str) or access not in _ACCESS:
        add("unknown-access")
    if not isinstance(proxy, str) or proxy not in _PROXY:
        add("unknown-proxy")
    if facts is None:
        facts = {}
    if not isinstance(config, dict) or not isinstance(facts, dict):
        add("invalid-config")
        config, facts = {}, {}
    web = config.get("web") or {}
    remote = config.get("remote") or {}
    if not isinstance(web, dict) or not isinstance(remote, dict):
        add("invalid-config")
        web, remote = {}, {}

    if web.get("bind", "127.0.0.1") != "127.0.0.1":
        add("application-must-bind-loopback")
    peers = _exact_peers(remote.get("trusted_proxies") or [])
    if peers is None:
        add("trusted-proxy-must-be-exact-addresses")

    external = access in ("lan-https", "vpn-https", "public-https")
    if not external:
        if proxy != "none":
            add("unexpected-proxy")
        if peers:
            add("unexpected-trusted-proxy")
    else:
        if proxy == "none":
            add("external-access-requires-https-proxy")
        raw_origin = facts.get("origin")
        origin = origin_parts(raw_origin) if isinstance(raw_origin, str) else None
        if not origin or origin[0] != "https":
            add("https-origin-required")
        hosts = web.get("allowed_hosts")
        if not isinstance(hosts, (list, tuple)) or not hosts or any(
            not isinstance(host, str) or not host.strip() or "*" in host for host in hosts
        ):
            add("explicit-host-allowlist-required")
        allowed_hosts = {
            host.strip().strip("[]").lower()
            for host in hosts if isinstance(host, str)
        } if isinstance(hosts, (list, tuple)) else set()
        if origin and origin[1].lower() not in allowed_hosts:
            add("origin-host-not-allowed")
        extra_origins = remote.get("allowed_origins", [])
        if not isinstance(extra_origins, (list, tuple)):
            add("invalid-allowed-origins")
        else:
            for value in extra_origins:
                parts = origin_parts(value.removesuffix("/")) if isinstance(value, str) else None
                if not parts or parts[0] != "https" or parts[1].lower() not in allowed_hosts:
                    add("invalid-allowed-origins")
        if remote.get("browser_ui") is not True:
            add("browser-session-not-enabled")
        if remote.get("enabled") is not True or not _principal_configured(remote):
            add("authenticated-remote-principal-required")
        if facts.get("authentication_enforced") is not True:
            add("authentication-enforcement-unconfirmed")
        if facts.get("tls_configured") is not True:
            add("tls-configuration-unconfirmed")
        if facts.get("firewall_configured") is not True:
            add("firewall-configuration-unconfirmed")
        if facts.get("asgi_proxy_headers_disabled") is not True:
            add("asgi-proxy-boundary-unconfirmed")

        listener = _address(facts.get("proxy_bind"))
        if listener is None:
            add("proxy-listener-address-required")
        elif access in ("lan-https", "vpn-https") and (
            listener.is_unspecified or listener.is_loopback or listener.is_multicast
            or (access == "lan-https" and not listener.is_private)
        ):
            add("restricted-listener-address-required")

        forwarded = facts.get("forwarded_headers")
        if forwarded not in (True, False) or not isinstance(forwarded, bool):
            add("forwarded-header-policy-required")
        elif forwarded:
            peer = _address(facts.get("proxy_peer"))
            if not peer or peers != {peer}:
                add("trusted-proxy-must-match-immediate-peer")
            if peer and (peer.version != 4 or not peer.is_loopback):
                add("proxy-peer-must-be-loopback")
            if facts.get("proxy_sanitizes_headers") is not True:
                add("forwarded-header-sanitization-unconfirmed")
        else:
            if peers:
                add("unexpected-trusted-proxy")
            add("forwarded-origin-required-for-loopback-http")

        if access == "vpn-https":
            vpn = _address(facts.get("vpn_address"))
            if not vpn or vpn.is_unspecified or vpn.is_loopback or listener != vpn:
                add("vpn-listener-address-mismatch")
            if facts.get("vpn_ready_before_proxy") is not True:
                add("vpn-startup-order-unconfirmed")

    checks = [
        "verify-effective-bind-and-firewall",
        "verify-host-origin-and-authentication-on-all-routes",
    ]
    if access == "ssh-tunnel":
        checks.append("verify-ssh-authentication-and-loopback-forwarding")
    if external:
        checks += [
            "verify-certificate-and-renewal",
            "verify-proxy-headers-and-direct-access",
            "verify-service-startup-and-restart",
            "security-and-operations-approval",
        ]
    if access == "public-https":
        checks.append("explicit-public-exposure-approval")
    return {
        "status": "blocked" if findings else "review-required",
        "apply_allowed": False,
        "findings": findings,
        "runtime_checks": checks,
    }
