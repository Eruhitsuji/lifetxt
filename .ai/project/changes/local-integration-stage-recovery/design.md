# Integrated local slice

Tasks #2197, #2198, #2199 are ordered within one combined review/rollback
boundary at the owner's request. Existing mutation/CAS and Inbox engines
are reused. Acceptance uses a separate accept lock and durable optional
proposal intent with hashed target and before/after revisions, never an
additional payload copy. Recovery is exact revision reconciliation, not
a transaction across unrelated arbitrary external writes. A third revision
blocks further accepts into that target through the same store. An earlier
byte-identical file restored by an external actor cannot be distinguished.
Accepted proposals cannot be reopened. Legacy explicit alternate manual
target remains available before creating an intent.

Profile scope includes canonical target, current configuration, workspace
and OS operator. The scoped cache uses private POSIX permissions; Windows
relies on account ACL rather than verified encryption. No remote principal
is authenticated by this local module. Named workspace must resolve to a
declared writable source. Only a fixed item-generating adapter may be
registered. Disabled by default; enable state changes advance generation.
Receipts record normalized-snapshot digest, generation and proposal IDs.
Identical normalized inputs within generation are intentionally collapsed,
not a stable provider object or provider delta cursor. A changed snapshot
is a new import. Limit capacity before staging; fail closed on corruption.
Separate scoped Inbox store avoids the existing legacy global Inbox default
sharing problem. Profile store lock -> scoped Inbox lock -> target CAS;
generation and bindings checked while profile lock is held. Proposals are
normalized user-reviewed data, never raw source payloads. Health profile
creation is refused. Review or reject explicitly; an explicit revision
override is required for stale candidates after inspecting actual target.

Rollback: revert PR only after reconciling any outstanding acceptance
intents. Older writers ignore these new optional fields and cannot provide
the recovery guarantee. Keep new scoped cache data for later re-upgrade or
explicit authorized cleanup; no migration or deletion is automatic.
