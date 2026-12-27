# life.txt Web API And GUI

[日本語](../ja/web.md) · [Documentation index](readme.md)

[Install and start the Web UI](#install), then choose a screen for what you want to do.

| Goal | Screen | Guide |
| --- | --- | --- |
| See today's priorities and upcoming records | **Today** | [Daily command center](life-hub.md) |
| Search, edit or organize tasks as cards | **Items** | [Filters and sorting](#items-filters-and-sorting), [task board](#task-board) |
| Browse dated records in order or on a grid | **Agenda** or **Calendar** | [Agenda details](#agenda-record-details), [Calendar modes](#gui) |
| Capture a record or change your availability on a phone | `/capture` or `/state` | [Quick Capture](#mobile-quick-capture), [State](#mobile-state) |
| Plan a day and review past activity | `/planner` | [Day Planner](#mobile-day-planner), [share its layout](#planner-presentation-customization) |
| Keep a customizable overview on a desk screen | `/desk` | [Desk and layout sharing](#desk-desk) |
| Keep an overview running on a shared screen | **Display** or **Kiosk** | [Display modes](#display-mode) |

For integrations or server administration, see the [REST API](#rest-api),
[MCP server](#mcp-server), [transport security](web-transport-security.md)
and [deployment runbook](../deployment/ubuntu-server.md).

The web interface is optional. It uses FastAPI and uvicorn, but the core parser
and CLI remain dependency-free.

## Checking the server version during Web UI tests

Open **? (Help)** in the top-right corner of the Web UI and read the **Runtime information** section. It shows the `lifetxt version` and full `Git commit` SHA. Use **Copy runtime information** to paste both into a test report. When the Clipboard API is unavailable (for example, plain HTTP), a dialog displays selectable text.

The Git SHA is the **HEAD of the imported lifetxt source checkout at Web server startup**. Package installs without a Git checkout show `—` (unavailable), not an inferred value. Restart the service after updating the checkout to refresh this startup snapshot. The SHA does not prove that the worktree was clean, that all running code bytes match it, or that it is the latest remote main.

## Reading change history

Open a record and choose **Timeline**. Events show a readable action and status transition with the original symbols. Times and day headings follow the workspace timezone; expand an event’s **Technical details** for the original timestamp, transaction, revision and payload.

Use **All**, **7d** or **30d** for quick ranges. **Custom** opens **Detailed filters** without a browser prompt. Enter ISO datetimes (with offset or Z), select an event or limit and choose **Apply**. **Clear** removes all conditions. The history API still defines filtering, ordering and completeness.

The completeness badge, warnings and returned/total counts remain visible. **History evidence and diagnostics** preserves the exact limitation codes, domain completeness, invalid events and diagnostics. A partial-history badge is not a claim that earlier changes never happened. Loading history does not modify records. Old responses cannot replace the current record or newer filter results.

## Reading the record Overview

Open an item to see its body followed by important fields. **Due** and **Scheduled** keep their separate meanings. Offset-bearing timestamps use the workspace timezone and include the zone; hover the time or open **Source and technical details** to inspect the original value. Date-only and timezone-naive values remain literal.

Expand **Other fields** for custom metadata and **Source and technical details** for ID, file/line and the exact raw record. Attachment reference presence and work-session status stay visible. Expand **Choose attachment** or **Work session controls** when needed; controls open automatically for this task's running session. Native summary controls work with Tab and Enter/Space. Availability, errors and upload receipts remain visible when collapsed.

Finished/cancelled records omit completion actions; readonly records explain why editing is unavailable. **More → Delete** keeps the existing deletion confirmation. Existing writes, revision checks and permissions apply unchanged.

## Install

Install the Web dependencies with the published package.

```sh
python -m pip install "lifetxt[web]"
```

If you are working from a source checkout, use
`python -m pip install ".[web]"` from the repository root.

## Start

To open an existing file, run:

```sh
python -m lifetxt web life.txt --host 127.0.0.1 --port 8000
```

If you need a starter file, run `python -m lifetxt init` in a new workspace
first. Use `serve` for a server process that leaves opening the browser to you.

```sh
python -m lifetxt serve life.txt --host 127.0.0.1 --port 8000
```

Open:

```txt
http://127.0.0.1:8000/
```

### Mobile Quick Capture

Open `/capture` to go directly to a capture-first screen, for example
`http://127.0.0.1:8000/capture`. Bookmark that URL or add it to your phone's
home screen for a low-friction capture entry. It uses the same authoritative
Quick capture endpoint and shared resolution as the full Web UI (`@project`, `#tag`,
`!priority`, `^due`, or a complete life.txt line). A successful capture clears
and refocuses the submitted draft if you leave it as is. Edits made while
waiting for the response stay in the input. If saving fails, the input stays
available for retry.

The Web UI publishes an app manifest and phone-sized life.txt icons. In a
supporting mobile browser, use its **Add to Home Screen** or **Install** action
while viewing `/capture`; the resulting shortcut opens directly in Quick
Capture with standalone presentation where the platform supports it.

Quick Capture is online-only. It does not install an offline cache, queue
mutations, or weaken the Web server's `no-store`, authentication, read-only, or
write-target behavior.

Select **todo.txt (preview required)** to capture one task already written in
todo.txt syntax. The default remains Quick. The server uses the shared todo.txt
adapter to show the mapped title, status, type, priority, dates, project,
context, every retained `key:value` field, and any warning. Review those fields,
then choose **Confirm and capture**. If you edit the input or switch syntax
while a preview is loading or after it appears, preview again. A workspace
change also requires a new preview. Invalid or
multiline input, a stale revision, a changed workspace source, missing
authorization, CSRF rejection, or a read-only workspace cannot write the task.
For multiple tasks, use the explicit file conversion/import workflow instead.

Automated mobile verification covers 320, 360, 390, and 430 CSS-pixel portrait
widths plus short landscape and reduced-height keyboard-like viewports in
headless Chrome. It checks overflow, touch target size, initial/repeat focus,
keyboard submission, todo.txt preview/confirmation, success/error feedback,
duplicate suppression, and EN/JA rendering. This is browser emulation, not physical-device evidence: actual
iOS Safari/Android browser chrome, safe-area insets, software-keyboard resizing,
and installed home-screen icon presentation remain platform-level residual
risks to check on target devices.

### Mobile State

Open `/state` (for example `http://127.0.0.1:8000/state`) to see and change your
own `person:self` presence. The large current-state card shows the activity,
start time and elapsed time. Ended records are identified as previous records;
no current status and failed loading are different states.

Tap Available, Busy, Focus, Meeting, Away or Offline to save immediately.
**More statuses** contains Commuting, Working, Sleeping and **Custom…**.
**Add an activity or note** opens an optional title/note form. Repeating the
current status keeps its original start, title and note; select **Restart even
if this status is already current** to record a new interval with revised
details. **End current status** only closes the current interval, whereas
Offline starts a new offline interval. Canonical values remain untranslated.
`web.presence.states` color-class overrides also apply here.

From the full Web UI, open **Features → Team and notifications → State · Quick Status**. State changes only
your own presence; **Status · latest** shows the latest/active status records by
person and **Team · presence** combines presence with workload and messages.
The small **Open full Web UI** footer link returns to those views.

For a home-screen shortcut, open `/state` in a supported mobile browser and
choose **Add to Home Screen** or **Install** (on iOS, use the browser's share
menu when available). Its separate `/state.webmanifest` identifies and starts
the app at `/state`, titled **State**, using the existing life.txt icons.
Capture and Planner keep their own launch URLs. Availability, installation
wording and standalone display depend on the browser; no install prompt is
forced. After installation, open the shortcut online and verify that it opens
State and that your confirmed status still reloads. An icon/manifest alone is
not proof of installation on your device. Existing authentication still applies
to the page, manifest, icons and API, so authenticated proxy/browser setup must
also work in the standalone context; a home-screen shortcut does not carry or
bypass Bearer credentials.

The page supports English/Japanese (`?lang=ja` or the language selector) and
system/light/dark themes. It uses the existing Web authentication connection,
read-only/write-target rules and Status API; it does not add a credential form.
With Bearer-protected deployments, access it through the same authenticated
browser/proxy connection as `/planner`.

State is online-only, with no queued writes or automatic retry. Device network
offline is distinct from an Offline presence record. Writes use the displayed
snapshot's `If-Match`; edited details keep their own original revision even if
a background read finds a newer record. On conflict or an uncertain result,
**Refresh** explicitly reviews the latest status while keeping your inputs,
then you can choose whether to submit again. Successful writes are reloaded
before the displayed state changes. A failed reload after a successful save
is reported separately and blocks another write until **Refresh** succeeds.
Automatic reads on reconnect, tab return, or the one-minute timer may update
the display, but cannot clear this write block. A failed manual refresh keeps
the block and your inputs; only a successful manual refresh permits an explicit retry.

The visible page refreshes every minute and on return to the tab. Elapsed time
uses the workspace clock/timezone; invalid or ambiguous naive DST timestamps
show Unavailable rather than guessing. The phone viewport/keyboard/AX probe
is available in `tests.test_web_state_ui` when Chromium is available; physical
Safari/Android, real safe-area/keyboard resizing and screen-reader acceptance
remain device checks. Automated Chromium checks include emulated safe-area
insets, scroll reachability of fields/End, native tab order and focus, returning
from the full UI, browser back/reload, and error input retention. These do not
certify VoiceOver/TalkBack, real iOS safe areas or home-screen installation.
No service worker, offline cache or write queue is added.

### Today's priority tasks

In the Day view of `/planner`, use **Today's priorities** to select up to three
actionable tasks. Remove a selection with **Remove**. Completion and details use
the existing Planner controls. Choices are stored in the browser by date and
display scope without changing life.txt. Completed, deleted or blocked tasks
are removed on reload. Tasks without IDs cannot be selected. If browser storage
or workspace identity is unavailable, choices last only while the page is open.

### Mobile Day Planner

Choose **Back to top page** in the header to open the main Web UI in the Planner's current language.

Open `/planner` for a separate Day Planner. Day remains the default and shows
the shared agenda, actionable Tasks, Habits, Notes, and the selected day's
Journal. Switch to **Week** for a Monday–Sunday overview of dated Events,
Reminders, Deadlines, and Tasks. Previous/next controls move by a day or a
week according to the selected view; selecting a date in Week opens that exact
day in Day. `?date=YYYY-MM-DD` preserves the selected date, `?view=week` opens
the weekly overview, and `?view=month` opens a Monday–Sunday month calendar.
Month uses one shared Agenda range request, presents bounded count-based
density instead of item titles, and sends a selected date to Day for details.
Leading/trailing dates complete each week and remain navigable. `?lang=ja`
selects Japanese. Week and Month are read-only; Day
continues to write through the existing capture and item APIs, so new records
remain ordinary `life.txt` entries. A Planner-specific manifest makes
`/planner` installable while the existing `/capture` shortcut continues to
open Quick Capture. Both routes are online-only.

Planner Day also makes the selected date's temporal position explicit using
the workspace-authoritative Today from `/api/config`: **Past**, **Today**, or
**Future**. Today keeps the execution affordances. Past is a conservative
record/context view, and Future is a planning view. Ordinary Task and Habit
completion controls are available only for Today, so browsing a past or future
date cannot create a completion dated by that selected date. Past schedule
entries remain scheduled context, not proof that an event occurred; Planner
does not reconstruct historical Task state.

Expand **Time-based review** in today's Day view to switch manually between
Morning, Midday, Evening and Night. The questions change with each period.
Recorded completions cover the whole selected day and active scope, not an
inferred time band; incomplete or unavailable evidence is labeled. Choose up
to three important tasks from the current command-center candidates, open a
task's existing details, or jump to Suggested Daily Flow. The selection does
not change records or feed the suggestions automatically and resets when the
day reloads. This works in read-only mode too. Hiding Review in Customize also
hides this panel. Automatic Today emphasis is independent.

Multiple files can be read at once. Paths may be glob patterns such as
`projects/**/*.life.txt`, and directories are expanded to life.txt-like `.txt`
files. Create, update, and delete operations use the first file unless
`--write-file` is specified.

```sh
python -m lifetxt serve life.txt .generated/google_calendar.life.txt --write-file life.txt
python -m lifetxt serve "projects/**/*.life.txt" --write-file life.txt
python -m lifetxt serve "projects/**/*.life.txt" --write-file life.txt --read-only
```

Use `--read-only` for public dashboards or always-on displays where users
should be able to inspect and validate records but not change source files.

#### Habit cues and minimum versions

Edit a habit (`H`) in life.txt and add either or both optional detail keys
`habit_cue:` and `habit_minimum:`.

```text
[ ] H "Study English for five minutes" on:2026-12-14 repeat:weekdays habit_cue:"After breakfast" habit_minimum:"Review one word"
```

After saving, open the Day view at `/planner` to see the configured guidance
on the habit card. On today's editable cards with a minimum version, choose
**Record minimum** to log it as completed. **Mark done** records the usual
completion. Both write the date to `done:`, and **Record minimum** also
writes it to `habit_minimum_done:` so the Day view can show **Minimum version
recorded** when you revisit that date.
The validator may report these custom keys as W106 and preserves their values.

#### Record a rest day

On today's Day Planner, choose **Rest today** on an editable habit card.
The card shows **Rest day recorded**, including when you revisit that date.
While it is still today, choose **Undo rest** to restore the completion
options. The Planner saves rest dates in `habit_rest:`. Stats counts only
completion dates from `done:` for these records.

#### Resume a habit and review the week

On a planned day, the habit card suggests starting again if the latest planned
day in the previous 35 days has no record. If you configured a minimum version,
the suggestion points to it. Use `on:` or another supported repeat anchor with
the repeat rule so Planner can find planned days.

Expand **Weekly habit review** in the Day view. Each habit also shows a Monday–Sunday row with usual, minimum, rest, unrecorded, pending, and not-planned days. It shows Monday through Sunday
for the selected date and counts usual, minimum, rest, unrecorded, and pending
days for each recurring habit with a plan that week. Multiple occurrences on
one day count once. The review applies the current repeat rule to the selected
week. Choose **Details** to inspect the habit and use the regular editing
controls to adjust it.

### Planner write revisions

Planner Quick Capture, Note/Journal creation and editing, Task completion and
Habit recording send `If-Match` using the authoritative Web revision. The client
reads `ETag` / `X-Lifetxt-Revision`, discovers `/api/revision` if needed, and
retains successful response revisions. This works in both `observe` and
`required` modes without legacy-write fallback. No setting change is needed.

Edits retain the revision of the record read; Quick Capture retains the revision
when opened. Background reads do not upgrade those pending writes. A stale
write returns a conflict without automatic replay. The form and its input stay
open; copy your draft, reload the day, review the latest record and then retry.
Task/Habit errors appear in the Planner feedback area. Missing revision discovery
fails without sending an unguarded write. Capture keeps `expected_source_revision`
in JSON for client compatibility, but the generic `If-Match` header is the write
precondition; that JSON field is not a substitute for it.

After deploying the #1162 fix, exercise these actions and verify that
`/api/revision-metrics` does not increase `legacy_fallback_total`. Preserve the
failed observation evidence before an authorized reset, then start a fresh
14-day zero-legacy-write observation under #290. Merge or local tests alone do
not complete #289/#290 or authorize switching production to `required` (#291).

## MCP Server

For MCP-compatible AI clients, run the dependency-free stdio MCP server:

```sh
python -m lifetxt mcp life.txt
python -m lifetxt mcp life.txt .generated/google_calendar.life.txt --write-file life.txt
python -m lifetxt serve life.txt --mcp
```

The MCP server exposes tools for `list_items`, `get_item`, `create_item`,
`update_item`, `mark_done`, `delete_item`, `get_agenda`, `get_graph`,
`get_blockers`, `list_links`, `list_status`, `list_notifications`, and type `M`
message operations. It also exposes `lifetxt://source/N` resources for the
loaded source files. With multiple files, reads scan every configured path while
write tools modify only `--write-file`; pass `--read-only` to disable write
tools.

## More records in Today

When a Today record subsection contains more than eight records, select
**Show remaining records** to expand the rest in the same order. Select it again
to collapse them. Each subsection opens independently; refreshing closes it.
This reveals the remainder of the fetched section, without changing filters or
loading a different list. Status, Projects and pending requests are unchanged.

## Agenda record details

Select a linked Agenda title to open its source record. Recurring occurrences
open the same source record. Titles without a source ID remain plain text.
Links support Tab/Enter and opening in a new tab; the Agenda range and filters
are kept in the link. Record permissions continue to apply in the detail view.

The Dashboard’s Today agenda card uses the same title links: select a linked
title, or focus it with Tab and press Enter, to open the source record without
leaving Dashboard. Opening the link in a new tab keeps the current URL context.
Titles without a source ID remain plain text here too.

The Dashboard’s **Needs attention** titles are detail buttons, operable by
click or Tab followed by Enter/Space. Records with an ID load their latest
details by ID. Records without an ID open the fetched row, including its source
and read-only status, rather than looking up an ambiguous line number. For
ID-less records, shared URLs still use the existing line-number fallback and
cannot identify a source file independently.

Dashboard Needs attention shows the configured number of rows initially. Select **Show remaining records** (or use Enter/Space on its summary) to expand or collapse the remainder of the same fetched list. Refreshing closes the disclosure.

The Dashboard’s Today agenda card also expands the remainder in place with **Show remaining records**. Its range and order stay unchanged, and the expanded titles use the same source-record links. Refreshing closes it.

## Items filters and sorting

On screens wider than 680 CSS pixels, Items shows Type, Sort, Order, Group,
Limit, Saved view, Area and Export controls directly. On narrower screens, open
**Filters** to access them; the disclosure also works with Enter or Space.
Widening the window restores the controls even if Filters was closed on mobile.
Resizing keeps the selected filter and sort values.

Open **All types** and check as many types as you need. Records matching any
checked type are included. Choose **All types** inside the picker to clear
the selection. The native life.txt export uses the same type filter.

### Task board

In Items, choose **Kanban** next to the heading. The board shows tasks (`T`) from your current
search and filters, ordered as in the list. It groups them into Not started,
In Progress and Done. Find deferred or cancelled tasks under **Other statuses**.

- On a narrow screen, use the status buttons above the board to jump to a column.
- Drag a card to a column on desktop, or choose a column in **Move to…** and
  press **Move** on touch devices or with a keyboard.
- Open a card's title to edit its title or due date in the existing record details.
- Choose **+ Add task** in Not started or In Progress to create a task in that state.

Moving a card saves the task's status and updates the list. A card leaves the
board if it no longer matches the current filters. Read-only cards can be opened.
Reloading the page or opening its URL restores the board. Browser Back and Forward
restore the previous layout, and switching to **List** removes the board setting
from the URL.


## Native life.txt export and bulk input in Items

1. Open **Items** and apply the desired text, status, and kind filters.
2. Choose the visible **⇩ life.txt (.txt)** button next to the Items heading. The existing **Filters → Export… → life.txt (.txt)** menu remains available.
3. Download the native Format 1.0 UTF-8 text file. The Items display `Limit` is ignored; check the selected filters before sharing the content. A selected Saved View follows its configured scope (including its own view limit), and a selected Area exports its open items.
4. Select **複数レコード / Bulk input**, then paste multiple native life.txt records. For example, paste `[ ] T "Review materials" do:2026-10-12` and `[ ] T "Submit report" due:2026-10-15` on separate lines.
5. Choose **Preview** to review the batch against the configured workspace. Expand each record to inspect its complete details/body and compare with **Original input**. Expand **Diagnostics** to review every warning/error and its batch or numbered workspace-source location. **Preview again after every edit**; acceptance does not prove that an AI-generated record preserves the intended meaning.
6. For writable workspaces, **すべて追加 / Add all** becomes available after a successful preview. Confirm to append the entire batch through `POST /api/items/batch` (500 records / 512 KiB maximum). Failed or conflicting writes keep the input and are not retried automatically. After an uncertain network failure, check the authoritative Items/file before attempting another save.

Batch validation checks every configured ID value across the complete Web read
workspace and every ID value in the submitted records, including custom
`ids.key` / `api.id_key` fields. Any collision returns `DUPLICATE_ID` and leaves
the writable file unchanged. Native Add all also rejects changes detected since
contextual Preview and requires re-Preview. The final writable CAS covers one
file; another source can still change after the last snapshot before write.

The legacy parse and batch endpoints reject an input `#! format_version:`
directive newer than the supported version with `UNSUPPORTED_FORMAT`.
Contextual Preview identifies an unsupported existing source as a workspace
error and disables Add all. Native batch retains the existing
`UNSUPPORTED_FORMAT_VERSION` rejection for an unsupported writable file;
it does not rewrite or silently drop the declaration.

Bulk input **creates new records only**. It does not update existing records or synchronize automatically with AI services. Review exported text for sensitive data before pasting it into an external AI chat.

See the [manual sharing guide](./ai-integration.md#manual-sharing-with-an-external-ai)
for inspecting the full export before sending it, supplying dates and unshared-reference
context, reviewing new proposals, and handling Chrome overwrite failures. Zero Preview
warnings do not guarantee correct meaning, references outside configured sources, or an unchanged workspace at save time.

### Share selected records with a QR code

In the Items **List**, check the stored records to share and select **Share via QR**.
Review the record text, then select **Show QR** or download the QR as a PNG.
A QR holds up to 600 UTF-8 bytes in this screen. For a larger selection,
use **Download selected .txt** in the same dialog. Indented records are
exported with their parent references made explicit so the selection can
be imported independently of its original order.

On the receiving Web UI, open **Bulk input** and choose **Scan QR with camera**
or **Open QR image**. Live scanning requires browser camera permission and a
secure context such as HTTPS or localhost. For plain HTTP on a LAN address,
upload a PNG, JPEG, or WebP image (up to 20 MB). The browser decodes the image
locally and sends the resulting text to the current lifetxt server for Preview.
Review the records and diagnostics, then confirm **Add all** to save. Existing
ID conflicts block the add. References to records outside the destination
workspace show in Diagnostics.

Anyone with the QR image can recover its record text. Review which records
and details it contains before sharing it.

### Contextual Preview API

`POST /api/items/preview` accepts `{"text":"[ ] T New id:new ref:existing\n"}`.
It reads a bounded #1187 workspace snapshot and validates the existing records
plus all proposed records with shared Core. Existing and forward references
resolve together. W215 (unresolved reference), W227 (dependency cycle), W218
(ambiguous reference), W203 (date), and W106 (custom key) remain warnings.
All ID values participate; collisions are blocking `DUPLICATE_ID` errors
with `core_code: W213`. Existing workspace errors are identified separately
and disable Add all. Warnings alone do not prevent saving.

The response includes `ok`, `item_count`, complete proposed `items`, all
`diagnostics` (severity/code/category/line/source and `scope: batch|workspace`),
`context_token`, `input_digest`, `source_revision`, `read_only`, and `review_scope`.
Source labels are `batch` or `workspace:N`, following the configured source order;
private source paths and existing workspace record bodies are not returned.
`review_scope.record_count` is workspace plus batch; `workspace_record_count`
and `batch_record_count` separate them. `workspace_records_returned` is false.
`omitted_records` counts omitted **proposed** records; `omitted_diagnostics`
counts omitted diagnostics. Both are zero: review is complete within its scope.

`input_digest` is SHA-256 of the exact submitted UTF-8 string, without newline
normalization. `context_token` is `batch-preview-v1:` plus SHA-256 of the
ASCII `context fingerprint + ":" + input_digest`. It is a change identity,
not an authorization token. Read-only workspaces can review but cannot add.
The legacy `POST /api/items/parse` stays text-only and keeps its existing
request/response contract. Batch clients omitting `context_token` retain the legacy contract.

Limits remain 500 logical proposed records and 512 KiB of submitted UTF-8 text.
Malformed fields return 400 (invalid/missing JSON may return framework 422),
oversized text 413, unsupported input Format or record-count overflow 422.
Unstable, unreadable, missing required sources, or unavailable context return
503 `CONTEXT_UNAVAILABLE` with a safe reason and no token.

For a named Workspace, `serve` uses all resolved inputs when started without
positional paths, as before. To serve only the default-visible sources, pass
exactly those files as positional paths. For example, if the selected Workspace
has two default-visible sources and an archive with `default_visible: false`:

```sh
lifetxt --config /data/.lifetxt.json --workspace personal serve \
  /data/life.txt /data/.generated/google_calendar.life.txt \
  --write-file /data/life.txt
```

Native batch Preview and the Quick Capture/Desk todo.txt Preview use the
server's effective input files. Omitted archive records do not participate in
Preview, including ID and reference checks. The write file must be included in
those inputs and declared writable in the selected Workspace. Generated and
archive sources are ineligible as write targets.

Named Workspace membership and legacy `paths` globs/directories are
re-resolved on each snapshot scan. The server compares membership without
regard to order. Adding or removing a glob/directory match requires a restart,
including when the dynamic source is excluded from the Web read list. A fixed
source without `required: true` stays in the list when absent. Its creation or
removal changes the review token, so preview again before saving. Plain fixed
paths outside a named Workspace continue to report `fixed_paths` scope.

If Preview returns `source_membership_changed` or `manifest_unavailable`,
check the selected Workspace with `lifetxt --config /data/.lifetxt.json workspace validate --all`.
Check the startup paths against its complete input list or its complete
default-visible list, verify the write target, then restart with those
arguments and preview again.

External config-file edits require reload/restart; the token covers effective
runtime config. Acquisition uses bounded repeated reads, not a global lock.

### Contextual save API

`POST /api/items/batch` opts into workspace revalidation when `context_token` is present:

```json
{"text":"[ ] T New id:new ref:existing\n","context_token":"batch-preview-v1:<64 lowercase hex digits>","expected_source_revision":"<Preview source_revision>"}
```

Send `If-Match` with that same Preview revision. The server reacquires the effective
workspace and reruns shared Core before writing. A fresh health revision cannot
make an old token valid. Changed input/context or unavailable context returns
409 `CONTEXT_CHANGED`, `saved: 0`, `repreview_required: true` and a safe `reason`.
A hash mismatch reports `context_or_input_changed`; unavailable context reports
the safe acquisition reason (e.g. `source_unavailable`, `snapshot_unstable`,
`source_membership_changed`). The stateless token cannot identify which source
changed. Fix sources and re-Preview; changed startup-expanded membership needs
server reload/restart. No tokens, private paths or existing bodies appear in errors.

A malformed/present-null token returns400 `CONTEXT_TOKEN_INVALID`; absent body
revision returns428 `REVISION_REQUIRED`. Input bounds/unsupported Format retain
413/422. After token comparison, unchanged invalid review returns422
`VALIDATION_ERROR` or `DUPLICATE_ID`, `saved: 0`; warnings remain warnings.
Within the endpoint stale context precedes duplicate validation. Existing
auth/clock/If-Match middleware guards still run first; stale If-Match or a late
writable race returns409 `CONFLICT`. Read-only remains403. Legacy clients
omitting the token retain existing revision-only behavior.

This is one destination CAS. A nonwritable source may change **after the final
snapshot and before write**, including a late duplicate ID; there is no
serializable workspace-wide transaction. External config edits require restart.
The token is a change detector, not authorization or evidence a human read the
review. Check meaning and unconfigured sources yourself.

### Native bulk recovery

1. Open **Bulk input**, paste records, and choose **Preview**. Expand original
   input, each record and diagnostics; warnings alone permit adding. Read-only
   workspaces permit Preview only. A text-only parse is insufficient for Add all.
2. Review the meaning, then choose **Add all**. The UI submits that Preview's
   exact text/token/revision in the body and If-Match. It never refreshes health
   to replace the reviewed revision.
3. Context or writable CAS409 saves nothing, retains input and disables Add all.
   Follow the reason: check unavailable sources, wait for concurrent edits, or
   restart the server to re-resolve changed source membership. Explicitly choose
   Preview again and review the updated result before adding.
4. Duplicate422 asks for ID correction; other validation422 asks for input
   correction. Read-only403, byte413 and missing review/revision each explain
   the next action. Unknown/network outcomes ask you to inspect **Items and IDs**
   before re-Preview/retry. There is no automatic resubmission.

Edits, modal reset, failed Preview/save and late replies invalidate the binding.
Keyboard focus enters the input; native details/summary exposes all records,
status is announced by the live region, and Escape closes the idle modal. After
known successful save, a failed Items refresh reports that the records were saved.
This does not provide multi-source atomicity or guarantee semantic correctness.

## REST API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Show server paths and writable file |
| `GET` | `/api/config` | Show public runtime config used by the GUI |
| `GET` | `/api/items` | List items with optional filters |
| `GET` | `/api/personal-context` | Return a bounded page (at most 100 records) of the shared current-only Personal Context capsule for `person:self`; `include_stale=true` explicitly adds stale records while keeping other non-current states excluded. Use `offset` to retrieve later pages. The response includes shared `current`/`stale` health counts, `total_count`, and `has_more`. |
| `POST` | `/api/personal-context/{id}/reconfirm` | Explicitly reconfirm one stale, writable Personal Context record. Requires the page's `source_revision`; updates only `updated:` through the exact-ID CAS path and returns `409` on concurrent changes. |
| `POST` | `/api/personal-context/preview` | Validate up to 25 bootstrap facts and preview their exact ordinary Note records without writing or assigning IDs |
| `POST` | `/api/items/parse` | Parse a raw life.txt line/body block and return parsed item data without writing |
| `POST` | `/api/items/preview` | Read-only workspace + batch Core review, complete proposed records/diagnostics and exact-input-bound context token |
| `POST` | `/api/items/batch` | Validate and atomically append a bounded batch of native life.txt records; requires the current source revision and never partially saves |
| `GET` | `/api/items/export` | Export the complete server-side filtered Items set as UTF-8 native life.txt; display `limit` is ignored |


| `POST` | `/api/items/raw` | Append a validated raw life.txt line to the writable file |
| `GET` | `/api/items/{id}` | Canonical exact-ID read (#837): a purely numeric path segment is interpreted as a 1-based line number for backward compatibility, matching the historical `GET /api/items/{line_no}` route; anything else (and any numeric segment matching no line) is resolved as a canonical `id:`, sharing the exact same lookup as `GET /api/items/id/{id}` below. Unknown IDs return `404`. |
| `GET` | `/api/items/id/{id}` | Get an item by exact `id:` |
| `PUT` | `/api/items/id/{id}` | Replace an item by exact `id:` in the writable file |
| `DELETE` | `/api/items/id/{id}` | Delete an item by exact `id:` in the writable file |
| `GET` | `/api/links` | List ID-based links such as `parent:`, `ref:`, `depends_on:`, `blocks:`, `related:`, `duplicate_of:`, `replaced_by:`, `follows:`, and `realizes:` |
| `GET` | `/api/graph` | Return `nodes` and `edges` for ID references used by the graph UI; nodes referenced but not found carry `missing: true`. Optional `relations` (comma-separated relation keys) narrows edges the same way `/api/links?relation=` does. When `root` is set, optional `include_temporal=true` overlays that root's bounded `same_day`/`before`/`after` temporal neighbors as additional edges (`temporal_window`, default 7 days); every edge then carries a `kind` of `structural` or `temporal` -- omitting `include_temporal` leaves the response unchanged. |
| `GET` | `/api/temporal-thread/{id}` | Return the shared bounded `temporal-thread-v1` result, including read-only lifecycle consistency warnings. Optional `depth`, `nodes`, `window`, `limit`, and `stale_after` bounds match the CLI/MCP contract. The item drawer renders its lifecycle groups and warning count. |
| `GET` | `/api/native-timeline/{id}` | Return the shared bounded `temporal-timeline-v1` result (#761/#762), delegating entirely to `lifetxt.native_timeline.native_timeline` -- no Web-specific temporal logic. Optional `since`, `until`, `event`, and `limit` query parameters match the CLI/MCP contract. Unknown `id` returns 404; an invalid filter or bound returns 422. The item drawer renders a visually grouped Native Timeline explorer over this result (events, bounds, invalid-event count, limitations, and diagnostics); see "Native Timeline Explorer" (#769) below. |
| `GET` | `/api/blockers` | Return the transitive blocker chain for `?id=ID` (levels 1..N, `depth` caps traversal, default 5) |
| `GET` | `/api/messages` | List type `M` message items with message filters |
| `GET` | `/api/messages/id/{id}` | Get a message by exact `id:` |
| `PUT` | `/api/messages/id/{id}` | Replace a message by exact `id:` in the writable file |
| `DELETE` | `/api/messages/id/{id}` | Delete a message by exact `id:` in the writable file |
| `POST` | `/api/messages/id/{id}/ack` | Mark a writable message as acknowledged with `ack:` |
| `POST` | `/api/messages/id/{id}/snooze` | Set `snooze_until:` on a writable message |
| `GET` | `/api/messages/thread/{id}` | List messages whose `id:` or `parent:` matches the id |
| `POST` | `/api/messages/id/{id}/reply` | Append a reply message with `parent:{id}` |
| `POST` | `/api/messages` | Append a type `M` message item using a message-oriented payload |
| `POST` | `/api/items` | Append an item to the writable file |
| `PUT` | `/api/items/{line}` | Replace an item on a line in the writable file |
| `DELETE` | `/api/items/{line}` | Delete an item line from the writable file |
| `GET` | `/api/agenda` | Show agenda records for a datetime range |
| `GET` | `/api/command-center` | The canonical Daily Command Center; optional `date=YYYY-MM-DD` selects a reference day, otherwise the configured workspace today applies |
| `GET` | `/api/saved-views` | List every configured saved view (`saved_views` config) |
| `GET` | `/api/saved-views/{name}` | Run one saved view; same `count`/`items`/`query_diagnostics` shape as `GET /api/items` |
| `GET` | `/api/areas` | List every `area:` grouping with task progress |
| `GET` | `/api/areas/{name}` | One area's projects and open items |
| `GET` | `/api/review` | Review report for a date window: completed tasks, habit completion, journal entries, mood trend, and elapsed time |
| `GET` | `/api/commands` | The slash-command catalog, shared with the TUI |
| `GET` | `/api/timer` | The running timer, if any |
| `POST` | `/api/timer` | Drive the timer. Body: `{"action": "start", "id": "t1"}`, or `stop` / `cancel` |
| `GET` | `/api/status` | Show latest status / presence records |
| `POST` | `/api/status` | Record a presence status, closing the previously open one. Body: `{"state": "busy"}`, `{"end": true}`, or add `"force": true` to repeat a state |
| `POST` | `/api/items/capture` | Quick capture: shorthand or one complete life.txt record |
| `POST` | `/api/quick/resolve` | Preview shared Quick resolution without writing |
| `POST` | `/api/shorthand/parse` | Preview shorthand expansion without writing |
| `GET` | `/api/notifications` | Show due message notifications for a recipient |
| `GET` | `/api/chart/tasks` | Task count chart data |
| `GET` | `/api/chart/habits` | Habit completion chart data |
| `GET` | `/api/chart/mood` | Journal mood chart data; empty buckets use `null` |
| `GET` | `/api/chart/elapsed` | Elapsed time chart data |
| `GET` | `/api/chart/habits-heatmap` | Habit heatmap data |

If config has `ids.auto: true`, `POST /api/items`, `POST /api/messages`, and
`POST /api/messages/id/{id}/reply` assign an `id:` when the payload does not
include one. The API scans all loaded input files and the writable file before
writing, so the generated ID avoids collisions across multiple `life.txt` files.
Duplicate IDs are reported as diagnostic warning `W213` in item list responses;
id-based operations reject ambiguous IDs. If config `ids.key` / `api.id_key` is
changed, id-based endpoints use that configured detail key while still exposing
the selected value as top-level `id` in API item responses.

`GET /api/agenda` uses the same agenda records as the CLI. Records include
`blocked: true` and `blocked_by` when an open item is blocked by an open
`depends_on:` or `blocks:` relation, and `?blocked=only` / `?blocked=hide`
keeps or removes blocked records. Repeated records that are expanded at
request time include `generated: true`, `source_id`, `occurrence_start`,
`occurrence_end`, `occurrence_index`, and `repeat_rule` when available; the API
does not write generated occurrences back to the source file.

`GET /api/command-center` returns exactly the object
`lifetxt.command_center.command_center()` builds -- the same aggregation CLI
`today` and MCP `get_command_center` already use, including `next_actions`
(the shared actionable-item definition also behind `next` and the TUI
`/next` view) and a bounded `inbox` summary of pending/deferred Unified
Inbox proposals. Accepts `?horizon=N` (days, default 3), `?person=NAME`
(scopes unacknowledged messages), `?mode=today|morning|evening`
(presentation metadata only; every bucket is always computed), and
`?saved_view=NAME`/`?area=NAME` (personalization scope, delegating to
`lifetxt.command_center.scoped_items()` -- the same scope `lifetxt today
--saved-view`/`--area` and MCP `get_command_center`'s `saved_view`/`area`
arguments already apply; an unknown name or combining both is a 400). See
[life-hub.md](life-hub.md) for the full bucket list.

`GET /api/saved-views` and `GET /api/saved-views/{name}` delegate entirely to
`lifetxt.saved_views`, the same named queries CLI `view list`/`view run`
use -- no query grammar is duplicated in the route. `GET /api/areas` and
`GET /api/areas/{name}` delegate to `lifetxt.areas`, grouping items and
projects by their `area:` detail. An unknown saved view or area name is a
404 naming the engine's own error message; a malformed saved query is a
400. The Items view's filter bar exposes both as **Saved view** and **Area**
selects: choosing one replaces the visible row set with that view's or
area's items, mirroring the TUI's `/saved` and `/area` commands.

Example item payload:

```json
{
  "status": "[ ]",
  "type": "T",
  "title": "Write Report",
  "details": {
    "due": ["2026-06-12"],
    "project": ["university"]
  }
}
```

Item responses include a `markdown` object with sanitized HTML for fields that
commonly contain Markdown:

```json
{
  "title": "Research **day**",
  "details": {"body": ["**Done**"]},
  "markdown": {
    "title": "Research <strong>day</strong>",
    "details": {
      "body": ["<p><strong>Done</strong></p>"]
    }
  }
}
```

The raw `title` and `details` values are unchanged. The `markdown` HTML is
generated from the safe life.txt Markdown subset and escapes raw HTML.

Examples:

```sh
curl "http://127.0.0.1:8000/api/items?kind=T&open_only=true"
curl -X POST "http://127.0.0.1:8000/api/items/parse" \
  -H "Content-Type: application/json" \
  -d '{"line":"[N] J \"Research day\" on:2026-06-23\n| Wrote notes"}'
curl "http://127.0.0.1:8000/api/items/id/task_001"
curl "http://127.0.0.1:8000/api/links?id=task_001&direction=incoming"
curl "http://127.0.0.1:8000/api/graph?root=task_001&depth=2"
curl "http://127.0.0.1:8000/api/graph?relations=depends_on,blocks"
curl "http://127.0.0.1:8000/api/graph?root=task_001&include_temporal=true"
curl "http://127.0.0.1:8000/api/links?relation=depends_on,blocks"
curl "http://127.0.0.1:8000/api/items?team=research&tag_all=urgent,review"
curl "http://127.0.0.1:8000/api/messages?recipient=alice&open_only=true"
curl "http://127.0.0.1:8000/api/messages/thread/msg_001"
curl "http://127.0.0.1:8000/api/notifications?recipient=self"
curl "http://127.0.0.1:8000/api/agenda?around=now&window=1d"
curl "http://127.0.0.1:8000/api/status?active=true"
curl -X POST http://127.0.0.1:8000/api/status \
  -H "Content-Type: application/json" -d '{"state": "busy"}'
curl -X POST http://127.0.0.1:8000/api/status \
  -H "Content-Type: application/json" -d '{"end": true}'
curl -X POST http://127.0.0.1:8000/api/items/capture \
  -H "Content-Type: application/json" -d '{"text": "Buy milk @home ^tomorrow"}'
curl "http://127.0.0.1:8000/api/review?week=true"
curl "http://127.0.0.1:8000/api/review?month=2026-07&project=research"
curl "http://127.0.0.1:8000/api/review?from=2026-06-29&to=2026-07-05"
```

`POST /api/status` transforms and persists the status under the shared file lock,
with the existing Web revision/CAS check. Success (`201`, including a same-state
no-op) returns `closed`, `opened`, `unchanged`, `path` and the saved revision in
`ETag` / `X-Lifetxt-Revision`. Repeating a state preserves its original start;
`force:true` restarts it; `end:true` only closes open records for that person.
Other records, IDs, UTF-8 BOM and line endings are preserved. The existing
`observe` legacy revision fallback and `required` mode are unchanged: clients
that discover revisions send `If-Match` with the revision they read.

An overlapping edit returns `409 CONFLICT`, lock timeout returns `503 LOCK_TIMEOUT`,
and a read/write failure inside the status mutation returns `500 IO_ERROR`.
Malformed life.txt content returns `400`. No automatic retry is performed;
reload and check the current status before explicitly retrying, especially after
an I/O error whose persistence outcome may be uncertain. Status successes and
mutation conflict/lock/I/O responses use `Cache-Control: no-store`.
Writers using the shared lock are serialized; editors that ignore it are checked
by content hash before replacement and after saving. As with the shared mutation
contract, this is not an operating-system lock on arbitrary external editors.

`GET /api/review` returns the same report as the CLI `review` command and the
MCP `get_review` tool: `completed_tasks` / `open_tasks` counts, a `completed`
list (title, done date, project, id), per-habit completion rates, journal
entries with excerpts, a `mood_trend` list, and `elapsed_by_project` totals.
Range selectors follow the CLI precedence: `week=true`, then `month=YYYY-MM`,
then `from`/`to` (defaulting to the current week start and today). Invalid
selectors return `400`.

Example message payload:

```json
{
  "title": "Review slides",
  "sender": "self",
  "recipients": ["alice", "bob"],
  "notify_at": "2026-06-06T09:00",
  "channel": "teams"
}
```

## GUI

The browser GUI supports:

- Listing and filtering items
- Sorting items by line, time, title, type, status, or source
- URL-driven filters, ordering, limits, and view selection
- A contextual View Guide below the header. It explains the active workspace
  and exposes the most common actions for that view, such as New record,
  Quick add, Calendar navigation, Review Markdown copy, or Team/Status
  navigation.
- Contextual hover/focus help on primary controls, workspace tabs,
  Calendar navigation, export/group/sort controls, and the
  record editor. Tooltips are viewport-aware so they avoid clipping at the
  edges of small browser windows.
- Keyboard-friendly workspace navigation: the header view bar is exposed as a
  tablist, `Left`/`Right` move between views, `Home`/`End` jump to the ends,
  and a skip-to-content link lets keyboard users bypass the header.
- **Today**, **Items** and **Dashboard** in the top bar, with other views
  such as **Calendar**, **Agenda**, **Focus**, **Review** and **Graph**
  available through **Features**.
- A Dashboard view with clickable KPI tiles (open, due today, overdue,
  blocked, recent completions), today's agenda, a needs-attention list, a
  14-day completion chart, and per-project progress. Dashboard cards can be
  hidden, reordered, and capped through `web.dashboard.cards` and
  `web.dashboard.limits`
- A Focus view showing overdue, due-today, and in-progress work items with
  one-click done buttons and undo, plus today's timed events, reminders whose
  `at:`/`on:` falls today, undated "anytime" reminders, and a quick-add input
  that captures a task with `due:` today without leaving the view
- A Review view backed by `GET /api/review` with This week / Last week / This
  month / Last month presets, project filtering, custom from/to dates,
  clickable completed-task rows when records have an `id:`, and a Markdown
  copy action for weekly-report or chat handoff workflows
- An Agenda view: a flat, filterable list backed by `GET /api/agenda` (see
  [URL Parameters](#url-parameters)) with one row per matching day or occurrence in the
  selected range, each with its own `when`.
- A Calendar view with **Day**, **Week** and **Month** modes. Day and Week use
  a time grid (hour axis, blocks sized by duration, side-by-side columns for
  overlapping events, an all-day row, and a current-time line); the Timeline
  view is folded into it, and `?view=timeline` redirects to Calendar Day.
  Month shows continuous bars for multi-day records and a `+N more` popover.
  Colors follow the record's `project`. Direct manipulation (mouse/pen, or
  long press on touch) uses the same revision-guarded save as the editor:
  drag an empty slot to create an event (across several day columns for a multi-day timed event), drag across all-day cells or Month day cells to create an all-day or multi-day all-day event, drag a block to move it (also to
  another day), drag its bottom edge to change the end time, and drag a chip
  or bar in the Month grid or all-day row to another day. Multi-day records
  move as a whole, date-only (`on`/`due`/`do`) records move by days, and a
  repeating record asks for confirmation because the change applies to every
  occurrence (rules with `BYDAY`/`BYMONTHDAY` must be edited in the editor).
  Read-only records are never moved; a short message explains why. Esc
  cancels a drag; a stale revision reloads the calendar and shows a message.
  Records plotted in a month or single-week grid —
  including expanded repeat occurrences — on every day they match, not only
  the first. A multi-day record shows a `day X of Y` badge on each of its
  cells. Cells show the first few entries with a `+N more` expander,
  color-coded per record type and overdue/due-soon state, a today highlight,
  and per-day counts. Clicking an entry opens the record detail modal;
  clicking a day number opens that day in Agenda. Prev/Next/Today navigation
  and Month/Week mode are keyboard-driven (`,` `.` previous/next period, `t`
  today, `m` toggle mode) and persisted in the URL via
  `?view=calendar&calmode=day|week|month&cal=YYYY-MM-DD` (keys `d` `w` `m`). The first weekday
  column follows the `web.week_start` config (`monday` default or `sunday`)
- A Team view: a presence board combining latest status records (colored
  presence dot and state badge per person), open messages addressed to each
  person, and an open/overdue workload summary per assignee — designed for
  wall displays with `?view=team&refresh=60` and the fullscreen toggle
- Colored presence indicators on the Status and Team views: state values map
  to a dot and badge color (available/free/online → green, busy/meeting →
  red, focus/dnd → violet, away/lunch → amber, out/offline or ended → gray
  outline; anything else → blue), with the state text always shown so color
  is never the only signal
- A fullscreen toggle (header ⛶ button, `f` key, or command palette) using
  the browser Fullscreen API — pairs with kiosk/display mode for wall
  screens
- A Display workspace tab and command-palette action for read-focused wall
  displays. Display mode hides editing controls, keeps a visible Exit Display
  button, uses a light wall-display palette unless the page is in dark theme,
  and follows browser Back/Forward URL state.
- Showing near-current agenda records with a blocked-item filter
- Showing active status / presence records
- Status (`S`) authoring offers the shared common presence states in a selector.
  Choose **Custom…** to enter any other `state:` value; existing custom values
  reopen unchanged and remain free-form Format data.
- Team cards include a `View items` action that opens the shared Items view
  filtered with `user=PERSON&open_only=true`, so presence, assignments,
  sent messages, and received messages can be inspected from one place.
- Showing due message notifications
- Showing repeated agenda occurrences with occurrence badges
- Browser notifications after the user grants permission
- Showing message threads in the record detail modal using `parent:`
- Replying to message threads from the record detail modal
- Keyboard-trapped modals for Help, Git, Undo history, record details, and the
  record editor
- A fuzzy command palette with actions, view switching, Calendar/Kiosk/Display
  shortcuts, and recently opened items
- Guided empty states in the Items view. When no records exist, the UI offers
  New record, Quick add, and the command palette; when filters hide all
  records, it offers Clear filters and New record.
- Showing ID reference graphs for `parent:`, `ref:`, `depends_on:`,
  `blocks:`, `related:`, `duplicate_of:`, and `replaced_by:`
- Rendering sanitized Markdown title/body/note previews
- Highlighting search matches in titles, details, and body/note previews
- Creating new items in a centered record editor modal (`＋ New` or `n`) with
  viewport-aware hover/focus help on the New button and the editor Status,
  Type, Title, and Details fields
- Importing a raw life.txt line/body block into the editor through the server
  parser, with a live parse preview before writing
- Selecting editable items and saving changes
- Deleting editable item lines
- Session undo history for the last five undoable browser actions, available
  from the command palette as `Show undo history`

Editable items are items from the writable file. Items loaded from generated
files, such as `.generated/google_calendar.life.txt`, are shown read-only.

The selected view fills the main content area. Use **Create** to open the record
editor, or select an existing record to open its detail drawer.

### Beginner Authoring Mode

The record editor's Type and Status fields default to showing every Format
1.0 value (Full mode). A "Hide advanced options" / "Show advanced options"
button at the top of the editor toggles **Beginner mode**, which narrows
those two selects to the [Beginner / Minimal
Profile](./getting-started.md)'s subset -- `T`/`E`/`N` types and
`[ ]`/`[x]`/`[N]` statuses -- reusing the exact same vocabulary
`lifetxt/beginner_profile.py` defines (also exposed at
`GET /api/beginner-profile`) rather than a second, Web-only copy of it.

This is presentation only: no Format, parser, or data change is involved.
Opening an existing record whose Type or Status falls outside the beginner
subset (for example a `D` deadline or a `[/]` in-progress status) always
keeps that value visible and selected, even in Beginner mode -- it is never
silently hidden, dropped, or rewritten. The preference is remembered per
browser (not shared across devices or with other viewers) and defaults to
Full mode, so nothing changes for an existing user until they opt in.

### JSON values and start conditions

In the record editor or Drawer Edit, open Details and enter one field per line. Use `tag:json<< ["work","calls"] >>` for multiple tags, or `requires:review=done` to wait for the item with `id:review` to complete. A JSON block can span lines. Agenda distinguishes waiting for a condition from a condition that cannot be evaluated.

### Set up habit guidance in the record editor

For a new record, open **New Record** and select **Habit (H)**. In Beginner
mode, show advanced options to create a habit. For an existing habit,
right-click its row in Items and select **Edit**. Fill in either **Habit cue** or
**Habit minimum version**, then save. For example, use “After breakfast”
and “Review one word.” The Day Planner displays these values on the habit
card. To remove a value, clear its field and save.

## Web UI Configuration

`/api/config` exposes a safe subset of `web.*` settings to the browser. The
GUI applies these values at startup:

```json
{
  "web": {
    "theme": {
      "accent": "#0e7a65",
      "accent_hover": "#0a6252",
      "accent_soft": "#e0f0ea",
      "accent_ink": "#ffffff"
    },
    "dashboard": {
      "cards": ["today", "needs_attention", "completions", "projects"],
      "limits": {"today": 7, "needs_attention": 7, "projects": 7}
    }
  }
}
```

Supported theme token names mirror the CSS variables without the leading
`--`: `bg`, `panel`, `panel_2`, `soft`, `ink`, `muted`, `line`,
`line_strong`, `accent`, `accent_hover`, `accent_soft`, `accent_ink`,
`danger`, `warn`, `ok`, `info`, `violet`, `shadow_1`, `shadow_2`,
`shadow_3`, `r_sm`, `r_md`, and `r_lg` plus the matching `*_soft` semantic
tokens. Dotted keys such as `"theme.accent"` and `"dashboard.cards"` are also
accepted for flat config generators.

## Completion

Text fields complete the values your file already uses, so you reuse
`project:research` instead of creating `project:reserach` beside it. The
candidates come from the same layer as the shell completion scripts, the TUI,
and the MCP `complete` tool, so every surface agrees.

The quick-add bar completes each token as you reach it:

| Typing | Completes |
|---|---|
| `@` | project |
| `#` | tag |
| `!` | priority |
| `^` | date words (`tomorrow`, `next_friday`, `+3d`) |
| `KEY:` | that key's values, e.g. `assignee:` offers people |
| a bare word after the title | detail key names |

The presence bar completes presence states, and the record editor completes
inside its Details box.

Keys: `↑`/`↓` to move, `Tab` or `Enter` to accept, `Esc` to dismiss, and
`Ctrl+Space` to ask for suggestions without typing more. Tapping a suggestion
works on a phone. `Enter` accepts the suggestion rather than submitting the
bar, so a half-typed word cannot be filed by accident.

### `GET /api/complete`

The endpoint behind it, also useful on its own:

```bash
curl 'http://127.0.0.1:8000/api/complete?kind=project&prefix=re&limit=10'
```

```json
{"kind": "project", "prefix": "re", "candidates": ["research"]}
```

| Parameter | Meaning |
|---|---|
| `kind` | `state`, `project`, `tag`, `person`, `id`, `type`, `status`, `context`, `priority`, `key`, `team`, `service`, `channel` |
| `prefix` | Optional filter; prefix matches rank above substring matches |
| `limit` | Maximum candidates, clamped to 200 (default 20) |

`person` spans `person:`, `owner:`, `assignee:`, `attendee:`, `sender:`,
`recipient:`, and `user:` at once. `state` and `priority` list the documented
values first, then any others your file uses. An unknown `kind` returns 400
with the supported list.

## Interface Language

The GUI ships English as its source language and translates the interface in
the browser. Set the language per session with `?lang=ja`, or make it the
default for a workspace with `web.language` in `.lifetxt.json`:

```json
{"web": {"language": "ja"}}
```

`?lang=` overrides the config value, so a shared config can still be viewed in
English with `?lang=en`. Any other value falls back to English.

Two rules govern what gets translated:

- **Interface chrome is translated.** Buttons, tabs, view guides, keyboard-help
  rows, select options, and the `title`, `placeholder`, and `aria-label`
  attributes behind them. Labels that embed a live value — `View all 63 (55
  more)`, `Open 2026-07-20 in Agenda`, `3d overdue` — are matched by pattern so
  the numbers and dates pass through untouched.
- **Your records are never translated.** Titles, details, projects, tags, and
  people come from `life.txt` and are rendered verbatim. A task you named
  `Done` stays `Done`; it is not rewritten into the translation of the status
  word.

Views render asynchronously, so the page keeps watching for newly rendered
content and translates it as it appears. Switching views, refreshing, or
paging through the calendar does not leave English fragments behind.

## URL Parameters

The GUI reads query parameters on load. This is useful for bookmarks, wall
displays, and sharing fixed views.

Examples:

```txt
http://127.0.0.1:8000/?kind=T&open_only=true&sort=time&order=asc
http://127.0.0.1:8000/?view=dashboard&refresh=60
http://127.0.0.1:8000/?view=agenda&around=now&window=1d
http://127.0.0.1:8000/?view=calendar&calmode=week&refresh=120
http://127.0.0.1:8000/?view=focus&theme=dark
http://127.0.0.1:8000/?mode=display&window=12h&sort=time&order=asc&limit=20&refresh=60
http://127.0.0.1:8000/?mode=display&type=S&person=self&refresh=30
```

Supported parameters:

| Parameter | Meaning |
|---|---|
| `view=today\|dashboard\|agenda\|calendar\|focus\|matrix\|review\|messages\|team\|status\|notifications\|stats\|graph` | Open a full-screen view; `view=messages` also defaults the item filter to type `M` |
| `view=timeline` | Compatibility alias that opens Calendar Day on today |
| `mode=display` or `view=display` | Wall-display mode: hides editing controls and enables auto-refresh |
| `mode=kiosk` or `view=kiosk` | Always-on kiosk board mode with auto-scroll and card grid |
| `preset=NAME` | Apply URL parameters from config `views.NAME` |
| `workspace=agenda\|status\|notifications\|stats\|graph` | Legacy alias for `view=...`; `workspace=new` opens the record editor modal |
| `refresh=SECONDS` | Auto-refresh interval; display mode defaults to 60 seconds |
| `kind=E` or `type=E` | Filter by life.txt type |
| `text=VALUE` or `q=VALUE` | Search title, line text, and detail values |
| `fuzzy=true` | Also match `text`/`q` within a small typo/edit distance, not only an exact substring; opt-in, Unicode-normalized |
| `open_only=true` or `open=true` | Show unfinished workflow items only |
| `status=todo` | Filter by status or status alias |
| `project=VALUE`, `tag=VALUE`, `tag_all=VALUE`, `exclude_tag=VALUE` | Filter by tags and projects |
| `user=VALUE`, `team=VALUE`, `person=VALUE` | Filter by users, teams, or presence target |
| `owner=VALUE`, `assignee=VALUE`, `attendee=VALUE` | Filter by people details |
| `sender=VALUE`, `recipient=VALUE` | Filter by message details |
| `sort=line\|time\|title\|type\|status\|source` | Item sort key |
| `order=asc\|desc` | Item sort order |
| `limit=N` | Limit item and agenda results |
| `around=now`, `window=1d` | Agenda range |
| `from=YYYY-MM-DD`, `to=YYYY-MM-DD` | Agenda range |
| `calmode=day\|week\|month` | Calendar mode when `view=calendar`; the UI updates this value when the Day/Week/Month buttons are used |
| `cal=YYYY-MM-DD` | Anchor date of the visible calendar period; the UI updates this value on Prev/Next/Today navigation |
| `after=VALUE`, `before=VALUE` | Item time filters |
| `notify_refresh=SECONDS` | Notification polling interval |
| `notify_lookahead=DURATION` | Future notification lookahead for browser notifications |
| `kiosk_cols=N` | Fixed kiosk card columns, up to 8 |
| `kiosk_filter=kind:T,status:[/]` | Kiosk-only compact filter expression |
| `kiosk_title=TEXT` | Header title shown only in kiosk mode |
| `theme=dark` or `theme=light` | Force the color theme; useful for kiosks and wall displays where `localStorage` cannot be pre-seeded |
| `lang=ja` or `lang=en` | Interface language, overriding config `web.language`; records are never translated |
| `graph_root=ID`, `graph_depth=N` | Initial graph panel root/depth parameters |
| `id=VALUE` | Open one record's detail drawer directly, resolved by its canonical `id:` through the same `GET /api/items/{id}` route the REST API exposes (#837/#838); an unknown ID shows a clear not-found message instead of silently opening another record |
| `line=N` | Open one record's detail drawer directly by 1-based line number; used automatically as a fallback deep link for records with no `id:` |

### Record Deep Links

Loading `http://127.0.0.1:8000/?id=task-001` opens that record's detail
drawer immediately once the app has finished loading, using the same
canonical-ID lookup as `GET /api/items/task-001`. Opening a record from the
normal UI (clicking a row, using the command palette, jumping to a
blocker/dependency) updates the URL to `?id=<id>` so it can be bookmarked or
shared; closing the drawer removes the parameter again. Records with no
`id:` fall back to `?line=N`, which shifts if lines above it change -- add
an `id:` detail for a link that survives edits. Browser Back/Forward moves
between the drawer states the same way normal navigation created them.

The record detail drawer's **Share** button copies this same URL (current
origin, current unrelated query parameters preserved, `id`/`line` set to
the open record) to the clipboard.

For a record with a canonical ID, **Stable link** copies the separate
host-independent form, such as `lifetxt://item/task-001`. The value contains no
Web origin, port, deployment path, or credentials. Copy success or failure is
shown with the same bounded toast feedback as **Share**; the keyboard-accessible
button is disabled for records without a canonical ID.

A logical, host-independent form of the same identity --
`lifetxt://item/<id>` -- is also available for references that should not
embed a specific deployment's host/port; see
[Item Links](item-links.md) (#840).

## Command Palette

Press `Ctrl+K` to open the command palette. It supports fuzzy matching, shows
recently opened records when the query is empty, switches between views
(`Go to Dashboard`, `Go to Focus`, ...), and includes common actions such as
quick-add, export, theme toggle, kiosk mode, and agenda blocked-filter
toggling.

### On A Phone

The browser UI is built for touch as well as a desktop.

**Selecting records.** Checkboxes are always visible on a touch device. On a
desktop they appear on hover, which a finger cannot do, so without this there
would be no way to select anything and every bulk action and slash command
would have nothing to act on. Tap a checkbox to select; the bulk toolbar then
docks to the bottom of the screen within thumb reach.

**The ⌘ button.** `Ctrl+K`, `n`, `q`, and `x` do not exist on a phone, so a
floating button in the bottom-right corner opens a short menu with the same
entry points: commands, quick add, new record, set status, and refresh.
"Commands" opens the palette already in `/` mode.

**Layout.** Crowded rows — the toolbar, view tabs, filter pills — scroll
sideways rather than stacking into a wall of full-width buttons. The page
itself never pans horizontally. Dialogs and the record detail open as bottom
sheets instead of centred boxes.

**Details.** Form controls are 16px on small screens, because iOS Safari zooms
in on a smaller focused input and does not zoom back out. Touch targets are at
least 44px. Fixed elements respect the display cutout and home indicator via
`env(safe-area-inset-*)`, and full-height elements use `dvh` so the collapsing
URL bar does not push content out of view.

Nothing about the desktop layout changes: the floating button is hidden, the
bulk toolbar stays inline, and dialogs stay centred.

### Slash Commands

Press `Ctrl+K` and type `/` to run the same commands the TUI uses. The catalog
is served from `/api/commands`, which derives it from the TUI command registry,
so a command name, alias, and meaning are identical in both places.

```
/done                 mark the selected records done
/status active        set a status on the selection
/set owner dana       set any detail on the selection
/due +3d              set due:, using the shared date tokens
/assign carol         set assignee:
/add Buy milk @home   capture with shorthand sigils
/state focus          record presence, closing the previous status
/timer start          start the shared timer on the selected record
/project work         filter by project
/export csv           download the current view
```

Commands act on the **checkbox selection**, falling back to the currently
selected record when nothing is checked. `/mark all` and `/mark none` manage the
selection; `x` toggles one row.

A command that only makes sense at a terminal (`/edit`, `/quit`, `/limit`,
`/window`, `/undo`) is still listed, under "Terminal only", with a short note
explaining the browser equivalent, rather than being hidden.

Arguments are preserved when you press Enter, so `/due tomorrow` runs with its
argument even while the palette is highlighting a different row. Date tokens are
resolved on the server, so `tomorrow`, `monday`, and `+3d` mean the same thing
in the browser, the TUI, and the CLI.

### Quick add shorthand and presence

The quick-add input accepts shorthand or one complete life.txt record through
`POST /api/items/capture`. The server resolves the input; a malformed leading
`[` record attempt fails without writing. Planner and `/capture` use the same contract:

See [Quick capture and shorthand](./quick-capture.md) for the complete token,
escaping, validation, and surface-difference contract.

```
Buy milk @home #errand !high ^tomorrow
```

`@` sets `project:`, `#` adds `tag:`, `!` sets `priority:`, and `^` sets `due:`
with the shared relative date tokens (`today`, `tomorrow`, weekday names,
`+3d`). A live preview under the input shows exactly what will be written, and
the expansion happens on the server so it cannot drift from `lifetxt quick`.

Press `p` to open the Quick Status bar. Choose a common state from the selector,
or choose **Custom…** and enter any other state. The separate activity/title
field is optional, so selecting `focus` and entering `Deep work` is equivalent
to the earlier `focus Deep work` input. Press Enter from the custom-state or
activity/title field, or choose `Set`, to record it; the previously open status
is closed in the same request. Switching away from and back to **Custom…** keeps
the typed custom state until a successful submission. `End` closes the current
status without requiring or opening a new one. Repeating the state that is
already open writes nothing and reports it. Both actions are also in the command
palette as `Set status` and `End status`.

There is no browser-side "save view" feature: shareable views are plain URLs
(every filter, sort, and view choice is reflected in the query string), and
reusable presets are defined in config `views.NAME` and applied with
`?preset=NAME`.

## Browser and Desktop Notifications

The GUI polls `/api/notifications` and shows due type `M` records in the
Notifications view. Open **Features → Team and notifications → Notifications**.
Turn on **Automatic alerts** and, in a browser, allow the site's notification
permission. Use **Send test notification** to check the device's notification
settings. **Retry** sends an individual occurrence again. Testing and retrying
work while automatic alerts are off.

Web alerts require HTTPS or a local trusted origin and a browser that supports
page notifications. Keep the tab open. The desktop app sends native OS
notifications while the app is open, including when minimized. Desktop banners
omit item details. The browser preference is per site and browser profile, and
the desktop preference is stored in the application's configuration directory.

Notification selection uses:

- `recipient=` query parameter, then `person=`, then `notifications.recipient`
  or `user.name` from config.
- `notify_at:` for one notification time.
- `notify_from:` / `notify_to:` for an active notification period.
- Open workflow statuses only: `[ ]`, `[/]`, `[>]`, and `[?]`.
- `ack:` suppresses future notifications for that message.
- Future `snooze_until:` suppresses notifications until that timestamp.

The notification panel shows `Ack` and `Snooze ...` actions for records with an
`id:`. The snooze duration defaults to `notifications.snooze_default`; these
actions write to the configured writable file.

If notification permission is blocked, the GUI cannot request it again through
JavaScript. The notification panel shows a short guide telling the user to open
the browser site settings for the current URL and allow notifications there.

Email delivery is handled by the CLI watcher rather than the browser:
`python -m lifetxt notify life.txt --watch --email --email-to me@example.com`.
SMTP host/user/password values are read from environment variables named by
`notifications.email.*`.

## Graph And Threads

The Graph workspace panel reads `/api/graph` and renders a compact SVG reference
graph without external dependencies. Click a node to open that record in the
record detail modal. The modal also shows a smaller graph for the selected item
when it has ID references; the modal graph loads a depth-2 subgraph so indirect
blockers and related records are visible without leaving the modal.

In Graph, open **Show relationships as a list** to read each source → relation →
target and open linked records with the keyboard. **Filter by title or ID**
matches either end of each relationship in the current graph results. The list
shows up to 100 matches. Clear the field to restore the unfiltered list, or
change the root ID and depth to search a different part of the graph.

Use **Relationship labels** beside the layout controls. **Automatic labels**
hides edge labels that would overlap nodes or other labels. Select **Show all
labels** or **Hide all labels** to change the display. The current label mode
also applies to SVG and PNG downloads.

`/api/graph`'s `relations` and `include_temporal` query parameters (see the
route table above) are not yet exposed as panel controls; a client can still
call the endpoint directly with either parameter to narrow edges by relation
type or overlay a root's temporal neighbors.

Message items (`type:M`) with an `id:` show a thread section in the detail
modal. The modal also includes a reply form. Replies are records whose `parent:`
points at the root message ID and are also available from:

```sh
curl "http://127.0.0.1:8000/api/messages/thread/msg_001"
```

## Native Timeline Explorer

The item detail drawer's Native Timeline section (#769) turns `GET
/api/native-timeline/{id}`'s existing `temporal-timeline-v1` result (#762)
into a visually grouped, scannable history view instead of a flat event
list. The panel is pure presentation over that shared result -- it never
parses history records, recalculates ordering, or recomputes completeness
in JavaScript:

- events are grouped by day, newest first, with a marker and a short label
  for each event's record kind (item lifecycle, progress, ticket, time
  entry);
- known transition payloads (status/progress/schedule changes, and
  relation `added`/`removed` events) render a compact `before -> after`
  chip; every other payload field remains visible as plain key/value text
  through an expandable "Details" disclosure, together with the event's
  transaction id and source revision;
- a completeness badge ("Complete history" / "Partial / limited history")
  and any limitations, invalid-event counts, or diagnostics are shown
  prominently, immediately below the filter controls, and can never be
  mistaken for a complete record;
- when enough valid whole-percentage `progress:` events exist, a small
  bounded bar-height trend is shown next to the label; the exact
  percentage remains available as text regardless, since the trend is
  purely an additional visual aid;
- bounded `since` / `until` / `event` / `limit` filter fields delegate
  directly to the same query parameters the REST route and the TUI
  `/timeline` command already accept -- there is no second filtering
  engine;
- the panel is keyboard-accessible (native `<input>`/`<button>`/
  `<details>` elements only) and does not rely on color alone: every
  transition, coverage state, and warning also carries a text label.

This is an extension of the existing #762 Web UI/API foundation; the
underlying `/api/native-timeline/{id}` contract, its filters, and its
backward compatibility are unchanged.

## Context-Aware Related-Item Creation

From the record detail drawer, a `+ Related` button (#770) next to `Edit`
lets you create a new record with a relation to the currently open record
already proposed. Clicking it opens a dialog where you choose the relation from
labeled options (`related`, preselected, `parent`, or `ref` -- the same fields
the Format already documents). Choose with the pointer or the arrow keys,
then **Continue**; **Cancel** or Escape leaves the open record unchanged. It then
opens the ordinary "New Record" editor with that relation, and the open
record's `project:` when it has one, prefilled as plain, fully editable
lines in the details textarea. Nothing is created until you review the
prefilled fields and press **Create**; removing or changing a prefilled
line before saving is the same as editing any other detail line. A record
with no `id:` cannot be used as a relation target and the button reports
this rather than silently prefilling something else.

Each project row on the Dashboard's Projects card also has a small `+`
button that opens the same "New Record" editor with only `project:`
prefilled, for creating a new record directly in that project.

Both entry points reuse the existing `POST /api/items` create route
unchanged -- contextual creation is not a second create engine, and a
plain `+ New` with no selected context is completely unaffected.

Select a project name on the Dashboard's **Projects** card to open **Items**
filtered to that project. Existing URL filters (for example tags or text),
language and theme are kept; any open record's detail target is cleared.
The project name is a normal link: use Tab/Enter, open it in a new tab, or
use Back to return to Dashboard. The separate `+` button still opens creation.

## Charts

Chart endpoints return stable `labels` and `datasets` arrays for browser
rendering. `GET /api/chart/elapsed` accepts the same practical filters as the
statistics view, including `from`, `to`, `project`, and `group`.

When `group=daily`, `weekly`, or `monthly` is supplied, Elapsed returns a
project-by-period time series using the same workspace record date as the
other charts. Undated elapsed values appear in a separate final **Undated**
bucket. Omitting `group` keeps the project-total response for existing API
clients. Timer work is stored on its Task and its `source:task` focus-history
record is not counted again; Pomodoro focus-session records remain included.

```sh
curl "http://127.0.0.1:8000/api/chart/elapsed?from=2026-06-01&to=2026-06-30&project=research"
```

## Display Mode

Display mode is intended for always-on screens. It keeps the page read-only,
uses larger typography, hides the editor and filter controls, and refreshes
automatically. In light theme it uses a warm, high-contrast wall-display
palette; in dark theme it switches to the dark display palette. Open it from
the Display workspace tab, `Ctrl+K` command palette, `?mode=display`, or
`?view=display`. The header keeps an Exit Display button, and browser
Back/Forward navigation reapplies the URL state so kiosk or display styling
does not remain after leaving the mode. `display_title=TEXT` can override the
subtitle while Display mode is active.

Recommended examples:

```txt
/?mode=display&around=now&window=8h&sort=time&order=asc&limit=20
/?mode=display&kind=T&open_only=true&sort=time&order=asc&refresh=120
/?mode=display&type=S&active=true&refresh=30
/?mode=kiosk&kiosk_cols=3&kiosk_filter=kind:T,status:[ ]&kiosk_title=Today&refresh=60
/?view=messages&recipient=self&open_only=true
/?view=status&active=true
/?preset=my_messages
```

Kiosk mode is optimized for a shared or always-on screen. It hides editor
controls, auto-scrolls the item grid, supports fixed column counts through
`kiosk_cols`, and can apply a compact display-only filter through
`kiosk_filter`. Named view presets from config `views` can also set these
parameters. When auto-refresh loads new or changed records, kiosk mode briefly
highlights only the changed cards.

Files listed in config `sync_ics.generated_paths` or `sync_ics.output` are
marked as generated in API responses and are treated as read-only in the GUI.

### Port Cannot Be Bound

If `serve` exits immediately, the port could not be bound. `lifetxt` checks
before starting and names the cause:

```
ERROR: Cannot bind 127.0.0.1:8000 ([WinError 10013] ...).
Windows is reserving that port, so nothing can bind it even though nothing is listening.
```

**Windows reserved ports.** Hyper-V, WSL, and Docker reserve blocks of ports.
A reserved port cannot be bound even though nothing is listening on it, so
`netstat` looks clear and the failure is confusing. List the reserved ranges:

```powershell
netsh interface ipv4 show excludedportrange protocol=tcp
```

Port 8000 commonly falls inside a reserved range. Start outside it:

```sh
lifetxt serve life.txt --port 8080
```

Or set a default in config so you do not have to pass it every time:

```json
{ "web": { "port": 8080 } }
```

**Port already in use.** Another process holds it; stop that process or pick a
different port.

**Ports below 1024.** These need elevated privileges on macOS and Linux. Use a
port above 1024.

## Beginner path

Start with Today to see what needs attention, Items to find records, and Create
to add a task, event, or note. Empty views explain whether there is no data or
only no matching result and provide a safe next action. Open **Features** to
browse destinations by purpose, including Calendar, Graph, and Stats.

Under **Plan your time**, Calendar shows a day, week or month view, Agenda lists
upcoming items in date order, and Planner lets you plan a day and log habits.

In an empty writable Items view, select **Create your first task**. Enter a title
and select **Create**, then open the new task from Items to mark it done.
Select **Show all fields** before creating if you want to set a due date or add
other details.

Use **Create** (**New record** in the phone menu) to enter a task title and an
optional deadline. Select **Show all fields** to change the record type, status,
or other details.

### Personal Context onboarding

Open **Features → Capture and organize → Personal Context** to review current `person:self` facts or add
explicit context. The five labels—Profile, Preferences, Skills, Goals, and
Projects—are ordinary singular `tag:` conventions (`profile`, `preference`,
`skill`, `goal`, `project`), not new schema fields. Enter one atomic fact per
row and preview the exact Note records before saving.

Saving is deliberately sequential through the existing `POST /api/items`
route. If one write fails, the page reports saved, failed, and remaining counts
and keeps every unsaved fact editable; it does not claim batch atomicity. In a
read-only server, current context and preview remain available but Save is
disabled. The overview uses the same Context Capsule and health/currentness
resolvers as the CLI and MCP surfaces. The **Display** menu defaults to
**Current only**. Choose **Current and needs review** to include stale records,
or **Needs review only** to show just those records. The filter stays selected
after a review or review policy change. The counts cover both states across the
full list.
For a stale fact that you have deliberately reviewed, use **Still correct** to
reconfirm it. The action is one-record-at-a-time, preserves unrelated details,
and reloads the counts after success. Leave a fact stale when it needs later
review; use **Correct the record** when its content was wrong. The CLI proposal workflow remains available separately.
Superseded, expired, future-effective, conflicting, and historical-only records
remain excluded.



Personal Context review actions in **Features → Capture and organize → Personal Context** are explicit, single-record writes. **Still correct** reconfirms stale information; **Correct the record** writes a new corrected record with `corrects:<old-id>` while preserving the original. The Web correction is an authoritative direct mutation on explicit user action, using exact ID and source-revision CAS; the CLI correction proposal workflow remains available separately. **Changed over time** links the former record with `replaced_by:` and can set `valid_from:` on the replacement. **No longer valid** ends applicability with `valid_to:`. **Review later** simply leaves the record unchanged. Read-only Web hides these mutation controls and the backend still rejects writes with `403`.

## Completing a task with a date or time

Open a task's detail drawer and choose **Done date…**:

- **Now / current time** completes the task and sets `done` to the current instant, with second precision.
- **Custom / complete** saves the selected date and completes the task. Leave **Time (optional)** empty for `done:YYYY-MM-DD`, or enter a time to save an explicit UTC timestamp such as `done:2026-09-18T15:15:00Z` (2026-09-19 00:15 in Asia/Tokyo).
- **Cancel**, Escape, or closing the drawer before saving changes neither the task nor `done`.

The form shows the browser timezone used for time input. Timed values are stored
in UTC; date-only values retain the selected calendar date. Custom times use
minute input precision. A nonexistent local time during a daylight-saving jump
is refused; an ambiguous repeated time uses the browser's earlier occurrence.
Now uses the device clock. Existing `done` values are shown with an overwrite
notice: only choosing Now or saving Custom replaces them. Undo restores both
the previous status and details.

The original **Done** button remains available and preserves an existing `done`
value; it does not add a date when none exists.
**Complete + repeat**, bulk completion, and CLI/TUI behavior are unchanged.
Done date… completes only the selected task; it does not generate a repeat
occurrence. State and date are sent in one existing revision-protected update,
including the native `completed` history event when the task has an ID.

Personal Context review policy: each record displays its effective periodic interval
or no-periodic-review setting. In writable mode, **No periodic review** sets the
record's `review:never` override and **Use inherited review policy** clears it.
This changes only review metadata; **Still correct** separately updates freshness
(`updated:`). Correction, replacement, and expiry remain available. Current
workspace tag policies are configured under `personal_context.review.tag_policies`.
The **Priority Matrix** view groups active tasks into Q1–Q4 and Unclassified.
Importance is a human judgment; urgency is derived from due dates at the time
the view loads. Select a group to inspect its tasks. Manual `priority` remains
visible as separate metadata and does not affect classification. The view is
read-only and preserves source order.

`GET /api/priority-matrix` returns `evaluated_at`, `timezone`, counts for all five
groups, and task rows grouped by quadrant.

## Ordinary Notes

[Shared ordinary Notes across CLI, Web, Planner, TUI and MCP](ordinary-notes.md).
### Planner Past review activity

Past Planner days consume the read-only `temporal-life-review-v1` contract from
`/api/temporal-review?date=YYYY-MM-DD`. The selected date is resolved using the
workspace timezone, and the same bounded model is available through CLI and MCP
(`get_temporal_review`). Review rows are historical lifecycle evidence only;
scheduled records and current item state are not treated as proof of past
occurrence. Incomplete or truncated history remains visible as such.
### Planner presentation customization

Planner Day supports presentation-only preferences for section visibility and
order, plus Comfortable or Compact density. Workspace defaults are exposed in
`/api/config`; a versioned browser-local override may take precedence and can be
reset to workspace defaults. These preferences never filter records, alter
temporal eligibility, or change mutation/history semantics.
To share the applied Day layout, use **Customize → Put applied layout in URL**
and copy the address. A valid `layout` parameter takes precedence over the
browser's saved order, visibility, and density. Changes made while using that
URL update the link's layout. Automatic time bands stay browser-local.
Use `/planner` without `layout` to return to your saved layout.
Planner scope is bookmarkable with `area` or `saved_view` URL parameters. The
same authoritative scope is applied before Agenda, Command Center, ordinary
Notes, and Past Review aggregation; the browser does not filter returned rows.
Planner Today is resolved by the workspace timezone and periodically re-synced
from `/api/config` when the page returns to the foreground or crosses a date
boundary. Browser-local calendar time is never authoritative.
The main Web UI header provides direct links to Planner and Quick Capture. The
Planner and Capture surfaces retain their explicit links back to the main Web UI.

## Browser-safe attachment uploads

`GET /api/attachments/upload` returns path-free policy metadata: the effective
`max_upload_bytes`, writable state, 30-second total body-receive timeout and
maximum of two active uploads (including commit work) per app instance.
The byte limit is `min(10 MiB, attachments.max_file_bytes)`, using that setting's
existing `max_bytes` fallback. No new setting or dependency is required.

`POST /api/attachments/upload` attaches one file to an existing item in the
configured writable source. Send raw bytes, not JSON/Base64/multipart, using:

| Header | Value |
| --- | --- |
| `Content-Type` | `application/octet-stream` |
| `X-Lifetxt-Upload` | `1` |
| `X-Lifetxt-Item-Id` | Unique compact item ID |
| `X-Lifetxt-Filename` | UTF-8 percent-encoded basename; JS `encodeURIComponent(file.name)` |
| `X-Lifetxt-Expected-Revision` | Exact lowercase 64-character source SHA-256 from the revision API |
| `Authorization` | Existing `Bearer TOKEN` when API-token authentication is configured |

Example with `BASE_URL`, `TOKEN` and a freshly obtained `SOURCE_REVISION`:

```sh
curl "$BASE_URL/api/attachments/upload" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/octet-stream" \
  -H "X-Lifetxt-Upload: 1" \
  -H "X-Lifetxt-Item-Id: t1" \
  -H "X-Lifetxt-Filename: report.pdf" \
  -H "X-Lifetxt-Expected-Revision: $SOURCE_REVISION" \
  --data-binary @report.pdf
```

The server creates a random target in the attachment root's `web-uploads`
namespace. Filename is display metadata, never filesystem authority. Requests
cannot specify paths, query parameters, replacement, symlink/executable overrides,
compressed bodies or duplicate contract headers. Traversal, absolute/Windows
paths, reserved names, controls/bidi text, symlinked directories, non-regular
collisions, executable extensions and common executable signatures are rejected.
Existing MIME allow/deny policy applies to both filename-associated MIME and
conservative content classification: PDF/PNG/JPEG/GIF/ZIP signatures, UTF-8 text,
otherwise `application/octet-stream`. This is not malware scanning or full
format validation. Returned filenames must be rendered as text, never HTML.

The request marker requires browser preflight. When present, `Origin` must
match the effective scheme/host/port from the direct request or an explicitly
trusted immediate proxy. No CORS is added. `serve`/`web` disable implicit Uvicorn
forwarding trust; configure `remote.trusted_proxies` for TLS termination.
Writable non-loopback binds warn that HTTPS or an authenticated encrypted tunnel
is required; Bearer tokens alone do not protect plaintext HTTP. See the
[transport/deployment policy](web-transport-security.md) for setup, threat model,
upgrade behavior and confidential capability/signed URL handling.

201 responses follow `attachment-upload-receipt-v1.schema.json`: version,
random `attachment_id`, `display_name`, byte size, MIME, full source revision and
full attachment revision. No canonical file value, filesystem/journal/temp paths
or open commands are returned. `attachment_id` is a receipt identity, not a
bearer token or resolvable download URL; future projection/resolution contracts
remain #1100/#1101. The local item stores a normal relative hashed `file:` via
the existing compensated journal transaction. Its 16-hex stored hash differs
from the full revisions. No upload spool files are used; recovery journals
remain local evidence, with at-rest encryption outside this task (#1098).

Failures: 400 invalid input; 401/403 auth/read-only/origin; 404 unavailable item;
409 stale revision/collision/storage conflict; 413 size; 415 content/MIME/encoding;
408 incomplete/timeout; 428 missing revision; 429 busy; 503 transaction/storage
failure. Errors contain bounded path-free codes/messages. Do not silently retry
409 against a newer revision. A lost response after commit may mean success:
refresh authoritative state before explicitly retrying. For 503, the local
operator must inspect transaction recovery before resubmission.

The Web UI picker (#1096), described below, consumes this contract.
No download, preview, provider adapter,
URL fetch, archive expansion or synchronization is added. Existing generic
item/edit/Markdown and trusted local CLI/TUI/MCP contracts remain unchanged;
a safe receipt does not make legacy raw surfaces external-safe (#1100).

## Attach a file from the Web UI

Open an existing record's detail screen and use **Attachments → Choose attachment → Upload attachment**. The record must be writable and have an item ID. The filename, byte size and effective server limit appear before submission. Empty, known oversize and unsafe filenames are rejected locally; the server also enforces size, type and permissions. There is no upload in the new-record or unsaved editor form.

A successful upload refreshes the record and shows only its display name, media type and size. The latest receipt is kept only for this browser session; it is not a download link or an attachment inventory. Existing references get a generic summary in Overview. Explicit raw record/editor views and existing APIs retain their operator-oriented representation. No preview/download or provider UI is added.

While uploading, controls prevent duplicate submission. A conflict does not retry against a newer revision: use **Refresh record**, review the record and select the file again. Authentication, read-only and validation failures are visible. A lost response or server recovery error may follow a committed upload, so inspect the refreshed attachment references before trying again. Keep the page open until the operation finishes. Closing or navigating away releases the selected file from the UI; it cannot undo an already-sent request. Upload bytes and receipt metadata are not stored in browser storage.


For sensitive at-rest data, protect final attachments, atomic-write directories,
exact journal artifacts, retained recovery copies and backup destinations together.
lifetxt does not encrypt those files; its OS-private evidence profile is a permission
boundary. See [at-rest confidentiality](at-rest-confidentiality.md) for the threat
model, copy inventory, keys/recovery and platform-encryption deployment procedure.


## Attachment chunk platform policy

Chunk reads require the [optional confined Linux helper](attachment-snapshot-helper.md).
Linux is the official target; other OS are unofficial for this feature.
Without verified prerequisites, chunk reads fail closed. Existing response
fields and offset/limit clamping are preserved; other attachment operations
retain their existing policies.

## Read-only Daily Flow Lite API

Request proposals explicitly; no background calculation or automatic writes:

```text
GET /api/daily-flow?date=2031-02-03&day_start=09:00&day_end=17:00
```

All three parameters are required. Date must be a valid `YYYY-MM-DD` (excluding
9999-12-31); clocks use `HH:MM`, 00:00–23:59. End must follow start; `day_end=00:00`
means next midnight. Optional `area` or `saved_view` (one only, up to 256 characters)
selects candidate Tasks, never the fixed occupancy used to certify free time.
Timezone follows the first active source directive and workspace configuration;
unresolved local/host is rejected. There are no timezone, ranking or rest overrides.

The JSON is the unchanged shared `daily-flow-lite-v1` / `lite-greedy-v1` model:
`timeline` distinguishes fixed appointments and unsaved candidates; `instants`,
`free`, `unplaced`, structured `why`, `diagnostics`, `completeness`, `evaluated_at`,
`timezone`, `scope`, `source_revision`, `window` and `policy` retain core semantics.
Opaque source tokens and exact-byte SHA-256 revisions support stale detection;
reload before using proposals. They do not authorize writes. `Cache-Control: no-store`.

This local Web endpoint inherits `api.token` Bearer authentication and full access
to registered server inputs, including their record titles. It is not a Remote
principal-filtered endpoint; Remote tokens/cookies do not grant local access.
Do not expose a local full-workspace reader to clients requiring record-level
visibility isolation. Restricted-resource Remote credentials remain denied by the
existing legacy-route guard. No additional source can be requested by a query.
Workspace archive-role files are excluded; unregistered workspace sources are
never added. Other registered active files remain occupancy/dependency context.

Missing parameters/oversize query values return 422; invalid date/window/timezone
or selector returns a generic 400; configured Bearer auth failures return 401.
Valid computations, including partial/blocked results, return 200: inspect
`completeness`, not HTTP status alone. `occupancy_unavailable` is generic with no
partially read records, filenames, hidden counts or free slots. Unsupported
recurrence/unknown-duration/DST diagnostics are inherited from the shared core;
unknown occupancy never certifies free time. Complete `insufficient_capacity` is
separate from incomplete occupancy. Missing/corrupt/oversize sources fail closed.

Reads are bounded to 16 MB per file / 4 million decoded characters overall, plus
shared model limits (10,000 context items, 20,000 dependency edges, 1,000 candidate
Tasks/events and 2,048 slots). No occupancy is silently truncated. One whole
snapshot retry detects changes; repeated changes return `source_changed` with no
placements. No snapshot can prevent edits after publication. No record, journal,
undo or proposal is written. Existing startup revision-metrics initialization is
unchanged. Planner Day offers an opt-in projection described below.


## Suggested Daily Flow in Planner Day

Open `/planner` and select **Day** and a today/future date. Expand **Suggested
Daily Flow**, enter an explicit start and end (for example 09:00 and 17:00), then
choose **Get suggestions**. End 00:00 means the following midnight. This works
in read-only mode and makes a GET to the existing Daily Flow API only when
requested. The selected `area` / `saved_view` filters candidate Tasks; fixed
occupancy remains workspace-wide. Dates use workspace today and the response
uses the workspace timezone; browser timezone and URL timezone values never
override the Daily Flow engine. Other URL state is preserved.

The chronological list retains the engine order and labels fixed appointments,
unsaved suggested Tasks, breaks and buffers separately. Candidates show their
full estimate, deadline outcome and reasons. The API currently uses zero break
and buffer defaults, so these rows appear only when supplied by the shared
model; this UI introduces no policy override. **Not saved or executed** applies
to proposals, never to the authored fixed appointment itself. For an eligible
editable Task, choose **Review planned time**, compare the current start with
the proposed start and end, then choose **Save planned time**. The Task's
`do:` is set to the proposed start. The end is based on its existing estimate.
The estimate, deadline, status, and completion time are kept. If the source
changes, request suggestions again and review the new window. The save action
is unavailable for recurring or generated tasks or ambiguous existing plans.
Past dates show an unsupported message; use Review / Activity for actual history.

Complete / partial / blocked and occupancy certainty are displayed prominently.
Expand **Unplaced tasks**, **Diagnostics**, point events, completeness reasons
and **Source / revision and request context** for all returned evidence. Unknown
recurrence, unsupported DST, malformed input and missing estimates stay visible;
no timeline entries or insufficient capacity do not imply successful placement.
Source tokens and revisions are inspectable without raw paths. **Open current
item details** reads the existing record by its full ID and uses the normal
Planner detail dialog; records without IDs retain provenance without guessed links.

Changing date, scope, view, workspace today, or either window field clears the
result and ignores outstanding responses. Close the disclosure to discard it.
Request again after editing a record or before relying on a proposal: changes
after the snapshot cannot be detected automatically. Loading, empty, invalid
window, access-denied and network/server errors have explicit status messages;
retry with the same button. No plan is stored in a file or browser storage.
Native disclosures, labelled form fields and buttons support keyboard/touch,
live status and screen-reader lists; layout follows the existing safe-area,
dark-mode and reduced-motion styles. Automated Chromium checks cover phone
widths 320/360/390/430 and short heights; physical iOS/VoiceOver verification
remains a human check.

### Time-of-day emphasis in Planner Today

In **Day → Today**, **Focus now** defaults to **Auto**. Workspace time selects
Morning (05:00–11:00), Daytime (11:00–18:00), or Evening (18:00–next 05:00).
Select Morning / Daytime / Evening / Standard to override the emphasis for the
current page only; reload returns to Auto. Past, Future, Week and Month keep their
existing meaning.

Morning links to Schedule, Tasks and Suggested Daily Flow. Daytime highlights the
next fixed appointment and current/upcoming candidate cards in an explicitly
requested Daily Flow result. Evening links to recorded completions, Habits and
Journal. Completion evidence comes from the existing scoped Temporal Review,
not from a proposed plan or the current task status; bounded/incomplete review
and read errors remain labeled. Suggestions are never saved, completed or
rescheduled by this display. Flow reasons, unplaced tasks and diagnostics remain
available, and suggestions are never requested automatically.

**Customize → Automatic time bands** accepts HH:MM start times with
Morning < Daytime < Evening; Evening wraps to the next Morning. Defaults are
05:00 / 11:00 / 18:00. Values are stored only in this browser's existing
`lifetxt_planner_prefs_v1` preferences as `time_bands` (`morning`, `daytime`,
`evening`). Reset restores defaults; legacy or invalid values fall back to these
defaults without changing section order, visibility or density. If browser storage
is unavailable, changes last only for the current page. Older clients ignore the
added field; saving with an older client can discard it. There is no cross-device
sync, server configuration key, `config explain` entry or life.txt migration.
Hidden sections do not reappear through the Focus links. Standard removes
emphasis without hiding unfinished work; Quick Capture stays accessible.

`GET /api/config` now adds `current_datetime`, an offset-aware ISO 8601 workspace
current timestamp. It and `today` use one server clock snapshot. Existing fields
and authentication are unchanged; the response remains `Cache-Control: no-store`.
Planner reuses the existing one-minute config synchronization and focus/visibility
resume checks. It advances a server sample only with monotonic elapsed time, never
with the device's wall clock. Missing/invalid, over-two-minute-old, different-date,
failed or slow (>10s) samples fall back to Standard in Auto. Resuming discards the
old sample before refreshing; no new polling endpoint or Daily Flow rerun is added.

Area/Saved View Temporal Review selects targets using the existing selector,
then retains their native item/progress/ticket/time-entry history even when
history records lack area or other view fields. Saved View ordering and limits
still select the targets; the review event limit applies to their history.
Unselected targets and history are excluded. Malformed associated history stays
available for diagnostics, and missing history remains incomplete; current
status/done never creates a historical completion. Ambiguous target identities
or multiple parent values involving a selected target return HTTP 400 with a
generic message. The response schema and unscoped behavior are unchanged.

Future agenda composition uses the shared Agenda open-ended range sentinel.
Dated tasks/events return upcoming rows in Agenda order, capped by the review
limit and restricted to the selected scope and project. Recurring items use
Agenda's existing finite 366-day lookahead; distant nonrecurring dates remain
eligible. Ongoing spans overlapping the period-end boundary can also appear.
This repairs #1156 without changing response fields or writing life.txt.

## Work sessions in the Task drawer

Open an editable Task with an `id:` and use **Work session → Start work**.
The existing compound transaction marks the Task in progress, starts its timer
and opens busy presence. **Stop work** records elapsed time, closes presence
and stops the timer; **Complete and stop** also completes the Task. Stop
controls are available only for the session belonging to this Task/source.
An unrelated running timer/session must be stopped from its own Task; the
existing `/timer` slash command remains a separate API contract.

The section freezes the displayed record's file revision and independent timer
revision after consistent reads. Task **Edit** reuses the frozen file snapshot.
Pending operations disable repeated submissions. Read-only, generated and
missing-ID records cannot write. A conflict or rejected/uncertain result stops
the controls; use **Refresh record**, inspect the authoritative state, and
explicitly choose another action. No background replay or automatic retry is
performed. Failed editing preserves input: copy it before cancelling and
refreshing. If a transaction outcome is uncertain, ask the operator to inspect
the existing journal recovery contract before retrying. Restarting the browser
does not replay any session action. Normal observe and required UI writes send
item/timer/HTTP revision preconditions and do not use legacy fallback.

## Recovering from an error

When an error offers **Try again**, select it to retry that operation once. The
button is disabled while the operation is pending. **Technical details** expands
the diagnostic message; **Close** dismisses only that error notification. Other
notifications and Undo actions remain available. A failed retry keeps its error
visible. These controls do not add automatic retries for writes with unknown
results; follow the record-creation recovery guidance before creating again.

## Dashboard loading and partial errors

Dashboard distinguishes a successful empty response from a failed request. If
one data source fails, its affected counts show **Unavailable** instead of zero,
and its card reports the failure. Needs attention keeps rows from the source
that did load, while warning that the list is incomplete. A failed completion
read hides the previous chart; a chart rendering failure is reported separately.

The status above the counts names the affected data sources. Select **Refresh
dashboard** to reload all five Dashboard read requests. This does not retry a
write. A loading message marks the refresh, successful sections remain usable,
and a later response from an older refresh cannot overwrite the latest result.


### Complete several tasks with a completion date

Select tasks in **Items**, then choose **Done date…** beside the existing Done
button. Review the selected, eligible and skipped counts. Choose **Now / current
time**, **Date only**, or **Date and time**, then **Confirm completion**.
Now captures one UTC timestamp (second precision) at confirmation for all targets;
retries keep that value. Date only preserves `YYYY-MM-DD`. Timed input uses the
shown browser timezone and is stored in UTC; nonexistent DST times are rejected,
and repeated DST times choose the earlier occurrence as in the task drawer.
Close/cancel, Escape or clicking outside before confirmation saves nothing.

Only writable, open T tasks without `done` or `repeat` are eligible. Generated,
read-only, completed/cancelled and other record types are skipped with reasons.
Each task is saved separately: successful tasks stay completed if another fails.
The result lists individual outcomes and counts. **Retry failed tasks** checks
fresh authoritative data and retries only unchanged original tasks. A changed
record or an uncertain write that actually completed is never overwritten or
submitted again; refresh and inspect it before proceeding.

**Undo successful tasks** restores the original status and all details, but
refuses to overwrite a task changed since completion. Restore failures remain
visible and retryable. Closing and reopening Done date… retains these session
results; **Use current selection** starts a new operation and discards the old
result/Undo controls. Results are not retained across page reloads. The existing
Done, status, project and delete actions retain their behavior. No next repeat
instance is generated. ID-less tasks are accepted only when the source/line can
be verified unambiguously in the writable input; ambiguous identities fail closed.

### Reading and following relations

Open an item and select **Relations**. Explicit links appear first, with direction relative to the current item, relation type, title and available status/type. Unresolved references are labelled and cannot silently open an arbitrary record. **Lifecycle thread** uses the existing temporal reader; **Nearby dates (derived)** lists date-based suggestions separately from saved links. API bounds and consistency warnings remain visible. Read failures are shown separately from empty results.

Expand **Show graph** when needed; the list is the primary keyboard-accessible view. Open a related title to view that record; its header states the origin and offers **Return to original record**, which re-fetches the original item and focuses its Relations tab. Browser Back/Forward and canonical ID URLs continue to work. This local return context is only attached to the navigation history entry; a directly shared link has no inferred origin. Viewing relationships does not save or change any relation.

### Input-bar scrolling and reduced motion

Enable Reduced motion in View settings, then open Quick add or Set status.
The input is focused and brought into view without a scrolling animation.
With Reduced motion off, the existing smooth scroll is retained. Changes apply
the next time either bar is opened; Quick add still selects its input text.

In Items, `j` / `k` navigation also follows Reduced motion: the selected row
is brought into view instantly when enabled, and scrolls smoothly when disabled.

### Pause Kiosk auto-scroll with reduced motion

Open `/?mode=kiosk&motion=reduce` to display the Kiosk board without automatic
scrolling. The effective Reduced motion setting also pauses an already running
board at its next scroll tick. Turning it off resumes movement at the next
configured interval; manual scrolling remains available. The URL override takes
precedence over a saved preference, so remove `motion=reduce` to use that preference.

Kiosk backgrounds, cards, titles and metadata use the shared theme colors.
Open `/?mode=kiosk&theme=dark` for a dark board or use `theme=light` for light.
The green header remains the Kiosk mode indicator.

Shared field labels in Focus, Review and Graph, and the bulk completion date dialog, use the normal form styles independently of Kiosk mode. Open those views or select tasks and choose bulk completion as usual; no additional setting is needed.

Focus, Review and Graph align action buttons with the bottom of labeled inputs. Use Add or Apply normally; Review retains its stacked controls on small screens.

In Statistics, set **From / To** at the top of the page. The same inclusive
calendar period applies to Tasks, Habits, Heatmap, Mood, Elapsed and the
type/status breakdown. With only From, the period ends on the workspace date
obtained when the page loads. With only To, it starts 29 days before To.
**Last 30 days** clears the controls and selects that bounded default instead
of counting all records. Reload the page to refresh the workspace date.
The Dashboard's undated summary is unchanged. The selected period and each
successful result's applied period are shown separately. An invalid or reversed
range clears the old results without requesting data.

Daily, Weekly (seven-day intervals from From), and Monthly (calendar months)
are aggregation units within the period; partial buckets stop at To.
Tasks, Habits, Mood, and Elapsed use the selected unit. Elapsed is split by
project and period, with undated time in its own bucket. Task timer totals are
counted once; Pomodoro sessions remain included. The Heatmap shows only dates
in the requested interval.

The Statistics breakdown also summarizes explicitly recorded Focus sessions
(`record:focus_session`) in the selected period: session count, total, average
and longest recorded minutes, plus counts and time by source. Task timer and
Pomodoro session records are included here as sessions. Entries without a
positive recorded `elapsed` value are omitted. These metrics describe saved
session records only; they do not infer sessions from task elapsed totals.
Undated sessions follow the breakdown's existing inclusion rule.

The record date is the first valid value from `done`, `on`, `due`, `do`, `from`,
`created`, or `updated`, in that order. Task counts show current status by
record date (undated tasks are omitted); habit cells use recorded completion
dates, falling back to record date for completed habits without `done`.
Habit streaks end at To and can include earlier days. Mood uses journal record
dates; elapsed and breakdown include undated records. Web Statistics converts
offset-bearing timestamps to the workspace time zone before taking their date.
Date-only values and timestamps without an offset retain their written date.
Open **How dates affect the counts** below the period controls for a midnight
example and an explanation of where undated records appear.

Personal Context next-step links and the Server backup guide link use underlined theme text, including after visiting them. Open either view and follow the guidance link normally; no extra setting is needed.

## Desk (`/desk`)

Use `/desk?lang=en` or `/desk?lang=ja` to select the interface language for this URL. With no URL selection, Desk uses the workspace setting `web.language` in `.lifetxt.json`, with English as the default. Links from Desk to Top and Planner carry the current language.

Item details open HTTP and HTTPS values in `url` in a new tab and list multiple URLs individually. To arrange tasks by relationship, choose **Settings → Screen layout → Tasks → Task order → Group parent and child tasks**. A task with `parent:project-a` appears below the task with `id:project-a` when both are visible. Children moved between deadline groups show their original group. The screen layout saves this setting.

With Calendar **Day view** set to **24-hour clock** or **Horizontal timeline**, use **Series to show** to display plans, activity, or both. The horizontal timeline also offers **Visible hours** for the full day, morning, afternoon, or daytime. Records crossing a boundary are clipped to the visible hours. Click a segment or dot, or tab to it and press Enter, to open details. Gaps in the plan series have no timed plans. Gaps in activity have no recorded activity. The layout saves and shares these display settings. Hour marks and the current-time indicator orient both charts. All-day events appear in a separate group at the top of the scheduled list.

The day, week, month, and graphical day views show tasks (T), events (E), reminders (R), and deadlines (D) using `at`, `on`, `from` with or without `to`, `do`, and `moved_to`. The calendar labels `due` entries as deadlines. For example, `[ ] T "Review notes" at:2026-12-04T14:30` appears at 14:30. You can also use `on:2026-12-04 at:14:30`. Next event shows upcoming timed plans for today and skips deadlines, canceled records, and completed tasks. Free slots use the `at`, `on`, and `from` schedule of events (E). Deadline cards and the deadline countdown use `due`, while the event countdown uses timed events (E). Calendar plans omit notification fields and `done`.

Use **Settings → Layout** to export a versioned JSON layout. Choose a file to preview its column and widget counts, then select **Apply imported layout**. JSON excludes per-clock settings and saved-search criteria and can carry layouts that are too large for a share URL. You can choose a named startup layout separately for Desktop and Mobile. Layouts and presets in the URL take precedence. Select a copy of Upcoming deadlines to set its own view and horizon.

**Export design JSON** includes the current layout, all named layouts, theme, display mode, desktop/mobile folded state and startup layouts, clock appearance, and the layout editor’s view and grid guides. The import preview shows each device’s startup layout name, column count, visible widget count, and the number of additional saved layouts. Incoming layouts with a conflicting name get a numeric suffix. Earlier layout JSON remains readable. The design file excludes saved-search criteria, extra clock time zones, and countdowns.

For Calendar, Upcoming deadlines, Summary, or Habits, select **Density → Small chart**. Automatic density uses charts in small summaries. Choose the text summary for a text-only display. Tap the card title or press Enter to open the full widget.

For Tasks, Item search, and saved-search widgets, select **View → Cards** to show each item as a card colored by its due state, with its progress bar and tags. The number of card columns follows the widget width. List remains the default, and complete, start, and detail actions work as in the list. The view is included in saved layouts, shared URLs, and JSON exports.

Select **View → Board** to group the same items into Not started, In progress, and Done columns with a count each. Drag an editable task to another column to change its status; dropping on Done opens the completion-time dialog. Checkboxes and Start/Stop remain the keyboard and touch alternatives, and dragging is disabled in read-only mode. Columns wrap to fit the widget, so you can reach all columns by scrolling vertically on narrow screens.

Add **Priority matrix** from **Screen layout → Add widget**. The four quadrants group open and in-progress tasks by importance (`importance`) and deadline. Tasks with missing or invalid importance or an invalid deadline appear under **Unclassified**. Select a quadrant to see its tasks, then select a task to open its Desk details. The matrix follows the current Desk scope.

Mood uses a small line chart for the last 14 days with breaks where records are missing. In **Summary → Project progress**, choose the project to show in the small chart. Automatic selection uses the project with the most tasks.

Select a widget and open **Customization** to set its display name, accent color, or horizontal padding. The display name also appears in the preview and the widget navigation list. Item posting also offers **Initial posting type**. For example, use the original for tasks and a copy for journal entries. Settings are saved per widget and included in layout URLs and JSON. **Reset customization** restores these settings for the selected widget.

Add **Rotation** from **Settings → Screen layout → Add widget**. Under **Widgets to rotate**, select visible widgets in the same layout. The list also includes widget types that are not currently visible in the layout; these can be shown in the rotation without adding another visible layout tile. Use **Add another of this type** to include multiple unplaced instances. The **Rotation order and target settings** section has up/down controls and separate appearance settings for each added instance. To change a placed widget, select its own tile in the preview and open **Customization**. The panel shows one target at a time in the selected order. Select its name or **↗** to open the full widget. Set the interval to 5–300 seconds (default 30). Hovering over the panel or focusing a control pauses rotation. Automatic switching also pauses while the tab is hidden or reduced motion is enabled. Use **Previous widget** and **Next widget** to switch manually.

Buttons and links in the rotation preview forward to the live widget. Focusing an input opens the full widget and focuses that input, so Quick add and other forms remain usable. Rotation skips hidden or removed layout instances. Each copy has its own selection and interval. Saved layouts, shared layout URLs, and design JSON include target order and individual settings.

Add **Item posting** from **Settings → Screen layout → Add widget**. Select **New item**, then enter the type, status, and title. The form shows fields for the selected type, such as a deadline, scheduled time, or recipient. You can also enter a project, tag, and multiline body. For an event, enter a date for an all-day event, add a start time for a timed event, or enter start and end times for a same-day range. Select **Post item** to save to the workspace. If the form reports an unknown result, check the item list before creating a new post.

**Task and record widgets**

In **Settings → Screen layout → Add widget**, choose a list to place on Desk.

- **Tasks** — In-progress tasks, Deferred tasks, Pending tasks, Blocked tasks, Unscheduled tasks, Tasks without deadlines, Scheduled tasks (7 days), and Tasks completed today.
- **Other records** — Reminders (7 days), Recent notes, Notes with links, and Recent journals.

The seven-day lists cover today and the following six days, using the workspace calendar. Scheduled tasks use planning dates, while Tasks without deadlines checks for `due`. Tasks completed today uses `done`. Notes with links shows notes with HTTP or HTTPS `url` values. Select a title for details. Each list follows the Desk scope and shows up to 30 rows. The header shows both the number shown and total when more rows match.

**Export personal backup** optionally includes extra time zones and countdowns, saved-search criteria, and the small-chart project. Both options start unchecked. The import preview identifies the settings to replace. Only saved-search slots present in the backup are replaced. Share URLs and design JSON exclude these personal settings.

Under **Settings → Layout → Add widget**, add **Period progress** or **Date countdown**. Set the start and end of a period, or choose a fixed target, the next timed event (up to 30 days ahead), or the next open deadline. Date-only deadlines use the end of their date. Linked targets follow the current scope, and the workspace clock determines the time. Copies can use different targets, and **Density → Small chart** shows the compact view. Select the clock-settings option in a personal backup to carry fixed dates to another browser.

Use **Settings → Appearance → Display mode** to choose **Automatic**, **Desktop**, or **Mobile**. Automatic uses screen width and touch input. Desktop uses your saved columns. Mobile uses one column at any width. In Mobile mode, tap **Widgets** at the bottom to see every visible widget. **Go to** expands the chosen widget if needed and jumps to it. You can also switch display mode or collapse widgets from this panel. In Desktop mode, open it from **Settings → Widgets**. Use the **−** button in a card’s top-right corner to collapse it. Select the collapsed card to expand it again. This browser remembers the mode choice and separate collapsed widgets for desktop and mobile.

Automatic uses one column on phones and smaller portrait tablets, and multiple columns on landscape tablets with enough room. On short, wide touch screens, the shortcuts share the header row and secondary controls are available under **More**. Scroll the dashboard or jump to **Calendar**, **Tasks**, or **Quick add** from the dashboard shortcuts at the bottom of a portrait screen. In one column, the dashboard scrolls through the full widget contents. A fixed height becomes a minimum, so widgets can grow as their content changes. To open an explicitly summarized widget, tap its title. In **Settings → Layout**, tap a preview tile to reach its settings and use **Back to preview** to return to the same tile.

Built-in presets in Desktop mode fit automatically sized cards to the screen. If fixed sizes or other constraints cause overflow, scroll the affected column independently in a stacked layout. Keyboard users can focus a column and use the arrow keys to scroll. Free placement and layouts with spanning cards scroll on the board. Quick add keeps its input form directly available at automatic height, including in narrow columns.

In a stacked Desktop layout, select a card in the preview under **Settings → Layout**, then choose **Pin within column**. **Pin to top** and **Pin to bottom** keep cards at the ends of their column while the middle stack scrolls. If the pinned cards need more height, the full column can scroll too. Mobile, free placement, and layouts with spanning cards keep their usual reading order.

For a middle card, choose **Automatic height growth → Fill available space** to clear its fixed height and use the space between the pinned groups. Multiple filling cards share the remaining height after their minimum sizes are accounted for. Enable **Collapse when space is limited** on cards that can fold when Desktop is set to fit heights to the window. Later cards in the scrolling stack fold first and reopen when space is available. You can also open an automatically collapsed card directly. Pinning and automatic collapse preferences can be saved and shared with the layout. Enable **Always collapse** in the widget's layout settings to keep its title visible across reloads and display modes. Open the title to use the widget in a dialog. Closing the dialog returns to the collapsed card.

In a narrow portrait window, tap an event or task to open its details from the bottom of the screen. Scroll within the details to read longer entries and use **Close** at the bottom to return to the dashboard.

On supported touch browsers, Desk fits the dashboard and dialogs above the software keyboard and temporarily hides dashboard navigation to make more room. Navigation returns when the keyboard closes. Search and command fields request keyboard actions for searching and running commands.

Expand **Filters** in Item search or **Linked widgets** in Calendar when you need those controls. Saved search widgets show the criteria they use. Focus work and Habits also show progress bars. Widget headings and actions wrap according to their column width.

The calendar’s **Today** view includes all-day events and events that overlap today across midnight. An event with an end time shows **In progress** from start until end, then dims.

Use **Refresh** in the header to reload Desk data. The auto-refresh menu under **Settings → Appearance** offers **Off**, **15 seconds**, **30 seconds**, **1 minute** (default), and **5 minutes**. The setting is saved in this browser. Periodic refresh pauses while the tab is hidden. Desk and State use the same presence colors, including configured overrides.

An always-on work screen: workspace clock, today's calendar timeline and tasks. Click or press Enter on an event or task to see its details. Tasks can be completed or started/stopped, and quick add is available; all writes reuse the existing revision-guarded APIs and are disabled when read-only. The calendar zone toggles between today, the next 7 days and a month grid (pick a day to list its events). In a task's details you can change its due date; an event's details link to that day in Planner, and a timed event with a single start/end can have its title and times edited (changing the date shifts start and end by the same number of days); an event with a single `at` time can have its title, date and time edited. Use the completion button beside a task and choose **Complete now** or enter a date and time and choose **Complete at selected time**. The selected timestamp is stored in `done:` using the Desk clock’s time zone. Details offer a full Edit form (title, status, type, `key:value` details). Quick add supports the Quick and todo.txt syntaxes with the same preview/confirm flow as Quick Capture. **Settings → Appearance** selects the theme (automatic, dark, or light) and the refresh interval. Use **Settings → Alerts** to change notifications. The **Full screen** button enters and leaves browser full screen (it follows Esc, and is hidden where the browser does not support it).

Each block appears as soon as its own data arrives. Until then it shows **Loading…**; an empty message appears only after the data has been read, and a failed first read says it could not load. A change stays in progress (**Saving and refreshing…**) until the screen shows the result, and Desk asks you to wait if you start another one meanwhile. If the data changed elsewhere, nothing is saved: Desk reloads the latest content so you can check it and try again. It never retries a write automatically, and it tells you to reload the page if that refresh fails.

The Layout dialog can also add information blocks, hidden by default. **Habits** lists open habits and whether each is done today; **Messages and notes** lists unacknowledged messages addressed to you (or to no one) and five recent notes; **Upcoming deadlines** lists items due from today through 14 days with the days left; **Summary** shows tasks done today, overdue and open counts, and a per-project breakdown. They load only while shown; select an item to open its details.

On a writable Desk you can drag an open task onto a free-time slot in the calendar to set its scheduled time (`do:`), or onto a day heading in the deadline timeline to set its due date (`due:`). Both reuse the revision-guarded save and can be undone.

In the card and board views, an editable task shows a **Due** chip with a date picker that sets `due:` directly. Right-click a task, long-press it on touch, or press Shift+F10 (or the menu key) when the task row has focus to open a menu with **Complete**, **Move to tomorrow**, and **Open**, which does not require dragging. These actions also use the revision-guarded save and can be undone. The default list view is unchanged.

The **Attention** and **Pinned and recent** widgets also offer a **Cards** view in the widget settings. Attention cards are grouped by reason with a colour stripe (overdue, unread messages, unsorted) and a count badge; pinned and recent items appear as tiles labelled with their record type.

When the calendar's day view is set to a graphical view (24-hour clock or timeline), the week view shows a time grid: one column per day, timed events placed by start and end time in side-by-side lanes when they overlap, all-day events above each column, and today highlighted. With the list day view, the week view stays a list.

Add **Upcoming deadlines** and select it in the layout preview. Set **Deadline view** to **Timeline** and choose a **Time horizon** of 7, 14, 30, or 90 days. Deadlines are grouped by date from today through the selected horizon, with longer bars for busier days. Overdue items appear in a separate group at the end. Select an item to open its details. When linked to a Calendar date other than today, the widget shows only deadlines for that day. Choose **List** to switch back. Timeline settings are saved and shared with the layout.

**Settings → Clock** and the Clock card in the layout editor both open the clock options. Choose from digital, large digital or analog; size; 12- or 24-hour; seconds; the date format (including a custom format that uses the same tokens as the top-bar clock); weekday, week number and day of year; up to six other time zones; progress bars for today, this week (starting Monday) and this year; up to six named countdowns to chosen dates and times, with optional seconds; and the time until today's next event. All times use the workspace clock. The settings are saved only in this browser; an unusable saved value falls back to its default.

Under **Appearance**, choose a time/date arrangement, alignment, spacing, font, weight and clock color independently. The preview updates as you change settings. Named layouts and design JSON retain these settings.

To move a design without files, use **Copy design** at the top of Layout > Save and share, paste it into the paste box on the other device, and choose **Check pasted design**. The preview and apply steps are the same as for file import.

In **Time display**, use **Standard** to set the hour’s leading zero, the AM/PM position in 12-hour mode, and whether seconds are small or the same size as hours and minutes. Small seconds are omitted in the mobile widget. Choose **Custom** and enter a format such as `HH:mm:ss` or `A h:mm` to control exactly what the digital clock displays. In analog mode, choose hour marks, minute marks, or no marks, and choose which numbers to show. The preview updates when you change an option or leave the custom format field. Use **Reset clock** to restore the defaults.

The **Status** widget shows your current state, activity, start time, and elapsed time. Select **Change**, pick a standard state or **Custom…**, and optionally enter an activity. Select **Set** or press Enter in a text field to record it and close the previous state in one step, as in Quick Status. **End current status** closes the active state. Setting the same state keeps its start time and title unless **Restart even if this status is already current** is checked. The form keeps your input if saving fails. If the data changed elsewhere, close and reopen the form to review the latest state before saving again.

The **Layout** dialog can enable three work widgets. **Item search** combines a keyword, type, status, tag, and project and shows up to 50 matching items at a time. Open a result with a click or Enter to view details and, where allowed, edit it. **Needs attention** shows overdue tasks, unconfirmed messages, and open tasks or deadlines without a project, due date, or assignee. Choose which categories to show, open details to adjust a deadline, or use the row buttons to complete a task or confirm a message. The widget has its own refresh button and retains its last results if a refresh fails. **Notepad** keeps one draft in this browser. Enter a title and choose **Save as note** to add an ordinary note to the workspace. A failed save keeps the draft.

To keep a search on screen, enter its criteria in **Item search** and choose **Save as widget**. Name it and save it. You can keep up to three searches, refresh each independently, and change or remove it with **Edit**. Use **Layout** to hide, move, or resize each widget. Widget names and filters stay in this browser. A shared layout URL carries the widget positions and uses the recipient's own saved searches, if any.

**Settings → Layout** arranges the screen. Choose **Columns** (1–4), show or hide blocks, move them within or between columns, and choose text sizes. In a two-column layout, use the slider or number field to set the left column to 25–75%. With three or four columns, enter percentages under **Column width**. Each column keeps at least 15%, and editing one adjusts the others to keep the total at 100%. Try **Workday** for search, attention, and a notepad, or **Overview** for the calendar, tasks, deadlines, and summary. The browser saves your regular layout. Enter a name and choose **Save layout** to keep a copy with its clock settings in this browser, then choose it under **Saved layouts**. **Reset to standard** restores the original dashboard.

Use **Layout → Save and share → Manage design collection** to export selected saved layouts in one JSON file. Read the collection in another browser, select the layouts to save and choose whether matching names are kept, replaced or skipped. Select a saved layout to apply it. Up to 20 layouts can be saved. Collections exclude private time zones and countdowns. Named layouts also save theme and display mode.

Under each widget’s **Customization**, choose a surface and corner shape. Select automatic to restore the default.

Choose **Layout → Save and share → Put layout in URL**, then copy the address to share the block order, visibility, sizes, text sizes, and density. A valid `layout` parameter takes precedence over `preset` and the saved browser layout. An invalid or unsupported `layout` falls back to the selected preset or the saved layout. Use `/desk?preset=standard|clock|tasks|calendar|workday|overview|triage|notes|focus|daily|life-dashboard|balance|analytics|ambient` for a preset. Changes made while using either kind of layout link update the URL, and opening `/desk` without either parameter returns to the browser's saved layout. The theme and clock display settings stay browser-local. Columns wrap on mid-width screens and retain their relative widths within each group. They stack on narrow screens. A spanning widget sits below the widgets in the columns it covers.

The **Display preview** in **Settings → Layout** is also the layout editor. It shows widget positions, widths, and heights at the same scale. Toggle **Vertical** and **Horizontal** guides independently above the preview. Your browser remembers the guide settings. Find column count, widths, and overall text size under **Columns and text**. Drag a tile by its grip to place it before or after another tile, or drop it at the end of a column. Drag its bottom-right handle to resize. On a touch screen, tapping the grip or returning the resize handle to its starting position before releasing leaves the layout as it was. Use the arrow keys to select a tile and Shift plus an arrow key to resize it. Select a tile to open **Widget settings** on the right, or below the preview on narrow screens. **Small**, **Medium**, **Large**, and **Extra large** set a starting height and span. Small also uses compact styling. For a tile that only shows its essential values or entries, select **Small tile summary** under Density. Select its title to open the full widget. Automatic summary is reserved for very small tiles. Choose **Always show controls** if you want to keep the regular controls at any size. Choose **Fixed height** to enter a height. In a multi-column layout, Desk limits the displayed height to the available viewport and restores the saved size as space returns. Choose **Fill remaining space** for automatic growth. Calendar and Tasks also fill in **Automatic** mode. Use **Add widget** or **Add another copy** to add a tile. Data copies show the source content and provide **Open widget controls** for actions.

Sizes can be changed directly: in a two-column layout, drag the boundary between the columns to set their widths (25–75%), or the boundary below a block to set its height (touch works too). Boundaries are keyboard focusable: arrow keys adjust them, and double-click or Enter returns to automatic. The Layout dialog also sets a text size per block (default, small, medium, large, extra large). **Reset sizes** returns widths and heights to automatic, and choosing a column width clears a dragged width. Sizes are saved in the same browser. Narrow screens have no drag boundaries but keep the saved heights.

Use **Settings → Layout → Add widget** to add **Inbox** or **Review**. Inbox shows pending and deferred counts, pending proposals, and unread messages. Review shows workspace-wide totals for completed tasks, open tasks, and journal entries, along with recent completions. Choose this week or this month. **Statistics** shows workspace-wide totals by type and status. These widgets link to their full views. Under **Placement → Free placement**, drag tiles into empty space or set their horizontal position, distance from top, and width. If tiles overlap, later tiles move down. Free placement adapts to the available width. Widgets retain usable minimum heights, and the board scrolls vertically when needed. On narrow screens, widgets use the column-based order.

After switching a preset or resetting to standard, use **Undo layout change** to restore the previous arrangement. Save and share from the top of the editor. Tap a tile to jump to its settings on phones, and find the secondary header controls under **More**.

### Daily and historical visualizations

- Select **Calendar** in the layout editor and set **Day view** to **24-hour clock** or **Timeline**. The selected day's schedule and your recorded activity have separate tracks. All-day events appear in the list, and activity without an end time has a start marker. Select a row to see details. The calendar's week and month modes use their existing views.
- Use **Summary view** on the **Summary** card. **Daily progress** shows separate counts for tasks due today and today's habits in rings, bars, or numbers. Both full and minimum habit completions count toward progress. Rest days are excluded from the target count. **Project progress** shows the completed share of task records per project. Expand a card to see the matching tasks.
- Select 4, 12, 26, or 52 weeks under **Habit history range** on **Habits**. Pick a habit to see completed, minimum, rest, and unrecorded dates. Select a date to open the habit details. Arrow keys also move between dates.
- **Mood trend** uses the same 1–4 daily averages as Statistics across the workspace. Use **Mood date range** to choose a period. Gaps represent dates without an entry. Links open the respective day in Planner.
- Select **This month** and **This quarter** under **Settings → Clock → Progress bars**. The layout menu includes **Daily**, **Life dashboard**, **Balance**, **Analytics**, and **Ambient** presets.

### Focus and item actions

- Select **Focus work** under **Settings → Layout → Add widget**. The Pomodoro start buttons show the lengths of focus, short break, and long break. Once you start a timer, the controls switch to **Pause**, **Resume**, and **Stop**. When focus ends, **Start short break** becomes the primary button. When a break ends, **Start focus** becomes the primary button. Select a button to begin the next timer. The timer state survives reloading in the same browser. Select **Lengths** on the widget to open the editing dialog. Enter 1–180 minutes per phase (defaults of 25, 5, and 15) and select **Save**. The values apply when you start the next timer.
- Use **Choose task** or set a task as the focus task from its details. Editable tasks with an ID support shared work time tracking and adding or completing subtasks.
- Select **Timer and stopwatch** under **Settings → Layout → Add widget**. Enter a countdown from one second to 23 hours, 59 minutes, 59 seconds, or use the stopwatch to measure elapsed time in milliseconds. The two timers can start, pause, resume, and reset independently and carry over when you reload the same browser. Add more copies of the widget to run multiple countdowns and stopwatches. Enable **Completion sound** per countdown. After a reload, the browser may require you to interact with the page before it allows sound.
- Use **Pin item** in item details and reopen it from **Pinned and recent**. The browser stores both lists locally. A reference to an item with no ID may become unavailable when the item moves or is renamed.
- Open **Commands** or press `Ctrl+K` (`⌘K` on Mac). Enter `/add`, `/state`, `/done`, `/due YYYY-MM-DD`, or `/timer`. Check the target shown in the command dialog before changing an item.

### Linked dates and display controls

- Pick a date on Calendar and opt to link Tasks or Upcoming deadlines independently. Use **Add event in free time** to open the event form with a start and end already filled in.
- Expand a card in **Settings → Layout** and set the column span of a widget with room to its right, or use **Add widget** in an empty column. Narrow layouts adapt the display to their width. Expand a widget or select a saved layout from the header.
- Data widgets refresh independently. When a refresh fails for the same view, the previous contents and last successful update time remain visible alongside the error. Changing the calendar date or range shows the loading or error state for the selected range. Linked tasks and deadlines follow the selected date.
- **Share view** temporarily hides work content and shows only the time if the clock is visible in the layout. The mode persists when reloading the same tab and can be turned off from the header.

### Habit records and undo

- Each row in the **Habits** block records **Done**, **Minimum** (when `habit_minimum` is set) or **Rest**. **Undo done** and **Undo rest** remove today's record. The keys (`done`, `habit_minimum_done`, `habit_rest`) are the same as in the Planner, and the row shows `habit_cue` and `habit_minimum`. Read-only servers show no record buttons.
- After completing, starting or stopping a task, or recording a habit, **Undo** is offered for about 30 seconds. It restores only the revision that was just saved: after any other update nothing is reverted and a message says so. The next write replaces the offer. Completing a repeating task creates the next one and offers no undo. The share view does not show it.

### Display scope

The header's display scope selects **All items**, an Area or a saved view. It applies to the calendar, next event, tasks, attention, habits, messages and notes, deadlines and summary. A saved view selects items by its query, sort order and limit. Search, saved searches, pinned items, focus work and Status are not narrowed. **Quick add still writes to the same file.** The choice stays in this browser; if the saved scope no longer exists, Desk shows all items and says so.

The expand button in Quick capture opens the same draft in a larger dialog. Under **Settings → Screen layout → Quick add → Widget customization**, use **Visible buttons** to show or hide expand, add, new item, mood, journal and resume actions.

Use **Add in dialog** in Quick capture to enter an item type, title and details. The quick input draft is retained.

### Time alerts

**Alerts** in the header enables notices before events, at the end of a Pomodoro focus or break period, and for message reminders (`notify_at` and related keys). Everything is off at first. Enter up to eight comma-separated lead times from 0 to 1440 minutes, where 0 means the start. Each lead triggers once. Choose sound and browser notifications separately for each type. Browser notifications require permission. Optional quiet hours suppress sound and browser notifications, including across midnight. On-screen notices remain visible. Events use the current display scope and cover today and tomorrow. Alerts work only while Desk is open and hidden tabs may delay them. Where the notification API is unavailable, Desk reports that reminders cannot be used. Share view shows only the kind of notice.


## Quests and focus management (`/game`)

Open `/game?lang=en`, enable quest features in Settings, and save. Choose unassigned records, a named person, or all visible records. Settings are stored per browser. Take care with the selected scope on shared devices.

Completed tasks with an ID and `done:` earn 15 XP by default. Habits earn 10 XP per recorded day and half for a minimum completion. Rest days earn no XP. Scheduling an event earns no XP. Duplicate IDs, missing dates and future-dated completions are excluded. Undoing completion recalculates XP. Changing points also recalculates past totals. The default level interval is 100 XP.

Quests show tasks due today or earlier and habits without a completion or rest record today. Item links open the standard Web UI. Achievements and XP history are derived from current records.

Open **Pomodoro and focus** to use the existing Desk focus preset. Set focus, short and long break lengths, then start, pause, resume or stop the timer. Completed focus sessions use the existing Desk recording behavior.

In **Desk → Settings → Screen layout**, add Quest progress and Quests. The existing Focus work widget remains available. Disabling quest features leaves normal Desk and focus controls available.

### Areas, goals, weekly quests and rewards

In **Quests → Advanced settings**, enter area names and `project:` or `tag:` values separated by commas. Rules match exactly in order. Each completion awards XP to the first matching area only. Expand an area to see its contributing records and matching values.

Add existing tasks or notes as goals. The goal itself counts if it is a task. Progress follows children through `parent:`, prerequisites through `depends_on:`, and incoming `blocks:` links. Cancelled tasks are excluded and each task counts once. Expand a goal to inspect its numerator and denominator and any unresolved or cyclic references. Percentages use resolved tasks only.

Weekly quests show XP and completed tasks from Monday through today. Both targets are configurable. Add a reward name and total XP threshold, then claim it manually once unlocked. Claiming does not spend XP. An optional avatar animates briefly on claim and respects reduced-motion preferences.

Advanced settings and claims are stored in the browser separately for each scope. With standard Web collaboration login enabled, they are also separated by principal and workspace. Clearing browser storage removes them. Records and permissions remain unchanged. Add Weekly quests, Growth by area and Goal progress through the Desk screen layout settings.

Choose **Desk → Settings → Screen layout → Preset → Quests** for progress, weekly quests, areas, goals, tasks, focus, habits and calendar. You can also open `/desk?lang=en&preset=game`. Enable game features in `/game` first to see the projections.

Open item details in place from quests, goal tasks and area records. Desk uses its existing detail dialog and offers editing when permitted. The Quest page shows a read-only detail dialog with a link to the full interface. Links also support opening in a new tab.

Open Quests from Top → Features → Review your activity. The Quest page links back to Top. The Desk toolbar omits the Quest link; quest widgets retain their link to settings.


### Desk: Display sizes and low-power (e-paper) profile

Desk adapts from 240x240 up to 4K. Toolbar buttons never break mid-word, controls stay at least 24 px, and screens 2560 px or wider are scaled up (150%, 200% at 2560, 3840 px).

Open `/desk?profile=eink` for e-paper, monochrome or low-power displays: black-and-white high contrast, no animation, a clock without seconds, one-minute clock updates, 30-second alert checks and at least 5-minute refreshes. The choice is saved in the browser; `?profile=standard` turns it off. Without a choice, `(monochrome)` and `(update: slow)` displays use it automatically.

For IoT and other fixed displays, short readable parameters choose the layout without the editor-made `layout` value: `/desk?widgets=clock,next,tasks&cols=1&profile=eink&refresh=300` (widget names such as `clock`, `next`, `calendar`, `tasks`, `status`; `cols` 1-4; `refresh` seconds, 10-86400). `/desk?display=eink-small`, `wall-large` or `clock-only` selects a built-in preset (`eink-small` also turns on the e-paper profile). A `layout` value takes precedence; invalid values are ignored and defaults are used. URL-chosen layouts and displays are not saved in the browser.

For a lightweight read-only screen, open `/display` (or `/display?lang=ja`). The self-contained page loads a bounded snapshot from `GET /api/display/v1/snapshot`. By default it shows a title, clock, date, next event, current statuses, next actions, and update time. It fetches at most five tasks, looks seven days ahead for events, and refreshes data every five minutes. Optional `area` or `saved_view` query parameters select the same read scope as other Web views. The page is read-only and follows the server's existing authentication.

Configure the display with URL query parameters or the JSON configuration file's `web.display` section:

```json
{
  "web": {
    "display": {
      "title": "Lobby display",
      "elements": ["title", "clock", "date", "next_event", "statuses", "tasks", "updated"],
      "refresh_seconds": 300,
      "task_limit": 5,
      "horizon_days": 7,
      "scroll_mode": "auto"
    }
  }
}
```

`elements` selects any of `title`, `clock`, `date`, `next_event`, `statuses`, `tasks`, and `updated`. An empty `title` uses the language-specific default. `refresh_seconds` is 30–86400 seconds, `task_limit` is 1–8, and `horizon_days` is 1–14. `scroll_mode` is `auto` (ordinary page scrolling) or `fit` (no page scrolling). Fit mode compacts spacing and text to the viewport and truncates long rows; reduce visible elements or task count on very small screens.

```text
/display?lang=ja&show=clock,date,tasks,updated&title=Lobby&refresh=600&limit=3&horizon=14&scroll=fit
```

`show` is a comma-separated element list. `title`, `refresh`, `limit`, `horizon`, and `scroll` override their configured values for that URL only. They use the same bounds as the configuration settings. `area` and `saved_view` can be combined with these options, but cannot be used together. URL overrides are not saved. Restart the Web server after changing the JSON configuration file. Direct API calls use `web.display` values for `limit` and `horizon` when those parameters are omitted, and the API returns a `revision` for detecting unchanged display content.

The v1 JSON contains `version`, workspace `date` and `timezone`, `evaluated_at`, `next_event` (or `null`), bounded `statuses` and `tasks` arrays, resolved `scope` (or `null`), and `revision`. Event/task/status text is clipped for display, and source paths and line numbers are not included.

For a microcontroller or a display with no Japanese font, the optional image
endpoint returns a complete black-and-white PBM P4 frame:

```text
/api/display/v1/image.pbm?width=240&height=320&margin=8&lang=ja&show=clock,date,tasks&limit=5&horizon=7
```

Install the renderer only on servers that need it:

```sh
python -m pip install "lifetxt[web,display-image]"
# From a source checkout:
python -m pip install ".[web,display-image]"
```

`width` and `height` are required integers from 16 through 1024; the product
must not exceed 320,000 pixels (40,000 raster bytes). `margin` defaults to 8,
accepts 0–64, and is reduced for very small canvases so content still has room.
The aspect ratio selects portrait or landscape layout. `lang` is `en` or `ja`;
`show`, `title`, `limit`, `horizon`, `area`, and `saved_view` use the existing
display settings and read-scope rules. Long rows are clipped with an ellipsis;
the font size scales with the requested canvas, and a small canvas can omit
later rows or sections.

The response starts with `P4\n<width> <height>\n`, followed by one packed
raster row at a time. Bits are most-significant-first; 1 is black and 0 is
white. Each row is padded to a whole byte, so 240×320 has exactly 9,600 raster
bytes. The response has an ETag and `Cache-Control: private, no-cache`; send
`If-None-Match` on the next request to receive 304 when the visible image has
not changed. This is a full-frame endpoint; partial-region updates are not
included.

The renderer is a separate Pillow extra and includes Noto Sans JP and Noto Sans
Symbols2 font assets under their SIL Open Font License notices. If the extra is
not installed, the endpoint returns 503. It follows the server's existing
authentication boundary. Never put a bearer token in the URL. For a remote
connection, use HTTPS and verify the server certificate; do not embed the
server's shared `api.token` in firmware. Internet-facing device access remains
unsupported until device-scoped read-only credentials are available. For
example, pass the bearer token in the HTTP Authorization header from a private
LAN client:

```sh
curl -H "Authorization: Bearer $LIFETXT_API_TOKEN" \
  "https://lifetxt.example/api/display/v1/image.pbm?width=240&height=320&lang=ja" \
  --output display.pbm
```

The compact browser page is intended for devices whose installed browser can run a kiosk page. Raspberry Pi's current kiosk guidance specifies a Pi 3 or newer with at least 1 GB RAM for Chromium or Firefox; Raspberry Pi Zero 2 W has 512 MB and is not a supported browser target here. Its browser behavior has not been verified. The API can still serve a future non-browser display client.

### Desk: Next action, Today's flow, Free time

The Desk offers three optional widgets: `nextaction` (the top next action with one-tap start/complete), `todayflow` (read-only Daily Flow for today) and `freeband` (free intervals from the read-only `GET /api/freebusy`). All-day (date-only) events never reduce free time. Creating an event from a free slot now records a normal open `[ ]` status.
