"""Explicit, authenticated, dependency-free Remote Safe Mode Python adapter."""

import ipaddress
import math
import re
from urllib.parse import urlsplit

from .model import normalize_status, normalize_type, VALID_STATUSES, VALID_TYPES
from .remote_access import REMOTE_PROTOCOL_CURRENT, REMOTE_PROTOCOL_MIN
from .remote_backend import RESOURCE_NAMES


_PREFIX = "/api/remote/v1/"
_REVISION = re.compile(r"[0-9a-f]{64}")
_TRANSACTION = re.compile(r"[A-Za-z0-9_.:-]{1,128}")


class RemoteError(RuntimeError):
    """A safe transport/protocol error; no URL, token or raw server body."""

    def __init__(self, code, status=None):
        self.code = code
        self.status = status
        super().__init__(
            "Remote request failed (%s%s)."
            % (code, "" if status is None else ", HTTP %s" % status)
        )


def _base_url(url):
    if not isinstance(url, str) or any(
        char.isspace() or ord(char) < 32 or char in "\\%" for char in url
    ):
        raise ValueError("Expected an explicit HTTP(S) base URL.")
    try:
        parsed = urlsplit(url)
        port = parsed.port
        hostname = parsed.hostname
        if (
            not hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.scheme not in ("http", "https")
            or parsed.query
            or parsed.fragment
            or "?" in url
            or "#" in url
            or port == 0
        ):
            raise ValueError
        if not re.fullmatch(r"(?:/[A-Za-z0-9._~-]+)*/?", parsed.path) or any(
            part in (".", "..") for part in parsed.path.split("/")
        ):
            raise ValueError
        if parsed.scheme == "http":
            # No DNS-name substring or ambient DNS resolution is trusted for
            # plaintext bearer authentication, only literal loopback IPs.
            if not ipaddress.ip_address(hostname).is_loopback:
                raise ValueError
    except ValueError:
        raise ValueError(
            "Use HTTPS or a literal loopback HTTP base URL; no credentials, query or fragment."
        ) from None
    return url.rstrip("/")


def _nonempty(value, label):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError("%s must be a nonempty exact string." % label)
    return value


def _mutation_arguments(revision, transaction_id):
    if not isinstance(revision, str) or not _REVISION.fullmatch(revision):
        raise ValueError("An exact revision from a Remote snapshot is required.")
    if not isinstance(transaction_id, str) or not _TRANSACTION.fullmatch(
        transaction_id
    ):
        raise ValueError(
            "An explicit transaction ID (1-128 safe characters) is required."
        )


class RemoteClient:
    """Explicit server endpoint; construction never contacts the server.

    Remote responses are the server's JSON contracts (not local Items).
    The caller owns any caching and chooses when to fetch a new revision.
    """

    def __init__(
        self,
        url,
        *,
        token_env="LIFETXT_REMOTE_TOKEN",
        protocol_version=REMOTE_PROTOCOL_CURRENT,
        timeout=20,
        allow_writes=False,
    ):
        url = _base_url(url)
        if not isinstance(token_env, str) or not re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]*", token_env
        ):
            raise ValueError("token_env must name an environment variable.")
        if (
            type(protocol_version) is not int
            or not REMOTE_PROTOCOL_MIN <= protocol_version <= REMOTE_PROTOCOL_CURRENT
        ):
            raise ValueError("Unsupported Remote protocol version.")
        if (
            type(timeout) not in (int, float)
            or not math.isfinite(timeout)
            or not 0 < timeout <= 120
        ):
            raise ValueError("timeout must be positive and at most 120 seconds.")
        if type(allow_writes) is not bool:
            raise TypeError("allow_writes must be a boolean.")
        self._profile = {
            "url": url,
            "token_env": token_env,
            "protocol_version": protocol_version,
            "verify_tls": True,
        }
        self._timeout = timeout
        self._allow_writes = allow_writes

    def _get(self, route, params=None):
        from .remote_client import request

        return request(
            self._profile,
            "GET",
            route,
            params=params,
            timeout=self._timeout,
            strict=True,
        )[0]

    def capabilities(self):
        return self._get(_PREFIX + "capabilities")

    def session(self):
        return self._get(_PREFIX + "session")

    def snapshot(self):
        """Fetch the server-authorized snapshot and its authoritative revision."""
        return self._get(_PREFIX + "snapshot")

    def diagnostics(self):
        return self._get(_PREFIX + "diagnostics")

    def resources(self):
        return self._get(_PREFIX + "resources")

    def resource(self, name, **params):
        """Fetch one known Remote Safe Mode resource, including its revision."""
        if name not in RESOURCE_NAMES:
            raise ValueError("Unknown Remote Safe Mode resource.")
        return self._get(
            _PREFIX + "resources/" + name,
            {k: v for k, v in params.items() if v is not None},
        )

    def items(self, **params):
        return self.resource("items", **params)

    def agenda(self, **params):
        return self.resource("agenda", **params)

    def next_actions(self, **params):
        return self.resource("next", **params)

    def search(self, q, **params):
        return self.resource("search", q=q, **params)

    def tickets(self, **params):
        return self.resource("tickets", **params)

    def ticket_detail(self, item_id):
        return self.resource("ticket-detail", id=_nonempty(item_id, "item_id"))

    def projects(self):
        return self.resource("projects")

    def notes(self, **params):
        return self.resource("notes", **params)

    def _mutate(self, operation, payload, revision, transaction_id):
        from .remote_client import request
        from .remote_client_writes import ITEM_MUTATION_ROUTE

        if not self._allow_writes:
            raise RemoteError("REMOTE_WRITES_NOT_OPTED_IN")
        if self._profile["protocol_version"] < 2:
            raise RemoteError("REMOTE_VERSION_REQUIRED")
        _mutation_arguments(revision, transaction_id)
        capabilities = self.capabilities()
        if not isinstance(capabilities, dict):
            raise RemoteError("REMOTE_INVALID_CAPABILITIES")
        features = capabilities.get("features")
        policy = capabilities.get("mutation_policy")
        if (
            not isinstance(features, list)
            or "item-mutations" not in features
            or not isinstance(policy, dict)
            or policy.get("item_mutations_enabled") is not True
            or not isinstance(policy.get("item_operations"), list)
            or operation not in policy["item_operations"]
        ):
            raise RemoteError("REMOTE_ITEM_WRITES_DISABLED")
        body = dict(payload, operation=operation, transaction_id=transaction_id)
        # No automatic snapshot refresh or retry, even on conflict/timeout.
        # The server remains responsible for authorization and atomic CAS.
        return request(
            self._profile,
            "POST",
            ITEM_MUTATION_ROUTE,
            payload=body,
            revision=revision,
            timeout=self._timeout,
            strict=True,
        )[0]

    def create_item(
        self, kind, title, *, revision, transaction_id, status=None, details=None
    ):
        """Create through the server; the server assigns the canonical ID."""
        kind = normalize_type(kind)
        if status is None:
            status = "[N]" if kind in ("N", "J") else "[ ]"
        status = normalize_status(status)
        if kind not in VALID_TYPES or status not in VALID_STATUSES:
            raise ValueError("Invalid item type or status.")
        title = _nonempty(title, "title")
        if details is None:
            details = {}
        if not isinstance(details, dict) or any(
            not isinstance(key, str)
            or not key
            or key.casefold() in {"id", "record"}
            or any(char.isspace() or char in ':"' for char in key)
            for key in details
        ):
            raise ValueError("Creation details must omit id and special record fields.")
        return self._mutate(
            "create",
            {
                "item": {
                    "type": kind,
                    "title": title,
                    "status": status,
                    "details": details,
                }
            },
            revision,
            transaction_id,
        )

    def update_item(
        self, item_id, *, revision, transaction_id, title=None, status=None
    ):
        """Patch title/status only; other fields remain on the server.

        Detail replacement and specialized ticket/history mutations are outside
        this facade; never reconstruct a full record from a redacted response.
        """
        item_id = _nonempty(item_id, "item_id")
        patch = {}
        if title is not None:
            patch["title"] = _nonempty(title, "title")
        if status is not None:
            status = normalize_status(status)
            if status not in VALID_STATUSES:
                raise ValueError("Invalid item status.")
            patch["status"] = status
        if not patch:
            raise ValueError("Provide a title or status change.")
        return self._mutate(
            "update", {"item_id": item_id, "item": patch}, revision, transaction_id
        )
