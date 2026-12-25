# Inbox store mutation boundary

Parent #2193 / #2190; task #2195. The existing read/append/save pattern
lost writes when two workers used the same proposal snapshot. The lock
in the shared mutation module now covers load, structural validation,
duplicate-key lookups, editing/status changes, and atomic replacement.
A missing store initializes to a list; an existing invalid store refuses
mutation. Preserve legacy wrapper metadata and no-op bytes. Validation
protects identifier uniqueness and required proposal-v1 structural fields;
it does not replace Item validation on acceptance or provide a full JSON
Schema validator. The legacy list read surface remains tolerant. Acceptance
preflights the store before attempting the authoritative write, but this
does not serialize the entire accept flow or close the cross-store crash window.

Complexity: O(n) validation and serialization; in-memory snapshot, matching
the pre-existing whole-store JSON pattern. No new runtime dependency or
persistent format. No new cross-workspace identity guarantee: provider
scope, stale generation, and accept reconciliation remain #2193/#2194
dependencies. A retry after human edit may conflict under the existing
idempotency contract; no claim of exactly-once. Independent review is
required. Rollback: revert this PR; no migration is needed, although doing
so reintroduces the old concurrent mutation weakness.
