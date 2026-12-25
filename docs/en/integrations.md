# External integrations — local preview and staging

[日本語](../ja/integrations.md)

The external integration framework begins with an explicitly selected local
file and a fixed adapter registry. It makes no network requests, starts no
background workers or stores credentials. Preview creates no records or proposal
files; explicit staging is described below. The existing `import`, `convert`, `sync-ics`, and Inbox commands are
unchanged.

## Minimum common integration scope

The minimum implementation uses one shared local flow: a fixed adapter previews
an explicitly selected file, a disabled-by-default workspace profile gates
explicit staging, the user reviews an isolated Inbox candidate, and accept or
reject completes the decision with a replayable receipt. EML, ICS, JSON, and
CSV use this same profile and proposal path. Preview and stage do not modify
`life.txt`; only accept reaches the existing revision-checked writer.

Apple Health XML is inventory-only (record counts and date ranges); health
values and aggregates cannot be persisted in candidate, profile, or receipt
state. Importing actual Apple Health data, connecting a mailbox or Gmail/Graph,
remote APIs, schedules, and bidirectional synchronization are outside this
minimum. They need separate authentication, authorization, and health-data
storage/deletion/backup contracts.

```sh
lifetxt integration list
lifetxt integration preview calendar.ics --adapter ics
lifetxt integration preview mail.eml --adapter eml --show-candidates
lifetxt integration preview export.xml --adapter apple-health-xml
```

The JSON listing describes the available local-preview adapters: life, json,
jsonl, csv, ics, markdown-task-list, todo, eml, apple-health-xml. Choose the
adapter explicitly. JSON preview normally contains only counts and diagnostic
codes; requesting `--show-candidates` includes candidate native record text
for item adapters. Treat that output as private data: do not send it to logs,
AI or external services inadvertently. A preview is not permission to import
and is not a workspace-level duplicate/reference/authorization check.

EML extracts a single valid Subject as an open Task candidate; it never
interprets the sender as identity or the sent date as a due date, processes
the body, follows links, or extracts attachments. Inspect the candidate and
use the existing manual capture or Inbox workflow if appropriate.

Apple Health XML reports only sample types, record counts and local start-day
ranges for direct Record children of HealthData. The summary is itself
sensitive. No sample values are emitted or persisted; `item_count` is zero
and `source_record_count` reports records inventoried. No general health data
aggregation, workout processing or health recommendations are performed.
A local XML export must be supplied, not its ZIP container. Large exports
may exceed the preview caps and are not supported by this first slice.

The shared local input cap is 8 MiB; item adapters accept at most 2,000
candidates. Health XML is additionally limited to 100,000 elements, depth 32
and 256 record types; email header block at most 64 KiB. XML external DTDs
and entity declarations are rejected. Malformed or over-limit inputs are
refused without echoing their contents. No output is silently truncated.
Native directives require the existing native import workflow.

## Local connection profiles and explicit staging

Configure an explicit writable workspace target (`write_file`); named
workspaces must declare it as a writable source. Replace PROFILE and
PROPOSAL with the returned IDs, and GEN with the integer generation returned
by enable. Commands return JSON.

```sh
lifetxt integration profile-create --adapter eml
lifetxt integration profiles
lifetxt integration enable PROFILE
lifetxt integration stage PROFILE forwarded.eml --generation GEN
lifetxt integration proposals PROFILE --show-candidates
lifetxt integration receipts PROFILE
lifetxt integration accept PROFILE PROPOSAL --generation GEN
# or decline a pending candidate
lifetxt integration reject PROFILE PROPOSAL --generation GEN
lifetxt integration disable PROFILE
```

Profiles start disabled. Enable/disable increments the generation on change.
Stale generations, disabled profiles and changed workspace/target are refused.
The scoped Inbox queue uses the existing proposal engine, but is separate
from the legacy shared default; use `integration proposals` to review it.
Stage never writes life.txt; explicit accept does. Candidate text is shown
only with `--show-candidates`. Rejected candidates cannot be accepted.
Other item adapters, including ICS, can use the same flow. Apple Health
remains inventory-preview only.

Storage is under the write target's parent:
`.cache/lifetxt/integration/<scope-digest>/`. Scope binds resolved configuration,
workspace, target, and local OS account. profiles.json contains only profile
IDs, adapters, generations, enable state and receipts. proposals.json contains
explicitly staged normalized candidates and existing Inbox recovery metadata.
Raw source files, credential values, source paths, email body and health
values are not retained by this feature. The scoped directory and files are
checked for private POSIX permissions; Windows relies on the OS account ACL.
This is a trusted local CLI boundary, not encrypted storage or remote multi-user
authorization. Protect cache, backups and displayed candidates.

Same normalized snapshot in the same generation returns the same proposal IDs,
including retry after receipt persistence failure. ICS also uses each VEVENT
UID for profile-local deduplication: after adding another event to a calendar,
unchanged UIDs reuse their old proposal IDs and new UIDs stage new candidates.
Changed details for an existing UID stop as a conflict. This import path does
not synchronize changes or deletions; use existing sync-ics for authoritative
calendar synchronization. ICS events need unique UIDs. Other formats use exact
normalized snapshot replay. Distinct inputs with identical normalized
candidates are intentionally treated as one snapshot; a changed snapshot or
new generation is a new import, not an update or deletion.
A digest is a fingerprint, not encryption. Limits are 64 profiles, 512 receipts
per profile, 8 MiB metadata and 32 MiB proposal queue, with no automatic
eviction. Missing/corrupt queues associated with committed receipts are refused.

After accepting one of several candidates, others staged at the old revision
may become stale. Review the actual target, obtain target_revision from
`integration proposals PROFILE --show-candidates`, and explicitly pass
`--expected-revision REVISION` to accept only if still appropriate.
No silent rebase. Disabling makes old-generation candidates ineligible.

## Recovery and future extensions

An interrupted accept records only target identity and before/after hashes
in its proposal. Retry the same accept: exact after finalizes without another
append; exact before allows retry; any other revision refuses and requires
manual review. Do not edit the store or downgrade while an intent is
unresolved. This is not exactly-once if another actor restores an identical
prior file revision. No live mailbox/API, HealthKit client, scheduler,
provider delta cursor, bidirectional synchronization or automatic acceptance
is included. Existing ICS sync remains unchanged. See
[#2190](https://github.com/Eruhitsuji/lifetxt/issues/2190).
