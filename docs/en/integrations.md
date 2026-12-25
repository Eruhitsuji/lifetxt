# External integrations — local preview

[日本語](../ja/integrations.md)

The external integration framework begins with an explicitly selected local
file and a fixed adapter registry. It makes no network requests, starts no
background workers, stores no credentials, and creates no records or proposal
files. The existing `import`, `convert`, `sync-ics`, and Inbox commands are
unchanged.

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

## Roadmap

See [#2190](https://github.com/Eruhitsuji/lifetxt/issues/2190). Connection
profiles, operational receipts/checkpoints, concurrent Inbox staging and
recovery, ICS synchronization management, Web/API, authenticated remote
connectors, and automatic commits are intentionally separate reviewed tasks.
The local preview is not a network integration, scheduler, or a plugin SDK.
