# Decisions

| Date | Decision | Reason |
| --- | --- | --- |
| 2026-12-27 | Continue Phase 4 after merge of #2259 | Maintainer requested continuation |
| 2026-12-27 | Explicit workspace and default-visible read-only view | Match manifest roles; avoid hidden reads or unsafe multi-file writes |
| 2026-12-27 | Reuse Remote Safe Mode with opt-in strict shared transport | No new network protocol or authorization logic |
| 2026-12-27 | Remote create and title/status patch only, explicit revision and transaction | Preserve authorization, idempotent replay and data integrity; avoid redacted detail overwrite |
| 2026-12-27 | No automatic merge/release or production server access | Human authority and separate deployment validation |
