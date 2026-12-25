# Decisions

- Keep this change focused on executable acceptance evidence and bilingual scope documentation; the shared runtime flow is already delivered by the merged parent slices.
- Keep Apple Health XML inventory-only. Persisting health values or aggregates requires a separate owner-approved privacy, retention, backup and deletion contract.
- Do not add remote mail/API connections, scheduling or bidirectional synchronization to the minimum baseline.
- The first PR CI run found that this change package lacked the required `decisions.md`; add it as a focused closeout correction.
