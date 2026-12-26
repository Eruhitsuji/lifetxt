# Decisions

| Date | Decision | Owner | Alternatives | Reason | Follow-up |
| --- | --- | --- | --- | --- | --- |
| 2026-12-26 | Add focus-session aggregates to the existing Stats summary response. | Eruhitsuji | Build a separate endpoint or compute metrics in browser code. | The current summary already uses the selected range and workspace date rules; one additive response extension avoids another request and client-side aggregation. | Keep the new field additive and test old fields unchanged. |
| 2026-12-26 | Use High assurance and require separate implementation and integration review. | Eruhitsuji | Treat the field as an internal-only implementation detail. | `/api/stats/summary` is a public API contract; owner approved the additive response change. | Record reviews against the final PR head. |
