# Decisions

| Date | Decision | Reason |
| --- | --- | --- |
| 2026-12-27 | Maintainer approved recommended Phase 1–2, High assurance | Explicit Python API request and public/data-integrity risk |
| 2026-12-27 | Single-file snapshot; explicit reload and creation | No hidden configuration or file writes, no stale overwrite |
| 2026-12-27 | Reuse Core/Query/serialization and existing CAS/Native History | Keep engine semantics aligned; no CLI subprocess |
| 2026-12-27 | Restrict writes to ordinary records, stable exact ID | Preserve dedicated ticket/procedure/history workflows and avoid ambiguous targeting |
| 2026-12-27 | No automatic publication or merge | Human Merge and Release Authorities retain control |
