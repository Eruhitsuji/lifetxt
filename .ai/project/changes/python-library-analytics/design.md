# Design

- Phase 3 extends the merged Python facade additively, without CLI subprocesses or a parallel scheduler/analytics engine. Lazy package exports delegate to Core services.
- LifeFile keeps the explicit loaded snapshot. Time-sensitive calls scope the explicit timezone or source directive to that call; authored calendar-date statistics retain Core semantics. Date bounds are inclusive, datetime agenda ends exclusive, invalid local instants refuse. Statistics/review ranges are bounded to 3660 days.
- Reports instantiate Report v2 from explicit items, allow only reviewed in-memory sections and validated options, enforce existing external-audience restrictions, and never discover settings, read an inbox or send output. Require explicit opt-in for external audience; output remains caller-controlled.
- Habit logging resolves ordinary H by exact ID, validates the explicit date, rejects a duplicate completion day and delegates to the established CAS update/Native History path. Existing status and done entries are preserved; no recurring task materialization or implicit file creation.
- Change report provider imports and remove unused ticket-activity imports to keep cold analytics/report execution out of legacy and Web bootstrap; do not alter provider algorithms.
- Risk: callers must coordinate snapshots as before; scope excludes workspace/access roles and network transport. Report content can still contain private data even when external audience restrictions apply; the caller must inspect before sharing.
- Rollback: revert additive facade and docs, no configuration or data migration; existing habit records remain valid.
