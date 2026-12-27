# Platform-neutral Core import boundary

`import lifetxt` is the backward-compatible package surface for CLI, Web, and
Remote integrations. It now imports only model, parser, and serializer basics.
Embedding consumers should use `lifetxt.core` for authoritative parser,
conversion, quick-input, and priority-matrix operations.

The CLI entrypoint calls `lifetxt.bootstrap_legacy_surfaces()` before dispatch.
This preserves the existing integration compatibility behavior without putting
those side effects on the embedding import path. The refactor is
platform-neutral and contains no Cloudflare-specific conditionals.

`tests.test_core_import_boundary` records comparable cold import/module-graph
evidence for package-root and Core imports. These measurements are evidence
for the boundary decision, not a public performance guarantee.

The documented Python library API extends this boundary additively. Pure
operations are available through package-level lazy exports and `lifetxt.core`;
`LifeFile` adds an explicit single-file snapshot/mutation adapter with no
legacy bootstrap or optional Web dependency. Query sorting delegates to
the protocol-neutral read service. See [English](../en/python-api.md) /
[Japanese](../ja/python-api.md) for the supported contract.

Phase 3 adds lazy `lifetxt.python_analytics` exports and convenience methods
over the same loaded `LifeFile` snapshot for agenda, next actions, date
statistics, habits, review, priority and in-memory Report v2. The Report v2
adapter allows only reviewed item-only providers; configured-storage providers
are refused. No bootstrap or surface-runtime import is needed even when
rendering recent history. Habit date logging uses the existing LifeFile CAS
update path. See the bilingual API guides above for timezone and scope limits.

Phase 4 adds explicit `LifeWorkspace` (read-only captured config and selected
manifest sources using the shared read/analytics services) and `RemoteClient`
(explicit authenticated Remote Safe Mode requests). Their public lazy imports
do not bootstrap CLI/Web; even wildcard import keeps the transport unloaded
until a remote method is called. Strict transport opts out of redirects and
ambient proxies, verifies TLS, bounds response reads, and requires the caller's
explicit exact revision and transaction ID for opt-in server item writes.
Neither adapter changes server authentication, schemas or local configuration.
