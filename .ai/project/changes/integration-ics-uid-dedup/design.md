# Profile-local ICS identity

Integration receipts identify a complete normalized snapshot. For ICS, that
alone is insufficient: adding one calendar event changes the snapshot and
would repeat every previously staged event. Derive the candidate idempotency
key from the profile binding plus source=ics and the provider UID. Do not add
another persisted identity field or change the public proposal schema.
Require a complete snapshot with one nonempty unique UID per event before
preview-to-stage. Matching UID and exact normalized create change returns the
existing proposal (including accepted records). Matching UID with changed
details raises a conflict, before a queue or receipt mutation. New UIDs stage
normally. Profile binding makes identical UIDs in separate profiles distinct.

This contract intentionally has no update/delete semantics. Existing
sync-ics remains the authoritative synchronization path. O(n) proposal-store
lookup and existing whole-JSON rewrite remain. Rollback is revert; no
migration. Independent review should confirm UID scope, stale existing
proposals and mixed changed/new event batches fail atomically.
