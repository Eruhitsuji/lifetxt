# Design

## Summary

Extend the existing read-only `GET /api/stats/summary` response with a
`focus_sessions` object and render the values in the current Stats breakdown.
This reuses the current period request and avoids another request or a
browser-side pass over all records.

## Interfaces and Contracts

- ADDED: `focus_sessions.count`, `total_minutes`, `average_minutes`,
  `longest_minutes`, and `by_source` entries with `source`, `count`, and
  `total_minutes`.
- MODIFIED: `/api/stats/summary` returns one additional response field; every
  existing field and meaning stays unchanged.
- REMOVED: none.

Only items tagged `record:focus_session` participate. Each item contributes one
session when it has at least one positive value accepted by the existing
`elapsed_to_minutes` parser. Multiple positive elapsed values on the same item
are summed. Count each session under its first source value; use `(other)` when
source is missing or empty. Sort source rows by descending total minutes and
then source name. Compute the average from total minutes / session count and
round to one decimal place. Empty results use zero metrics and an empty source
list.

The summary route already applies the shared period predicate and workspace
time-zone conversion before aggregation; undated records remain included as
they do in the existing breakdown. Task timer and Pomodoro focus-session
records are both sessions here. This separate session measure does not change
the Elapsed chart's task timer de-duplication rule.

## Alternatives

- A new API endpoint would duplicate the same range and authorization context
  while requiring another request.
- Browser-side aggregation through `/api/items` would transfer and scan the
  full record set in the UI and duplicate server date semantics.
- Inferring sessions from task `elapsed` values is rejected because one
  accumulated task total does not establish how many sessions produced it.

## Risks

The response is a public API contract, so the new field is additive and
existing keys must remain identical. Source strings come from workspace data;
the UI escapes them before rendering. Old records without explicit session
records will show no inferred session history, by design.

The route already reads all items once and computes summary fields in O(n).
Session aggregation adds one pass over those items plus O(s log s) source
sorting, where s is the number of distinct session sources. This requires no
new dependencies.

## Operations Impact

No service, configuration, logging, storage, or deployment changes. Revert the
PR to remove the API/UI extension; persisted data needs no rollback.

## Compatibility Impact

Existing response keys, data, and clients remain compatible. The response gains
one additional field, explicitly approved by the owner. No record syntax or
data migration changes.
