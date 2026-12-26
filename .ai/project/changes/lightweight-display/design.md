# Lightweight always-on display

Implementation -> Developer Verification -> Independent Review, adaptive-default
Kanban / W-model, Feature / M / High. Extend `cap-web-desk`; reuse
`next_action_items`, `agenda_records`, `active_status_items`, and
`resolve_read_scope`. No new data model, dependency, write path, or authentication
mechanism.

`GET /api/display/v1/snapshot` reads the same registered life inputs and passes
them through the current session/Bearer and collaboration middleware. Optional
`area` and `saved_view` use `resolve_read_scope`; mutually exclusive scope errors
return a generic 400. Input diagnostics with errors return a generic 503 and do
not serialize diagnostic content. Query bounds constrain task count to 1-8 and
event horizon to 1-14 days. Display strings are whitespace-collapsed and clipped;
the response omits source paths, line numbers, IDs, and full item details.

The response is a v1 projection: date, timezone, evaluation timestamp, next open
event/reminder, up to eight next actions, up to four current statuses, resolved
scope, and a SHA-256 revision over the visible fields except evaluation time.
The revision lets clients avoid replacing unchanged display content; it is not a
filesystem source revision and does not avoid server-side reads or aggregation.
Responses use private no-store caching.

`/display` is a small inline HTML/CSS/JS client and does not reference Desk assets.
It uses `textContent`, updates clock/date locally, refreshes data every five
minutes, and keeps the last successful values after errors. Existing
`web_collaboration` recognizes the page as an authenticated standard-Web page;
the API retains existing API/session authorization. The visible page starts
immediately without an edit workflow or stored token.

Browser kiosk support is not asserted for Pi Zero 2 W. Raspberry Pi's current
kiosk guide requires at least 1 GB RAM for Chromium/Firefox; Zero 2 W has 512 MB.
No Zero 2 W hardware is available. The API remains suitable for a future native
or display-specific client, which is outside this change.

Security review: authorization remains middleware-owned; scope is a view filter,
not an ACL. User-authored strings render only as text. Error paths do not return
diagnostics or source paths. No private data is placed in URLs except existing
scope selector names. Output and query bounds are explicit. No new dependencies.

Rollback: revert additive route/client/projection and associated tests/docs/
metadata. There is no persisted state or migration.
