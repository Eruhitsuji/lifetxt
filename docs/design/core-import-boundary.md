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
