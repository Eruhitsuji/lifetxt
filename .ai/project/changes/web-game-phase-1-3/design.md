# Game projection

The Web pages share a pure JavaScript projection over the existing scoped
items response. No new write API, record types or stored award ledger are
introduced. The current record is the source of truth. A unique ID and an
explicit done date are required for XP. Habit dates are deduplicated, with
rest taking precedence and minimum completion earning half points.

Settings are stored in browser localStorage. The default scope is unassigned
records. A named person or all visible records can be selected explicitly.
Existing server authorization continues to govern the underlying item reads.
Desk scope is also applied. Browser settings are not an authorization boundary.

Quest candidates include tasks with dates through today and habits without a
record for today. Habit recurrence is not evaluated for this candidate list.
Focus controls open the existing Desk focus preset, retaining its timer and
recording behavior. Existing layouts gain hidden widgets through normal
layout expansion.

Rollback is a revert of the page and widget changes. No data migration is needed.
