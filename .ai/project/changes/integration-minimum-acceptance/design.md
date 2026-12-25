# Minimum local-first integration acceptance

The minimum boundary is an explicit local file workflow built on fixed adapters
and the shared Item/Inbox writer. It is already delivered across the local
preview, inbox concurrency/recovery, profile/stage, and ICS UID deduplication
slices. This task makes the common adapter contract executable across EML, ICS,
JSON, and CSV and records its boundary in the bilingual user guide.

Every fixture gets an isolated profile and target. The test verifies no target
write during preview/stage, stable proposal identity on replay, matching profile
generation, and an explicit accept before the normalized item appears in
`life.txt`. Apple Health stays outside persistent candidate staging: its local
inventory may be previewed, but profile creation rejects its inventory-only
adapter. No Health values or sample aggregates enter lifetxt state.

No runtime/API/security boundary changes are needed. Remote mail, HealthKit,
external APIs, scheduling, delta cursors, and bidirectional synchronization
remain later adapter contracts with separate authorization and privacy review.
