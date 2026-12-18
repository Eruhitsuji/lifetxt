# Remote Safe Mode

Remote Safe Mode exposes a small authenticated read surface for life.txt workspaces. It is disabled by default, keeps authoritative files local, and does not enable authoritative remote mutations.

## Security model

Set `remote.enabled: true` to expose the Remote API. Every API request authenticates as a configured principal. The built-in roles are `owner`, `editor`, `reader`, and `auditor`; they expand to explicit `read`, `write`, `admin`, and `audit` scopes. Project, group, owner, and visibility grants are checked in addition to scopes.

Bearer secrets are never stored in configuration or client profiles. A principal references an environment variable through `token_env`. A trusted reverse proxy may assert `X-Lifetxt-Principal` only when the direct peer belongs to `remote.trusted_proxies`; forwarded protocol and host headers are trusted only from those peers.

Non-loopback access requires HTTPS. `remote.allow_loopback_http` exists only for local development. Absolute local paths, credential-shaped fields, raw source text, and detailed parser diagnostics are removed or redacted from Remote responses.

The audit sink must not be the authoritative life.txt input or writable file. Remote startup fails when `remote.audit_log` aliases an authoritative source.

### Single-worker deployment

Remote Safe Mode's per-principal rate limiting and its opaque browser-session store are both process-local, in-memory state with no shared backend. `lifetxt serve` itself has no `--workers` flag and can only ever launch one process. If the ASGI application is instead launched directly by an external multi-worker manager (gunicorn, `uvicorn --workers N`, or a PaaS platform's default multi-worker mode), a request landing on a different worker than the one that authenticated or rate-limited it sees a different counter and a different session table -- silently weakening login throttling and producing inconsistent session behavior.

When `remote.enabled` is true, the server refuses to start if it detects the `WEB_CONCURRENCY` environment variable (a de facto standard several platforms and process managers set for this purpose) set above `1`. This detection is best-effort: it does not cover every possible multi-worker deployment topology, and its absence is not a guarantee of a safe single-worker deployment. Set `remote.allow_multi_worker: true` to start anyway, accepting reduced throttling and session consistency across workers.

## Protocol negotiation

Remote protocol version 1 remains the compatibility default when no version header is sent. New clients should request version 2:

```http
X-Lifetxt-Remote-Version: 2
```

Every API response includes:

```text
X-Lifetxt-Remote-Version
X-Lifetxt-Remote-Min-Version
X-Lifetxt-Remote-Capability-Revision
X-Request-ID
```

Unsupported versions fail with `REMOTE_VERSION_UNSUPPORTED` and HTTP 426. Version 2 adds browser sessions, CSRF/origin checks, the resource catalog, aggregate diagnostics, capability revision negotiation, and the `workspace-sync-snapshot` feature.

## Configuration example

```json
{
  "remote": {
    "enabled": true,
    "browser_ui": true,
    "allow_loopback_http": false,
    "rate_limit_per_minute": 120,
    "browser_login_rate_limit_per_minute": 10,
    "browser_session_ttl_seconds": 28800,
    "browser_session_idle_seconds": 1800,
    "browser_session_max": 256,
    "session_cookie_name": "lifetxt_remote_session",
    "csrf_header": "X-CSRF-Token",
    "allowed_origins": ["https://life.example.test"],
    "audit_log": ".cache/lifetxt/remote-audit.jsonl",
    "audit_max_bytes": 5242880,
    "principals": [
      {
        "id": "alice",
        "role": "editor",
        "token_env": "LIFETXT_REMOTE_ALICE_TOKEN",
        "projects": ["web"],
        "groups": ["engineering"],
        "visibilities": ["public", "shared", "team"]
      }
    ],
    "trusted_proxies": ["10.0.0.0/8"]
  }
}
```

Set the secret outside the configuration file:

```console
export LIFETXT_REMOTE_ALICE_TOKEN='replace-with-a-random-secret'
```

`allowed_origins` accepts only bare HTTP(S) origins. Cookie and CSRF header names must be valid HTTP tokens. Invalid session configuration fails at server startup.

## Browser session

Enable `remote.browser_ui` and open `/remote`. The browser exchanges a Bearer token once for an opaque server-side session. The token is cleared from the page after login and is never written to local storage, session storage, cookies, profiles, responses, or audit details.

The session cookie is:

- opaque and server-side;
- `HttpOnly`;
- `SameSite=Strict`;
- `Secure` outside the explicit loopback-development exception;
- restricted to `/api/remote/`;
- invalidated by logout, principal removal/disablement, expiry, eviction, or server restart.

Unsafe browser-session requests require both the configured CSRF header and an exact allowed `Origin`. Login also requires an exact allowed origin and has a separate per-client rate limit. Logging in again rotates the cookie and revokes the previous session.

Browser-session endpoints require protocol version 2:

```text
POST /api/remote/v1/browser/login
GET  /api/remote/v1/browser/session
POST /api/remote/v1/browser/logout
```

## HTTP read surface

Compatibility routes:

```text
GET  /api/remote/v1/capabilities
GET  /api/remote/v1/session
GET  /api/remote/v1/snapshot
GET  /api/remote/v1/tickets
GET  /api/remote/v1/projects
GET  /api/remote/v1/audit
POST /api/remote/v1/write-check
```

Protocol-version-2 routes:

```text
GET /api/remote/v1/resources
GET /api/remote/v1/resources/{resource}
GET /api/remote/v1/diagnostics
```

### Workspace sync snapshot

With protocol version 2, `GET /api/remote/v1/snapshot` is the read foundation
for server-authoritative multi-device access. In addition to the legacy ticket
and project fields, it returns:

- the aggregate workspace `revision` that a later guarded mutation must name;
- `items`, filtered through the authenticated principal's normal access grants;
- an opaque `workspace.workspace_id` and ordered opaque source IDs;
- each source's role, visibility default, existence, and whether it is the one
  configured write target; and
- aggregate diagnostic counts without source text, item IDs, or filesystem paths.

The opaque IDs are protocol identity, not server paths. Generated, archive,
readonly, and reference sources are never marked writable. The response never
contains configuration secrets, token/session/audit/backup state, raw source
text, or attachment bytes. If any source changes while the snapshot is being
built, the server returns `REMOTE_SNAPSHOT_REVISION_CHANGED` (HTTP 409); the
client must retry instead of combining states from different revisions.

Protocol version 1 keeps its legacy snapshot shape. This snapshot remains a
read contract: it does not enable offline writes, local file replication, or
automatic conflict resolution.

### Authoritative item mutations

Set `remote.item_writes_enabled: true` to advertise protocol-v2
`item-mutations`. `POST /api/remote/v1/item-mutations` accepts only `create`,
`update`, and `delete` against the configured writable source. Every request
requires `write` scope, exact aggregate `If-Match`, and a stable
`transaction_id`. The server assigns create IDs; update/delete require one
unique canonical ID. Successful operations append Native History evidence in
the same per-file CAS. This remains online-only and creates no replica
tombstones.

### Authenticated backup run operation

Remote protocol v2 can advertise `operations.backup_run` when scheduled backup,
durable Remote audit, and a narrow service-control command are all configured.
Only a principal explicitly granted `backup:run` may submit
`POST /api/remote/v1/operations/backup-runs`; the built-in owner, admin, and
write scopes do not grant it. Send a fresh `Idempotency-Key`. Browser sessions
also send their CSRF header and same-origin `Origin` header. A `202` response is
an asynchronous admission, not proof that local creation or remote upload
succeeded; poll its `status_url` and inspect the separate `local` and `remote`
statuses.

The request accepts no unit, command, path, target, retention, or credential.
The configured argv prefix is always followed by exactly
`start lifetxt-backup.service`, whose `ExecStart` remains `lifetxt backup
run-scheduled`. Example application configuration:

```yaml
remote:
  audit_log: /var/lib/lifetxt/remote-audit.jsonl
  backup_run:
    enabled: true
    service_command: [/bin/systemctl, --no-ask-password]
    cooldown_seconds: 900
```

For a system service that retains `NoNewPrivileges=true`, do not use `sudo` in
this command: Linux prevents that process from acquiring privileges. Instead,
configure `server-init` to generate a root-owned Polkit rule by setting
`service_control.remote_backup_polkit_rule_path` to (for example)
`/etc/polkit-1/rules.d/60-lifetxt-remote-backup.rules`. The rule authorizes only
the configured service user, the `start` verb, and `lifetxt-backup.service` via
systemd D-Bus. This path requires Polkit 0.106 or newer with an effective
JavaScript `.rules` backend. `server-init` fails closed before displaying or
writing the rule when `/usr/bin/pkaction --version` is missing, fails, cannot be
parsed, or reports an older version. There is no broad legacy `.pkla` fallback.
Install the reviewed rule as root, reload Polkit if required by the distribution,
and verify as the service user:

```sh
sudo -u lifetxt /bin/systemctl --no-ask-password start lifetxt-backup.service
```

If that exact verification requests interactive authentication or exits
non-zero, remove the rule and keep Remote `backup:run` disabled. Confirm that
`stop lifetxt-backup.service` and another unit are still denied. Scheduled
backup through `lifetxt-backup.timer` remains independent on unsupported hosts.

The separate sudo wrapper remains for interactive `server-update`; it is not
the Remote Web process's dispatch path. If Remote Safe Mode is disabled,
the audit sink or runner is unavailable, or `backup.enabled` is false, the
operation is not advertised and CLI/systemctl remains the run-now interface.

The shared read backend currently publishes:

- `items`: visible items with text, type, project, open-only, and bounded-result filters;
- `tickets`: visible tickets filtered by project, status, and assignee, with bounded default-size cursor pagination (see below);
- `ticket-detail`: one visible ticket's full detail (fields, relations, incoming links, time totals), given its `id`; a nonexistent ID and an existing-but-invisible ID produce the identical `REMOTE_TICKET_NOT_FOUND` error;
- `projects`: project summaries derived from the same visible item set;
- `ticket-report`: the shared ticket/project aggregation contract;
- `links`: relation records filtered by ID, direction, and relation;
- `status`: latest visible status records;
- `agenda`: visible records in a bounded time range;
- `search`: safe search over visible items, projects, and people; an opt-in `fuzzy=true` parameter matches small typos/omissions via the same primitive as CLI `search --fuzzy`/`find --fuzzy` and `/api/items?fuzzy=true`, with exact matches always ranked first;
- `next`: actionable items from the same shared definition `lifetxt next`, the TUI `/next` view, and the MCP `get_next_actions` tool use, filtered by `project`, `assignee`, and a bounded `limit` (default unbounded, maximum 1000); an item blocked by a dependency the principal cannot see stays excluded rather than being promoted to actionable.

Unknown resources and unsupported parameters fail closed. All resources use the same principal filtering and source revision. Diagnostics contain aggregate severity/code counts and operational checks, not record text, source paths, or parser messages.

Example request:

```http
GET /api/remote/v1/resources/tickets?project=web&status=review&limit=50
Authorization: Bearer <token>
X-Lifetxt-Remote-Version: 2
```

### Tickets pagination

A `tickets` request without `limit` returns at most 200 tickets rather than every visible ticket; an explicit `limit` still behaves as before, up to the existing cap of 5000. The response's `data` gains two fields: `next_cursor` (the last returned ticket's ID, or `null` when this page reached the end of the visible set) and `has_more`. Pass `next_cursor` back as `cursor` to continue: only tickets sorting strictly after that ID are returned, in the resource's existing deterministic ID order.

A client paginating across several requests can optionally pass `since_revision` (the `revision` value from an earlier page). If the workspace changed since then, the request fails with `REMOTE_RESOURCE_REVISION_CHANGED` instead of silently returning a page mixed from a different revision; the client should restart pagination from the first page. Omitting `since_revision` preserves today's behavior exactly: each page independently reports its own `revision` with no consistency check.

```http
GET /api/remote/v1/resources/tickets?limit=50&cursor=TK-0050
Authorization: Bearer <token>
X-Lifetxt-Remote-Version: 2
```

This pagination contract currently applies only to `tickets`; every other resource above keeps its existing unbounded-unless-`limit`-is-given behavior.

## Historical Git evidence (opt-in, #728)

`GET /api/remote/v1/historical` exposes a bounded, read-only view of the
same Git historical evidence `lifetxt show --revision`/`--as-of` and
`lifetxt query --revision` already read locally
(`lifetxt.historical_temporal.read_historical_snapshot`). It reuses that
reader unmodified -- there is no second Git revision/as-of resolution here.

This route is disabled by default and requires two independent opt-ins:

- `remote.historical_reads_enabled: true` in the deployment configuration.
- The requesting principal's `scopes` must explicitly include `historical`.
  A plain `read` role/scope never implies historical access; every built-in
  role must add `historical` explicitly, mirroring how MCP's `read`/
  `assist`/`full` permission profiles never infer a broader grant from a
  narrower one.

Only two selectors are exposed, matching the #727 disclosure-policy
investigation's decision:

```http
GET /api/remote/v1/historical?revision=<full-commit-sha>
GET /api/remote/v1/historical?as_of=2026-01-01T00:00:00Z&ref=main&limit=200
Authorization: Bearer <token>
X-Lifetxt-Remote-Version: 2
```

`revision` (exact commit) and `as_of` (bounded, deterministic committer-time
cutoff, with an optional `ref`) are mutually exclusive, matching
`read_historical_snapshot`'s own contract. `limit` bounds the returned item
count (default 200, maximum 1000). There is no revision-listing/history-
browsing endpoint and no way to pass an arbitrary Git object ID or path --
only the server's own already-configured source files are ever read.

**Disclosure is conjunctive.** A historical record is only returned when
both (a) its own historical `project`/`visibility`/`owner`/`groups`
metadata grants access under the requesting principal, using the same
`project`/`visibility`/`owner`/`groups` checks every other resource above
uses, and (b) a currently-existing record with the same ID, if any, also
grants access under current policy. When the two disagree, the more
restrictive one wins -- a record that was shared historically but is
private now stays denied, and a record that is private historically but
shared now also stays denied.

A Git-free workspace, an unknown/invalid revision, or a source missing at
the selected commit fails the request with `REMOTE_HISTORICAL_UNAVAILABLE`
(422); it never falls back to current state. Every historical read is
recorded through the existing `remote.audit_log` mechanism (never raw
historical content, secret-shaped values, or local paths), naming the
selector, the resolved commit, the returned/denied counts, and the
classification (`served`/`denied`).

## Dependency-free client

Profiles are stored with `remote-profile-v3`. A version-2 profile is migrated in memory to version 3 by adding TLS verification and protocol-version defaults. Profiles contain only the URL, TLS preference, protocol version, and token environment-variable name.

```console
lifetxt remote profile-set home https://life.example.test \
  --token-env LIFETXT_REMOTE_TOKEN \
  --protocol-version 2

lifetxt remote profile-list
lifetxt remote profile-show home
lifetxt remote test home
lifetxt remote resources home
lifetxt remote get home tickets --param project=web --param status=review
lifetxt remote diagnose home
lifetxt remote snapshot home
lifetxt remote export home snapshot.json
lifetxt remote tui home
lifetxt remote profile-remove home
```

The client sends a request ID, an offset-aware client timestamp, and the selected protocol version. It rejects a server that omits negotiation headers for protocol 2 or returns a different version.

## Choosing a surface for multiple people

When the selected named workspace has a `collaboration` section and
`remote.enabled: true` with configured principals, the ordinary Web UI also
authenticates each member and enforces workspace roles. Opening `/`, `/planner`,
`/capture`, or `/state` redirects to sign-in. At `/web-login`, each person enters
their own principal token once; it is exchanged for an opaque HttpOnly browser
session and is not stored in local or session storage. The UI shows the signed-in
principal, selected workspace, role, and viewer read-only state.

`owner` and `editor` can use supported shared-workspace operations within their
principal scopes. `viewer` is read-only. The server rechecks authorization on
each request; workspace roles alone do not grant server-administration APIs.
The deployment-wide `api.token` and proxy sign-in are not per-person identity or
workspace membership. A record's `person:` or `assignee:` field is not an access
grant.

Personal Context, notifications, messages, timers, and work-session routes are
currently unavailable in the standard multi-person Web UI because they do not
have per-person storage. Per-item ACLs are also not provided. Workspace members
can read the selected shared life.txt sources, so review which records belong in
that workspace before adding members.

For the initial multi-person deployment, restrict access to a private network,
including VPN, and do not expose the ordinary Web UI directly to the public
Internet. Enforce VPN membership at the VPN, firewall, or trusted deployment
boundary. lifetxt does not infer VPN identity from arbitrary proxy headers.
Non-loopback access requires HTTPS or an authenticated encrypted tunnel. If a
TLS-terminating reverse proxy is used, configure only the immediate trusted
proxy in `remote.trusted_proxies`.

Set `remote.enabled: true`, configure the existing `remote.principals` and the
workspace's `collaboration.members`, and provide each principal token through
the environment variable named by `token_env`. For configuration examples and
the separate Remote surface, see [Workspace collaboration authorization](#workspace-collaboration-authorization).

## Workspace collaboration authorization

When the selected named workspace has a `collaboration` section, each Remote
workspace read is checked against that workspace's membership on every request.
The protocol-v2 snapshot and capability response include only the authenticated
principal's role and bounded effective permissions. A non-member is denied;
membership does not expose other workspaces or local source paths. Ordinary
item writes require both the existing Remote `write` scope and workspace
`owner`/`editor` permission, followed by the existing item/source policy and
exact-revision checks. `viewer` is read-only. A missing collaboration section
keeps the previous behavior.

For an owner who also has the principal's existing `admin` scope, protocol v2
negotiates the member-management API. The CLI reads a configuration revision
with `member-list`; pass that exact value to one change. A stale revision is a
conflict and must be resolved by listing again, not retried automatically:

```console
lifetxt remote member-list home --workspace team
lifetxt remote member-add home --workspace team --principal bob --role editor --config-revision <revision>
lifetxt remote member-role home --workspace team --principal bob --role viewer --config-revision <revision>
lifetxt remote member-remove home --workspace team --principal bob --config-revision <revision>
```

Only existing configured principal IDs can be added. The API never accepts
credentials, and it rejects removal or demotion of the last active owner.
Membership changes use the server's atomic configuration compare-and-set,
take effect on the next request, and emit bounded Remote audit evidence.

The authenticated `/remote` page shows the selected workspace, signed-in
principal, and active role. Authorized owners can list and manage members there;
the page asks before removal and owner demotion, refreshes after a stale
configuration conflict, and never retries the change automatically. Its recent
activity list displays Native History actor IDs when present, using the stable
ID as the fallback after a member is renamed or removed. The interface adapts
to narrow screens and chooses English or Japanese from the browser language.
Invitation, credential creation, presence, and offline collaboration are not
part of this first slice.

## Write boundary

Every admitted remote write requires an exact `If-Match` revision. Missing revisions fail with `REVISION_REQUIRED`; stale revisions fail with `REVISION_CONFLICT`.

`POST /api/remote/v1/write-check` verifies authentication, write scope, browser-session CSRF/origin protection, and exact revision handling. It always returns `authoritative_mutation: false`. Authoritative Remote mutations remain disabled until an operation publishes and enforces complete permission, privacy, event-history, clock, idempotency, multi-target transaction, and recovery contracts.


For writable non-loopback Web deployment, require HTTPS or an authenticated
encrypted tunnel. Bearer authentication and `--insecure-public` do not encrypt
traffic. `serve`/`web` preserve the immediate peer by disabling Uvicorn proxy
middleware; configure existing `remote.trusted_proxies` for TLS proxies.
See [Web transport security](web-transport-security.md) for deployment and upgrade steps.


## Attachment chunk platform policy

Chunk reads require the [optional confined Linux helper](attachment-snapshot-helper.md).
Linux is the official target; other OS are unofficial for this feature.
Without verified prerequisites, chunk reads fail closed. Existing response
fields and offset/limit clamping are preserved; other attachment operations
retain their existing policies.

## Personal workspace isolation

Set `personal_owner` on a named workspace to the ID of its sole configured
collaboration owner. Give it a separate source file from every other workspace.
For example, add `"personal_owner": "alice"` to Alice's workspace and configure
`"collaboration": {"members": {"alice": {"role": "owner"}}}`.
Personal membership is managed in server configuration. Overlapping physical
source files are rejected.

Each Web server serves one selected workspace. Run separate authenticated
collaboration processes for personal and shared workspaces, behind authenticated
HTTPS or an authenticated encrypted tunnel. Verify that other users cannot access
the personal workspace. Separately protect attachment, backup, log and other
storage paths with OS permissions. Existing files and permissions are unchanged.
Stop the services and review filesystem ownership and configuration when changing
storage locations.

### Browser login attempt limits

Standard Web and Remote browser login share a process-local attempt budget.
The per-peer limit is `remote.browser_login_rate_limit_per_minute` (default 10).
The aggregate limit is 120 attempts per 60 seconds. Successful attempts count
too. Excess attempts receive HTTP 429; retry after the window expires.

Limits are not shared across workers or instances. Use HTTPS and an
authenticated ingress for external access, and configure rate limiting at the
proxy. Clients seen as the same peer share a limit.

### Independent workspace membership review

Assign a separate principal the workspace role `auditor` and the Remote
`read` scope. Use a Remote principal with role `reader` and its own token
environment variable. Configure `remote.audit_log` on protected storage.
An auditor can review membership operations for that workspace through
`GET /api/remote/v1/workspace/audit?workspace=team` with
`X-Lifetxt-Remote-Version: 2`, or sign in at `/remote`. The role does not
grant workspace content access or membership administration. Owners can assign
the role in the member panel or with `remote member-role` and the current
configuration revision.

The endpoint returns a bounded recent portion of the configured audit log,
filtered to the selected workspace. Audit appends are best effort and the log
can rotate. An empty result does not prove no changes occurred. Protect and
archive logs externally for durable evidence. Server administrators can change
configuration and logs, so this role alone cannot enforce separation against
a server administrator. Keep auditor credentials separate from owner credentials.
