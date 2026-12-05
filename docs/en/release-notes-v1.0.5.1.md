# v1.0.5.1

Highlights from changes merged into main since v1.0.5.

## Highlights

- **Desk** supports grid placement and resizing, with separate desktop and phone layouts. Calendar day, week, and month views, task boards, the priority matrix, clocks, timers, search, and command widgets were added or expanded. Layouts can be exported and imported as JSON. ([#1829](https://github.com/Eruhitsuji/lifetxt/issues/1829), [#1915](https://github.com/Eruhitsuji/lifetxt/pull/1915), [#1932](https://github.com/Eruhitsuji/lifetxt/pull/1932))
- **Personal Context** can filter for records due for review. This release fixes the submission error when marking selected records as still correct in bulk. ([#1942](https://github.com/Eruhitsuji/lifetxt/pull/1942), [#1946](https://github.com/Eruhitsuji/lifetxt/pull/1946))
- **Items** can share selected life.txt records as QR codes. Scanned records open in the bulk input preview for review before import. ([#1948](https://github.com/Eruhitsuji/lifetxt/pull/1948))
- The **website's JavaScript checker** covers more cases, including multiple files, hierarchy and references, date and time values, JSON details, and attachments. The website now includes a Quick Capture practice page. ([#1731](https://github.com/Eruhitsuji/lifetxt/issues/1731), [#1802](https://github.com/Eruhitsuji/lifetxt/pull/1802), [#1714](https://github.com/Eruhitsuji/lifetxt/pull/1714))
- The repository includes six provider-independent **Agent Skills** for format, semantics, query, mutation, review, and privacy. ([#1950](https://github.com/Eruhitsuji/lifetxt/pull/1950))

## Upgrade and verification

The Core release version is `1.0.5.1`. Mini uses Cargo version `1.0.5+1` under the existing mapping. Desktop applies the release version during packaging, and Editor uses independent versioning. This upgrade requires no life.txt data migration.

See the [distribution guide](distribution.md) for upgrade steps. The 14-target preflight, publication approval, and distribution verification are tracked in [#1952](https://github.com/Eruhitsuji/lifetxt/issues/1952).

[All changes (v1.0.5...v1.0.5.1)](https://github.com/Eruhitsuji/lifetxt/compare/v1.0.5...v1.0.5.1)
