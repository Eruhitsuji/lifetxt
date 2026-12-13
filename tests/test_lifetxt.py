import argparse
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError, URLError

from lifetxt.diagnostic_contract import diagnostics_to_output
from lifetxt.parser import parse_text
from lifetxt.csvio import items_from_csv_text, items_to_csv
from lifetxt.links import link_records
from lifetxt.serializer import item_to_line, items_from_jsonl_text, items_to_jsonl


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class LifeTxtParserTests(unittest.TestCase):
    def test_parse_repeated_details(self):
        text = (
            "[ ] T Create_Slides project:research "
            "tag:important tag:thesis tag:presentation\n"
        )
        items, diagnostics = parse_text(text)

        self.assertEqual([], [d for d in diagnostics if d.severity == "error"])
        self.assertEqual(1, len(items))
        self.assertEqual("Create_Slides", items[0].title)
        self.assertEqual(
            ["important", "thesis", "presentation"], items[0].details["tag"]
        )

    def test_quoted_values_round_trip(self):
        text = (
            '[ ] E "Research Meeting" loc:"Meeting Room A" note:"Use \\"life.txt\\""\n'
        )
        items, diagnostics = parse_text(text)

        self.assertEqual([], [d for d in diagnostics if d.severity == "error"])
        self.assertEqual(text.strip(), item_to_line(items[0]))

    def test_invalid_detail_reports_error(self):
        items, diagnostics = parse_text("[ ] T Write Report due:2026-06-12\n")

        self.assertEqual(1, len(items))
        self.assertTrue(any(d.code == "E010" for d in diagnostics))

    def test_line_continuation_joins_next_line(self):
        text = "[ ] T Write_Report \\\n  due:2026-06-12 project:research\n"

        items, diagnostics = parse_text(text)

        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        self.assertEqual(1, len(items))
        self.assertEqual(1, items[0].line)
        self.assertEqual(2, items[0].end_line)
        self.assertEqual(["2026-06-12"], items[0].details["due"])
        self.assertEqual(
            "[ ] T Write_Report due:2026-06-12 project:research",
            item_to_line(items[0]),
        )

    def test_line_continuation_strips_trailing_and_leading_whitespace(self):
        text = "[ ] T Review \\   \n    due:2026-06-12\n"

        items, diagnostics = parse_text(text)

        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        self.assertEqual(["2026-06-12"], items[0].details["due"])

    def test_line_continuation_at_eof_reports_error(self):
        _items, diagnostics = parse_text("[ ] T Broken \\")

        self.assertTrue(any(d.code == "E020" for d in diagnostics))

    def test_line_continuation_into_body_reports_error(self):
        _items, diagnostics = parse_text("[ ] T Broken \\\n| body\n")

        self.assertTrue(any(d.code == "E021" for d in diagnostics))

    def test_jsonl_round_trip(self):
        text = (
            "[ ] T Write_Report due:2026-06-12 tag:report tag:important\n"
            '[N] N Presentation_Memo note:"Use figures"\n'
        )
        items, diagnostics = parse_text(text)
        self.assertFalse(any(d.severity == "error" for d in diagnostics))

        jsonl = items_to_jsonl(items)
        decoded = items_from_jsonl_text(jsonl)

        self.assertEqual(
            [json.loads(line) for line in jsonl.splitlines()],
            [item.to_dict() for item in decoded],
        )

    def test_parse_status_item(self):
        text = (
            "[/] S Working from:2026-06-06T14:00 state:busy person:self\n"
            '[x] S "Sleeping" from:2026-06-05T01:00 '
            "to:2026-06-05T08:30 state:sleeping person:self\n"
        )
        items, diagnostics = parse_text(text)

        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        self.assertEqual(2, len(items))
        self.assertEqual("S", items[0].kind)
        self.assertEqual(["busy"], items[0].details["state"])
        self.assertEqual(["self"], items[0].details["person"])

    def test_status_item_requires_from_and_state(self):
        _items, diagnostics = parse_text("[/] S Working from:13:00\n")

        self.assertTrue(any(d.code == "E202" for d in diagnostics))
        self.assertTrue(any(d.code == "E203" for d in diagnostics))

    def test_status_item_recommends_status_by_to_presence(self):
        _items, diagnostics = parse_text(
            "[/] S Working from:2026-06-06T14:00 "
            "to:2026-06-06T16:00 state:busy\n"
            "[x] S Working from:2026-06-06T16:00 state:busy\n"
        )

        self.assertTrue(any(d.code == "W208" for d in diagnostics))
        self.assertTrue(any(d.code == "W209" for d in diagnostics))

    def test_parse_message_item(self):
        text = (
            '[ ] M "Review slides" sender:self recipient:alice '
            "notify_at:2026-06-06T09:00 channel:teams\n"
        )
        items, diagnostics = parse_text(text)

        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        self.assertEqual(1, len(items))
        self.assertEqual("M", items[0].kind)
        self.assertEqual(["self"], items[0].details["sender"])
        self.assertEqual(["alice"], items[0].details["recipient"])

    def test_message_item_requires_sender_and_recipient(self):
        _items, diagnostics = parse_text("[ ] M Ping notify_at:2026-06-06T09:00\n")

        self.assertTrue(any(d.code == "E205" for d in diagnostics))
        self.assertTrue(any(d.code == "E206" for d in diagnostics))

    def test_message_notification_period_warns_when_reversed(self):
        _items, diagnostics = parse_text(
            "[ ] M Ping sender:self recipient:alice "
            "notify_from:2026-06-06T17:00 notify_to:2026-06-06T09:00\n"
        )

        self.assertTrue(any(d.code == "W211" for d in diagnostics))

    def test_parse_journal_item_with_multiline_body(self):
        text = (
            '[N] J "Research day" on:2026-06-23 mood:good tag:lab\n'
            "| Read papers in the morning.\n"
            "|\n"
            "| Wrote parser tests in the afternoon.\n"
        )

        items, diagnostics = parse_text(text)

        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        self.assertEqual(1, len(items))
        self.assertEqual("J", items[0].kind)
        self.assertEqual("[N]", items[0].status)
        self.assertEqual(["good"], items[0].details["mood"])
        self.assertEqual(
            ["Read papers in the morning.\n\nWrote parser tests in the afternoon."],
            items[0].details["body"],
        )
        self.assertEqual(4, items[0].end_line)
        self.assertEqual(text.strip(), item_to_line(items[0]))

    def test_continuation_without_item_reports_error(self):
        _items, diagnostics = parse_text("| orphan body\n")

        self.assertTrue(any(d.code == "E019" for d in diagnostics))

    def test_csv_round_trip_preserves_details_and_body(self):
        text = (
            '[N] J "Research day" on:2026-06-23 tag:lab tag:parser\n'
            "| First line.\n"
            "| Second line.\n"
        )
        items, diagnostics = parse_text(text)
        self.assertFalse(any(d.severity == "error" for d in diagnostics))

        csv_text = items_to_csv(items)
        decoded = items_from_csv_text(csv_text)

        self.assertEqual(["lab", "parser"], decoded[0].details["tag"])
        self.assertEqual(["First line.\nSecond line."], decoded[0].details["body"])
        self.assertEqual(item_to_line(items[0]), item_to_line(decoded[0]))

    def test_safe_markdown_subset_renders_html_and_plain_text(self):
        from lifetxt.markdown import markdown_to_html, markdown_to_plain

        html = markdown_to_html(
            "# Heading\n\n"
            "See **bold**, *italic*, `code`, and [site](https://example.com).\n\n"
            "- one\n"
            "- two\n\n"
            "```html\n"
            "<script>alert(1)</script>\n"
            "```"
        )

        self.assertIn("<h1>Heading</h1>", html)
        self.assertIn("<strong>bold</strong>", html)
        self.assertIn("<em>italic</em>", html)
        self.assertIn("<code>code</code>", html)
        self.assertIn('href="https://example.com"', html)
        self.assertIn("<ul>", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertEqual(
            "Heading\nbold and site",
            markdown_to_plain("# Heading\n**bold** and [site](https://example.com)"),
        )

    def test_markdown_table_renders_html(self):
        from lifetxt.markdown import markdown_to_html, markdown_to_plain

        md = "| Name | Score |\n|------|-------|\n| Alice | 10 |\n| Bob | 20 |\n"
        result = markdown_to_html(md)

        self.assertIn("<table>", result)
        self.assertIn("<thead>", result)
        self.assertIn("<th>Name</th>", result)
        self.assertIn("<th>Score</th>", result)
        self.assertIn("<tbody>", result)
        self.assertIn("<td>Alice</td>", result)
        self.assertIn("<td>Bob</td>", result)
        self.assertNotIn("|---", result)

    def test_markdown_table_alignment(self):
        from lifetxt.markdown import markdown_to_html

        md = "| Left | Center | Right |\n|:-----|:------:|------:|\n| a | b | c |\n"
        result = markdown_to_html(md)

        self.assertIn('style="text-align:left"', result)
        self.assertIn('style="text-align:center"', result)
        self.assertIn('style="text-align:right"', result)

    def test_markdown_table_inline_formatting(self):
        from lifetxt.markdown import markdown_to_html

        md = "| Task | Status |\n|------|--------|\n| **Done** | `ok` |\n"
        result = markdown_to_html(md)

        self.assertIn("<strong>Done</strong>", result)
        self.assertIn("<code>ok</code>", result)

    def test_markdown_table_plain_text(self):
        from lifetxt.markdown import markdown_to_plain

        md = "| Name | Score |\n|------|-------|\n| Alice | 10 |\n| Bob | 200 |\n"
        result = markdown_to_plain(md)

        self.assertEqual(
            "| Name  | Score |\n"
            "| ----- | ----- |\n"
            "| Alice | 10    |\n"
            "| Bob   | 200   |",
            result,
        )

    def test_markdown_table_header_only_no_sep_renders_as_paragraphs(self):
        from lifetxt.markdown import markdown_to_html

        md = "| col1 | col2 |\n"
        result = markdown_to_html(md)

        self.assertNotIn("<table>", result)
        self.assertIn("<p>", result)

    def test_safe_markdown_rejects_unsafe_link_scheme(self):
        from lifetxt.markdown import markdown_to_html

        html = markdown_to_html("[bad](javascript:alert(1))")

        self.assertIn("bad", html)
        self.assertNotIn("href=", html)
        self.assertNotIn("javascript:", html)

    def test_markdown_cli_json_renders_body(self):
        stdout, stderr, code = run_cli(
            "markdown",
            "--format",
            "json",
            "--field",
            "body",
            input_text=('[N] J "Research day" on:2026-06-23\n| **Done**\n| - Parser\n'),
        )

        data = json.loads(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(1, len(data))
        self.assertEqual("body", data[0]["field"])
        self.assertIn("<strong>Done</strong>", data[0]["html"])
        self.assertIn("<li>Parser</li>", data[0]["html"])

    def test_markdown_cli_text_preserves_table_shape(self):
        stdout, stderr, code = run_cli(
            "markdown",
            "--format",
            "text",
            "--field",
            "body",
            input_text=(
                '[N] J "Table day"\n'
                "| | Name | Score |\n"
                "| |------|-------|\n"
                "| | Alice | 10 |\n"
                "| | Bob | 200 |\n"
            ),
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("| Name  | Score |", normalized)
        self.assertIn("| ----- | ----- |", normalized)
        self.assertIn("| Alice | 10    |", normalized)
        self.assertIn("| Bob   | 200   |", normalized)

    def test_webapp_markdown_css_includes_table_rules(self):
        from lifetxt import webapp

        self.assertIn(".markdown table", webapp.HTML_PAGE)
        self.assertIn("border-collapse: collapse", webapp.HTML_PAGE)

    def test_webapp_item_render_functions_are_not_self_overridden(self):
        from lifetxt import webapp

        self.assertEqual(1, webapp.HTML_PAGE.count("function renderItems("))
        self.assertEqual(1, webapp.HTML_PAGE.count("function selectItem("))
        self.assertNotIn("_origRenderItems", webapp.HTML_PAGE)
        self.assertNotIn("_origSelectItem", webapp.HTML_PAGE)

    def test_webapp_html_includes_graph_thread_parse_and_kiosk_hooks(self):
        from lifetxt import webapp

        self.assertIn('id="graph-panel"', webapp.HTML_PAGE)
        self.assertIn("function loadGraphPanel(", webapp.HTML_PAGE)
        self.assertIn('id="drawer-thread"', webapp.HTML_PAGE)
        self.assertIn('id="import-raw-preview"', webapp.HTML_PAGE)
        self.assertIn("function liveParseRawImport(", webapp.HTML_PAGE)
        self.assertIn("function replyToMessage(", webapp.HTML_PAGE)
        self.assertIn("function scrollDrawerDepsIntoView(", webapp.HTML_PAGE)
        self.assertIn("kiosk-changed", webapp.HTML_PAGE)
        self.assertIn("occurrence-badge", webapp.HTML_PAGE)
        self.assertIn("/api/items/parse", webapp.HTML_PAGE)
        self.assertIn("kiosk_cols", webapp.HTML_PAGE)
        self.assertIn("kiosk_filter", webapp.HTML_PAGE)
        self.assertIn('id="workspace"', webapp.HTML_PAGE)
        self.assertIn('id="workspace-tabs"', webapp.HTML_PAGE)
        self.assertNotIn('aria-label="Views" role="tablist"', webapp.HTML_PAGE)
        self.assertIn('class="workspace-tab"', webapp.HTML_PAGE)
        self.assertIn("function setupWorkspaceTabs(", webapp.HTML_PAGE)
        self.assertIn('btn.setAttribute("aria-current", "page")', webapp.HTML_PAGE)
        self.assertIn("Skip to content", webapp.HTML_PAGE)
        self.assertIn('id="view-guide"', webapp.HTML_PAGE)
        self.assertIn("const VIEW_META", webapp.HTML_PAGE)
        self.assertIn("function syncViewGuide(", webapp.HTML_PAGE)
        self.assertIn("function runViewGuideAction(", webapp.HTML_PAGE)
        self.assertIn("view-guide-actions", webapp.HTML_PAGE)
        self.assertIn("function switchViewWorkspace(", webapp.HTML_PAGE)
        self.assertIn("function switchWorkspace(", webapp.HTML_PAGE)
        self.assertIn("function toggleDisplayMode(", webapp.HTML_PAGE)
        self.assertIn('data-view="display"', webapp.HTML_PAGE)
        self.assertIn('id="display-exit-btn"', webapp.HTML_PAGE)
        self.assertIn('id="ui-help-tooltip"', webapp.HTML_PAGE)
        self.assertIn('class="help-target"', webapp.HTML_PAGE)
        self.assertIn('class="field-help"', webapp.HTML_PAGE)
        self.assertIn("function setupContextualHelp(", webapp.HTML_PAGE)
        self.assertIn("function positionUiHelpTooltip(", webapp.HTML_PAGE)
        self.assertIn('[data-theme="dark"] body.display-mode', webapp.HTML_PAGE)
        self.assertIn('data-workspace="new"', webapp.HTML_PAGE)
        self.assertIn('class="dashboard-section page"', webapp.HTML_PAGE)
        self.assertIn('class="focus-section page"', webapp.HTML_PAGE)
        self.assertIn("function loadDashboard(", webapp.HTML_PAGE)
        self.assertIn("function loadFocus(", webapp.HTML_PAGE)
        self.assertIn('class="review-section page"', webapp.HTML_PAGE)
        self.assertIn("function loadReview(", webapp.HTML_PAGE)
        self.assertIn("function setReviewRange(", webapp.HTML_PAGE)
        self.assertIn('id="review-range-bar"', webapp.HTML_PAGE)
        self.assertIn('id="review-kpis"', webapp.HTML_PAGE)
        self.assertIn("/api/review", webapp.HTML_PAGE)
        self.assertIn('id="focus-quick-title"', webapp.HTML_PAGE)
        self.assertIn("function focusQuickAdd(", webapp.HTML_PAGE)
        self.assertIn("Go to Review", webapp.HTML_PAGE)
        self.assertIn('data-view="review"', webapp.HTML_PAGE)
        self.assertIn('class="team-section page"', webapp.HTML_PAGE)
        self.assertIn('class="timeline-section page"', webapp.HTML_PAGE)
        self.assertIn('data-view="team"', webapp.HTML_PAGE)
        self.assertIn("function loadTeam(", webapp.HTML_PAGE)
        self.assertIn("function openPersonItems(", webapp.HTML_PAGE)
        self.assertIn("person-card-action", webapp.HTML_PAGE)
        self.assertIn("function loadTimeline(", webapp.HTML_PAGE)
        self.assertIn("function setTimelineRange(", webapp.HTML_PAGE)
        self.assertIn("function syncTimelineRange(", webapp.HTML_PAGE)
        self.assertIn("function _tlDisplayInfo(", webapp.HTML_PAGE)
        self.assertIn("function _tlComparable(", webapp.HTML_PAGE)
        self.assertIn("function _timelineEmptyState(", webapp.HTML_PAGE)
        self.assertIn('params.set("range", timelineRange)', webapp.HTML_PAGE)
        self.assertIn('window.addEventListener("popstate"', webapp.HTML_PAGE)
        self.assertIn("No dated records today", webapp.HTML_PAGE)
        self.assertIn(">ongoing</span>", webapp.HTML_PAGE)
        self.assertIn("function presenceCard(", webapp.HTML_PAGE)
        self.assertIn("function presenceClass(", webapp.HTML_PAGE)
        self.assertIn("presence-dot", webapp.HTML_PAGE)
        self.assertIn("function toggleStatusActive(", webapp.HTML_PAGE)
        self.assertIn('id="status-active-btn"', webapp.HTML_PAGE)
        self.assertIn('id="fullscreen-btn"', webapp.HTML_PAGE)
        self.assertIn("function toggleFullscreen(", webapp.HTML_PAGE)
        self.assertIn("fullscreenchange", webapp.HTML_PAGE)
        self.assertIn('data-dashboard-card="today"', webapp.HTML_PAGE)
        self.assertIn('id="review-project"', webapp.HTML_PAGE)
        self.assertIn('id="review-from"', webapp.HTML_PAGE)
        self.assertIn('id="review-to"', webapp.HTML_PAGE)
        self.assertIn("function setReviewCustom(", webapp.HTML_PAGE)
        self.assertIn("function copyReviewMarkdown(", webapp.HTML_PAGE)
        self.assertIn('id="undo-modal"', webapp.HTML_PAGE)
        self.assertIn("function openUndoHistoryModal(", webapp.HTML_PAGE)
        self.assertIn("Show undo history", webapp.HTML_PAGE)
        self.assertIn("Go to Team", webapp.HTML_PAGE)
        self.assertIn("Go to Timeline", webapp.HTML_PAGE)
        self.assertIn("tl-now-line", webapp.HTML_PAGE)
        self.assertIn('id="editor-modal"', webapp.HTML_PAGE)
        self.assertNotIn("saveCurrentViewPreset", webapp.HTML_PAGE)
        self.assertNotIn("loadCustomViewPresets", webapp.HTML_PAGE)
        self.assertNotIn("Save View", webapp.HTML_PAGE)
        self.assertIn("function trapModalFocus(", webapp.HTML_PAGE)
        self.assertIn("function fuzzyMatch(", webapp.HTML_PAGE)
        self.assertIn("Recently Opened", webapp.HTML_PAGE)
        self.assertIn('class="modal-backdrop detail-drawer"', webapp.HTML_PAGE)
        self.assertIn('class="detail-modal"', webapp.HTML_PAGE)
        self.assertIn('role="status"', webapp.HTML_PAGE)
        self.assertIn("function itemsEmptyStateMarkup(", webapp.HTML_PAGE)
        self.assertIn("empty-actions", webapp.HTML_PAGE)
        self.assertIn("const SHORTCUT_HELP_ROWS", webapp.HTML_PAGE)
        self.assertIn("function renderHelpModalShortcuts(", webapp.HTML_PAGE)
        self.assertIn("function installContextualHelpTargets(", webapp.HTML_PAGE)
        self.assertIn("const CONTROL_HELP", webapp.HTML_PAGE)
        self.assertIn("const VIEW_HELP", webapp.HTML_PAGE)
        self.assertIn("function _displayApply(", webapp.HTML_PAGE)
        self.assertIn("function syncTimelineNowTimer(", webapp.HTML_PAGE)
        self.assertIn("function _timelineQuietBanner(", webapp.HTML_PAGE)
        self.assertIn("tl-empty-suggestions", webapp.HTML_PAGE)
        self.assertIn("No upcoming records left today", webapp.HTML_PAGE)
        self.assertIn("Go to Calendar", webapp.HTML_PAGE)
        self.assertIn("Go to Kiosk mode", webapp.HTML_PAGE)

    def test_datetime_seconds_and_timezone_are_valid(self):
        text = (
            "[ ] E Call from:2026-06-06T09:00:30.25+09:00 "
            "to:2026-06-06T09:30:00.5+09:00\n"
            "[ ] R Alarm at:18:00:30.125+09:00\n"
        )

        _items, diagnostics = parse_text(text)

        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        self.assertFalse(any(d.code in ("W202", "W204") for d in diagnostics))

    def test_repeat_helpers_are_validated(self):
        _items, diagnostics = parse_text(
            "[ ] H Review repeat:weekdays interval:2 until:2026-06-30 count:5 at:09:00\n"
        )

        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        self.assertFalse(any(d.code in ("W203", "W205", "W219") for d in diagnostics))

    def test_supported_rrule_subset_has_no_warning(self):
        _items, diagnostics = parse_text(
            "[ ] E Training repeat:RRULE:FREQ=WEEKLY;BYDAY=MO,WE;COUNT=3 "
            "from:2026-06-01T09:00 to:2026-06-01T10:00\n"
        )

        self.assertFalse(any(d.code == "W223" for d in diagnostics))

    def test_unsupported_rrule_features_warn_w223(self):
        _items, diagnostics = parse_text(
            "[ ] H Hourly repeat:RRULE:FREQ=HOURLY at:09:00\n"
            "[ ] H SetPos repeat:RRULE:FREQ=MONTHLY;BYSETPOS=1 at:09:00\n"
            "[ ] H WeeklyPos repeat:RRULE:FREQ=WEEKLY;BYDAY=2MO at:09:00\n"
            "[ ] H BadCount repeat:RRULE:FREQ=DAILY;COUNT=zero at:09:00\n"
        )

        warnings = [d for d in diagnostics if d.code == "W223"]
        self.assertGreaterEqual(len(warnings), 4)
        messages = "\n".join(d.message for d in warnings)
        self.assertIn("FREQ=HOURLY", messages)
        self.assertIn("BYSETPOS", messages)
        # Weekly positions are rejected rather than interpreted as every Monday.
        self.assertIn("not supported for FREQ=WEEKLY", messages)
        self.assertIn("COUNT", messages)

    def test_expandable_rrule_features_do_not_warn(self):
        # These all warned as "stored but not expanded" long after the shared
        # engine learned to expand them, which trained users to ignore W223.
        _items, diagnostics = parse_text(
            "[ ] H Positional repeat:RRULE:FREQ=MONTHLY;BYDAY=1MO at:09:00\n"
            "[ ] H MonthFilter repeat:RRULE:FREQ=WEEKLY;BYMONTH=6 at:09:00\n"
            "[ ] H MonthDay repeat:RRULE:FREQ=MONTHLY;BYMONTHDAY=-1 at:09:00\n"
            "[ ] H WeekStart repeat:RRULE:FREQ=WEEKLY;INTERVAL=2;BYDAY=SU;WKST=SU at:09:00\n"
        )

        self.assertEqual([], [d.message for d in diagnostics if d.code == "W223"])

    def test_check_cli_rrule_warning_is_recurrence_category(self):
        stdout, stderr, code = run_cli(
            "check",
            "--category",
            "recurrence",
            input_text="[ ] H Hourly repeat:RRULE:FREQ=HOURLY at:09:00\n",
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("W223", stdout)
        self.assertIn("FREQ=HOURLY", stdout)

    def test_id_style_warning(self):
        _items, diagnostics = parse_text('[ ] T Bad_ID id:"bad id"\n')

        self.assertTrue(any(d.code == "W214" for d in diagnostics))

    def test_normalize_duration_returns_compact_form(self):
        from lifetxt.timeutil import normalize_duration

        self.assertEqual("1h30m", normalize_duration("90m"))
        self.assertEqual("1h", normalize_duration("60m"))
        self.assertEqual("2h", normalize_duration("120m"))
        self.assertEqual("25m", normalize_duration("25m"))
        self.assertEqual("1h30m", normalize_duration("1h30m"))
        self.assertEqual("1h", normalize_duration("1h00m"))
        self.assertEqual("1h30m", normalize_duration("90"))
        self.assertEqual("1.5h", normalize_duration("1.5h"))

    def test_duration_canonical_form_no_warning(self):
        _items, diagnostics = parse_text("[ ] T Review est:1h30m elapsed:25m\n")

        self.assertFalse(any(d.code == "W222" for d in diagnostics))

    def test_duration_non_canonical_warns_w222(self):
        _items, diagnostics = parse_text("[ ] T Review est:90m elapsed:120m\n")

        w222 = [d for d in diagnostics if d.code == "W222"]
        codes_keys = [d.message.split(":")[0] for d in w222]
        self.assertIn("est", codes_keys)
        self.assertIn("elapsed", codes_keys)

    def test_duration_unrecognized_format_no_warning(self):
        _items, diagnostics = parse_text("[ ] T Review est:1.5h\n")

        self.assertFalse(any(d.code == "W222" for d in diagnostics))
        self.assertTrue(any(d.code == "W226" for d in diagnostics))

    def test_parse_elapsed_rejects_unknown_units(self):
        from lifetxt.timeutil import parse_elapsed

        with self.assertRaises(ValueError):
            parse_elapsed("1d")
        with self.assertRaises(ValueError):
            parse_elapsed("90x")

    def test_reference_diagnostics_and_link_records(self):
        text = (
            "[ ] T Root id:task_root\n"
            "[ ] T Child id:task_child parent:task_root ref:task_root related:missing_note\n"
            "[ ] T Self id:task_self ref:task_self\n"
        )

        items, diagnostics = parse_text(text)
        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        self.assertTrue(any(d.code == "W215" and d.line == 2 for d in diagnostics))
        self.assertTrue(any(d.code == "W216" and d.line == 3 for d in diagnostics))

        records = link_records(items)
        compact = [
            (
                record["relation"],
                record["source_id"],
                record["target_id"],
                record["status"],
            )
            for record in records
        ]
        self.assertIn(("parent", "task_child", "task_root", "ok"), compact)
        self.assertIn(("ref", "task_child", "task_root", "ok"), compact)
        self.assertIn(("related", "task_child", "missing_note", "missing"), compact)
        self.assertIn(("ref", "task_self", "task_self", "self"), compact)

    def test_completed_item_warns_when_dependency_is_still_open(self):
        text = (
            "[ ] T Prerequisite id:task_setup\n"
            "[x] T Finished_Work id:task_finish depends_on:task_setup\n"
        )

        _items, diagnostics = parse_text(text)

        warnings = [d for d in diagnostics if d.code == "W224"]
        self.assertEqual(1, len(warnings))
        self.assertEqual(2, warnings[0].line)

    def test_completed_item_has_no_dependency_warning_when_dependency_is_done(self):
        text = (
            "[x] T Prerequisite id:task_setup\n"
            "[x] T Finished_Work id:task_finish depends_on:task_setup\n"
        )

        _items, diagnostics = parse_text(text)

        self.assertFalse(any(d.code == "W224" for d in diagnostics))

    def test_indented_items_infer_parent_from_nearest_id(self):
        text = (
            "[ ] T Project id:task_project\n"
            "  [ ] T Outline id:task_outline\n"
            "    [N] N Outline_Note\n"
            "[ ] T Other id:task_other\n"
            "  [ ] T Explicit parent:task_project\n"
        )

        items, diagnostics = parse_text(text)

        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        self.assertEqual(["task_project"], items[1].details["parent"])
        self.assertEqual(["task_outline"], items[2].details["parent"])
        self.assertEqual(["task_project"], items[4].details["parent"])
        self.assertEqual(2, items[1].indent)
        self.assertEqual(4, items[2].indent)
        self.assertEqual(4, items[2].to_dict()["indent"])

    def test_indented_item_warns_when_parent_has_no_id(self):
        _items, diagnostics = parse_text("[ ] T Parent_Without_ID\n  [ ] T Child\n")

        self.assertTrue(any(d.code == "W221" for d in diagnostics))

    def test_indented_body_continuation_round_trip(self):
        text = (
            "[ ] T Project id:task_project\n"
            "  [N] N Child_Note\n"
            "  | First line.\n"
            "  | Second line.\n"
        )

        items, diagnostics = parse_text(text)

        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        self.assertEqual(["task_project"], items[1].details["parent"])
        self.assertEqual(["First line.\nSecond line."], items[1].details["body"])
        self.assertIn("  | First line.", item_to_line(items[1]))

    def test_parent_cycle_reports_warning(self):
        _items, diagnostics = parse_text(
            "[ ] T First id:a parent:b\n[ ] T Second id:b parent:a\n"
        )

        self.assertTrue(any(d.code == "W217" for d in diagnostics))

    def test_auto_id_generation_avoids_existing_ids(self):
        from lifetxt.ids import ensure_item_id

        items, diagnostics = parse_text("[ ] M Ping sender:self recipient:alice\n")
        self.assertFalse(any(d.severity == "error" for d in diagnostics))

        existing = {"msg_20260621120000", "msg_20260621120000_2"}
        assigned = ensure_item_id(
            items[0],
            existing_ids=existing,
            prefix="msg",
            now=datetime(2026, 6, 21, 12, 0),
        )

        self.assertEqual("msg_20260621120000_3", assigned)
        self.assertEqual(["msg_20260621120000_3"], items[0].details["id"])
        self.assertIn("msg_20260621120000_3", existing)

    def test_duplicate_id_reports_warning(self):
        _items, diagnostics = parse_text(
            "[ ] T First id:task_001\n[ ] T Second id:task_001\n"
        )

        duplicate_warnings = [d for d in diagnostics if d.code == "W213"]
        self.assertEqual(1, len(duplicate_warnings))
        self.assertEqual(2, duplicate_warnings[0].line)
        self.assertIn("Duplicate id:task_001", duplicate_warnings[0].message)

    def test_people_keys_are_known_for_matching_types(self):
        _items, diagnostics = parse_text(
            "[ ] T Write_Report due:2026-06-12 assignee:alice owner:bob\n"
            "[ ] E Seminar from:2026-06-08T13:00 "
            "to:2026-06-08T14:00 attendee:alice owner:bob\n"
            "[ ] D Form due:2026-06-20 owner:alice assignee:bob\n"
        )

        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        self.assertFalse(any(d.code == "W106" for d in diagnostics))

    def test_type_recommended_keys_are_short_first_choice_lists(self):
        from lifetxt.model import KNOWN_KEYS, RECOMMENDED_KEYS_BY_TYPE

        self.assertEqual(
            (
                "do",
                "due",
                "priority",
                "importance",
                "progress",
                "assignee",
                "owner",
                "project",
                "tag",
                "id",
            ),
            RECOMMENDED_KEYS_BY_TYPE["T"],
        )
        self.assertLessEqual(
            max(len(keys) for keys in RECOMMENDED_KEYS_BY_TYPE.values()), 10
        )
        self.assertIn("depends_on", KNOWN_KEYS)
        self.assertNotIn("depends_on", RECOMMENDED_KEYS_BY_TYPE["T"])

        _items, diagnostics = parse_text(
            "[ ] T Write_Report depends_on:t0 body:details\n"
        )

        self.assertFalse(any(d.code == "W106" for d in diagnostics))

    def test_tab_only_blank_line_reports_blank_warning(self):
        items, diagnostics = parse_text("\t\n")

        self.assertEqual([], items)
        self.assertTrue(any(d.code == "W001" for d in diagnostics))
        self.assertFalse(any(d.severity == "error" for d in diagnostics))


class LifeTxtStatusCliTests(unittest.TestCase):
    def test_status_cli_outputs_latest_status_for_each_person(self):
        text = (
            "[/] S Working from:2026-06-06T14:00 state:busy person:alice\n"
            "[/] S Focus from:2026-06-06T16:00 state:focus person:alice service:teams\n"
            "[x] S Sleeping from:2026-06-05T01:00 "
            "to:2026-06-05T08:30 state:sleeping person:bob\n"
            "[/] S Away from:2026-06-06T15:30 state:away\n"
        )

        stdout, stderr, code = run_cli("status", input_text=text)

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("| person | state", normalized)
        self.assertIn("| alice  | focus", normalized)
        self.assertIn("2026-06-06T16:00", normalized)
        self.assertNotIn("2026-06-06T14:00", normalized)
        self.assertIn("| bob    | sleeping", normalized)
        self.assertIn("| self   | away", normalized)

    def test_status_cli_json_output(self):
        text = (
            "[/] S Working from:2026-06-06T14:00 state:busy person:alice\n"
            "[/] S Focus from:2026-06-06T16:00 state:focus person:alice service:teams\n"
            "[/] S Away from:2026-06-06T15:30 state:away\n"
        )

        stdout, stderr, code = run_cli("status", "--format", "json", input_text=text)

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        self.assertEqual(["alice", "self"], [entry["person"] for entry in data])
        self.assertEqual("focus", data[0]["state"])
        self.assertEqual("teams", data[0]["service"])
        self.assertTrue(data[0]["active"])
        self.assertEqual("self", data[1]["person"])
        self.assertEqual("away", data[1]["state"])

    def test_status_cli_filters_by_person(self):
        text = (
            "[/] S Working from:2026-06-06T14:00 state:busy person:alice\n"
            "[/] S Away from:2026-06-06T15:30 state:away\n"
        )

        stdout, stderr, code = run_cli("status", "--person", "self", input_text=text)

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertNotIn("alice", normalized)
        self.assertIn("self", normalized)
        self.assertIn("away", normalized)

    def test_status_cli_active_only_ignores_finished_latest_log(self):
        text = (
            "[/] S Working from:2026-06-07T09:00 state:working person:self\n"
            "[x] S Meeting from:2026-06-07T10:00 "
            "to:2026-06-07T11:00 state:meeting person:self\n"
        )

        stdout, stderr, code = run_cli("status", "--active", input_text=text)

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("working", normalized)
        self.assertNotIn("meeting", normalized)


class AgendaRecordSourceTests(unittest.TestCase):
    def test_agenda_records_carry_the_source_file_when_the_item_has_one(self):
        from lifetxt.agenda import agenda_records, parse_agenda_range
        from lifetxt.parser import parse_text

        items, _diagnostics = parse_text("[ ] D Form due:2026-06-06T17:00\n")
        for item in items:
            item.source = "work.life.txt"
        start, end = parse_agenda_range(around_text="2026-06-06", window_text="1d")

        records = agenda_records(items, start, end)

        self.assertTrue(records)
        self.assertEqual("work.life.txt", records[0]["source"])

    def test_agenda_records_omit_source_when_the_item_has_none(self):
        from lifetxt.agenda import agenda_records, parse_agenda_range
        from lifetxt.parser import parse_text

        items, _diagnostics = parse_text("[ ] D Form due:2026-06-06T17:00\n")
        start, end = parse_agenda_range(around_text="2026-06-06", window_text="1d")

        records = agenda_records(items, start, end)

        self.assertTrue(records)
        self.assertNotIn("source", records[0])


class LifeTxtAgendaCliTests(unittest.TestCase):
    def test_agenda_cli_outputs_items_in_datetime_range(self):
        text = (
            "[ ] E Seminar from:2026-06-06T13:00 to:2026-06-06T14:30\n"
            "[ ] D Form due:2026-06-06T17:00\n"
            "[ ] T Future due:2026-06-07\n"
            "[/] S Working from:2026-06-06T12:00 state:busy person:self\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06T13:30",
            "--to",
            "2026-06-06T18:00",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("| when", normalized)
        self.assertIn("Seminar", normalized)
        self.assertIn("Form", normalized)
        self.assertIn("Working", normalized)
        self.assertNotIn("Future", normalized)

    def test_agenda_cli_after_before_are_range_aliases(self):
        text = (
            "[ ] E Seminar from:2026-06-06T13:00 to:2026-06-06T14:30\n"
            "[ ] T Future due:2026-06-07\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--after",
            "2026-06-06",
            "--before",
            "2026-06-06",
            "--format",
            "life",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        normalized = normalize_newlines(stdout)
        self.assertIn("Seminar", normalized)
        self.assertNotIn("Future", normalized)

    def test_agenda_date_only_end_is_half_open(self):
        text = (
            "[ ] R Late notify_at:2026-06-06T23:59:59.5\n"
            "[ ] R Boundary notify_at:2026-06-07T00:00:00\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06",
            "--to",
            "2026-06-06",
            "--format",
            "life",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Late", normalized)
        self.assertNotIn("Boundary", normalized)

    def test_agenda_cli_around_window(self):
        text = "[ ] R Break at:2026-06-06T14:15\n[ ] T Morning due:2026-06-06T10:00\n"

        stdout, stderr, code = run_cli(
            "agenda",
            "--around",
            "2026-06-06T14:00",
            "--window",
            "30m",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Break", normalized)
        self.assertNotIn("Morning", normalized)

    def test_agenda_cli_message_notification_time(self):
        text = (
            "[ ] M Ping sender:self recipient:alice notify_at:2026-06-06T14:15\n"
            "[ ] M Later sender:self recipient:bob notify_at:2026-06-07T14:15\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--around",
            "2026-06-06T14:00",
            "--window",
            "30m",
            "--recipient",
            "alice",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Ping", normalized)
        self.assertNotIn("Later", normalized)

    def test_agenda_cli_json_output(self):
        text = (
            "[ ] E Seminar from:2026-06-06T13:00 to:2026-06-06T14:30\n"
            "[ ] D Form due:2026-06-06T17:00\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06",
            "--to",
            "2026-06-06",
            "--format",
            "json",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        self.assertEqual(["Seminar", "Form"], [entry["title"] for entry in data])
        self.assertEqual("from/to", data[0]["key"])
        self.assertEqual("due", data[1]["key"])

    def test_agenda_cli_marks_blocked_items_in_json_and_text(self):
        text = (
            "[ ] T Setup id:task_setup\n"
            "[ ] T Report id:task_report due:2026-06-06 depends_on:task_setup\n"
            "[ ] T Review id:task_review due:2026-06-06\n"
            "[ ] T Gate id:task_gate blocks:task_review\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06",
            "--to",
            "2026-06-06",
            "--format",
            "json",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        by_title = {entry["title"]: entry for entry in data}
        self.assertTrue(by_title["Report"]["blocked"])
        self.assertEqual("task_setup", by_title["Report"]["blocked_by"][0]["id"])
        self.assertEqual("depends_on", by_title["Report"]["blocked_by"][0]["relation"])
        self.assertTrue(by_title["Review"]["blocked"])
        self.assertEqual("task_gate", by_title["Review"]["blocked_by"][0]["id"])
        self.assertEqual("blocks", by_title["Review"]["blocked_by"][0]["relation"])

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06",
            "--to",
            "2026-06-06",
            input_text=text,
        )
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        normalized = normalize_newlines(stdout)
        self.assertIn("blocked", normalized.splitlines()[0])
        self.assertIn("yes", normalized)

    def test_agenda_cli_time_only_at_matches_range_day(self):
        text = "[ ] H Practice repeat:daily at:18:00\n"

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06T17:30",
            "--to",
            "2026-06-06T18:30",
            "--format",
            "life",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(text, normalize_newlines(stdout))

    def test_agenda_cli_repeats_weekly_with_interval_and_until(self):
        text = (
            "[ ] H Review repeat:weekly interval:2 on:2026-06-01 "
            "until:2026-06-30 count:3\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-15",
            "--to",
            "2026-06-15",
            "--format",
            "json",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        self.assertEqual(["Review"], [entry["title"] for entry in data])
        self.assertEqual("repeat:on", data[0]["key"])
        self.assertEqual("2026-06-15T00:00..2026-06-15T23:59:59", data[0]["when"])

    def test_agenda_cli_repeats_weekdays_with_count(self):
        text = "[ ] H Standup repeat:weekdays on:2026-06-05 count:2 at:09:00\n"

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-08T08:30",
            "--to",
            "2026-06-08T09:30",
            "--format",
            "life",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(text, normalize_newlines(stdout))

    def test_agenda_cli_expands_rrule_weekly_byday(self):
        text = (
            "[ ] E Training repeat:RRULE:FREQ=WEEKLY;BYDAY=MO,WE;COUNT=3 "
            "from:2026-06-01T09:00 to:2026-06-01T10:00\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-03",
            "--to",
            "2026-06-03",
            "--format",
            "json",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        self.assertEqual(["Training"], [entry["title"] for entry in data])
        self.assertEqual("2026-06-03T09:00..2026-06-03T10:00", data[0]["when"])
        self.assertEqual("repeat:from/to", data[0]["key"])
        self.assertEqual(
            "RRULE:FREQ=WEEKLY;BYDAY=MO,WE;COUNT=3", data[0]["matches"][0]["repeat"]
        )
        self.assertEqual(2, data[0]["matches"][0]["occurrence_index"])

    def test_agenda_cli_rrule_count_limits_later_occurrences(self):
        text = (
            "[ ] E Training repeat:RRULE:FREQ=WEEKLY;BYDAY=MO,WE;COUNT=3 "
            "from:2026-06-01T09:00 to:2026-06-01T10:00\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-10",
            "--to",
            "2026-06-10",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("No agenda items found.", normalize_newlines(stdout))

    def test_agenda_life_output_preserves_original_line(self):
        text = '[ ] R "Break" at:2026-06-06T14:15\n'

        stdout, stderr, code = run_cli(
            "agenda",
            "--around",
            "2026-06-06T14:00",
            "--window",
            "30m",
            "--format",
            "life",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(text, normalize_newlines(stdout))

    def test_agenda_cli_open_filter(self):
        text = (
            "[ ] T Open_Task due:2026-06-06 project:work\n"
            "[/] T Doing_Task due:2026-06-06 project:work\n"
            "[x] T Done_Task due:2026-06-06 done:2026-06-06 project:work\n"
            "[-] E Canceled_Event from:2026-06-06T13:00 "
            "to:2026-06-06T14:00 reason:canceled\n"
            "[N] N Dated_Note due:2026-06-06 project:work\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06",
            "--to",
            "2026-06-06",
            "--open",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Open_Task", normalized)
        self.assertIn("Doing_Task", normalized)
        self.assertNotIn("Done_Task", normalized)
        self.assertNotIn("Canceled_Event", normalized)
        self.assertNotIn("Dated_Note", normalized)

    def test_agenda_cli_status_type_and_project_filters(self):
        text = (
            "[ ] T Research_Task due:2026-06-06 project:research\n"
            "[ ] T Life_Task due:2026-06-06 project:life\n"
            "[ ] E Research_Event from:2026-06-06T13:00 "
            "to:2026-06-06T14:00 project:research\n"
            "[x] T Done_Research due:2026-06-06 done:2026-06-06 project:research\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06",
            "--to",
            "2026-06-06",
            "--status",
            "todo",
            "--type",
            "task",
            "--project",
            "research",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Research_Task", normalized)
        self.assertNotIn("Life_Task", normalized)
        self.assertNotIn("Research_Event", normalized)
        self.assertNotIn("Done_Research", normalized)

    def test_agenda_cli_detail_person_and_text_filters(self):
        text = (
            "[ ] T Create_Slides due:2026-06-06 tag:urgent project:research\n"
            "[ ] T Buy_Milk due:2026-06-06 tag:urgent project:life\n"
            "[/] S Alice_Focus from:2026-06-06T13:00 state:focus person:alice\n"
            "[/] S Bob_Focus from:2026-06-06T13:00 state:focus person:bob\n"
            "[/] S Self_Away from:2026-06-06T14:00 state:away\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06",
            "--to",
            "2026-06-06",
            "--detail",
            "tag=urgent",
            "--text",
            "slides",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Create_Slides", normalized)
        self.assertNotIn("Buy_Milk", normalized)

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06",
            "--to",
            "2026-06-06",
            "--person",
            "alice",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Alice_Focus", normalized)
        self.assertNotIn("Bob_Focus", normalized)
        self.assertNotIn("Self_Away", normalized)

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06",
            "--to",
            "2026-06-06",
            "--person",
            "self",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Self_Away", normalized)
        self.assertNotIn("Alice_Focus", normalized)

    def test_agenda_cli_people_filters(self):
        text = (
            "[ ] T Alice_Task due:2026-06-06 assignee:alice\n"
            "[ ] T Bob_Task due:2026-06-06 assignee:bob\n"
            "[ ] E Alice_Event from:2026-06-06T13:00 "
            "to:2026-06-06T14:00 attendee:alice\n"
            "[ ] D Owned_Deadline due:2026-06-06 owner:alice\n"
        )

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06",
            "--to",
            "2026-06-06",
            "--assignee",
            "alice",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Alice_Task", normalized)
        self.assertNotIn("Bob_Task", normalized)
        self.assertNotIn("Alice_Event", normalized)

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06",
            "--to",
            "2026-06-06",
            "--attendee",
            "alice",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Alice_Event", normalized)
        self.assertNotIn("Alice_Task", normalized)

        stdout, stderr, code = run_cli(
            "agenda",
            "--from",
            "2026-06-06",
            "--to",
            "2026-06-06",
            "--owner",
            "alice",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Owned_Deadline", normalized)
        self.assertNotIn("Alice_Task", normalized)

    def test_agenda_cli_output_file(self):
        text = (
            "[ ] E Seminar from:2026-06-06T13:00 to:2026-06-06T14:30\n"
            "[ ] D Form due:2026-06-07\n"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "life.txt")
            output_path = os.path.join(temp_dir, "agenda.life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)

            stdout, stderr, code = run_cli(
                "agenda",
                input_path,
                "--from",
                "2026-06-06",
                "--to",
                "2026-06-06",
                "--format",
                "life",
                "-o",
                output_path,
            )

            self.assertEqual("", stdout)
            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            with open(output_path, "r", encoding="utf-8") as handle:
                self.assertEqual(
                    "[ ] E Seminar from:2026-06-06T13:00 to:2026-06-06T14:30\n",
                    handle.read(),
                )

    def test_agenda_cli_week_window(self):
        text = "[ ] D Soon due:2026-06-12\n[ ] D Later due:2026-06-15\n"

        stdout, stderr, code = run_cli(
            "agenda",
            "--around",
            "2026-06-07T00:00",
            "--window",
            "1w",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Soon", normalized)
        self.assertNotIn("Later", normalized)


class LifeTxtFilterCliTests(unittest.TestCase):
    def test_filter_cli_writes_open_tasks_to_life_file(self):
        text = (
            "[ ] T Open_Task due:2026-06-08 project:work\n"
            "[x] T Done_Task due:2026-06-08 done:2026-06-08 project:work\n"
            "[ ] E Meeting from:2026-06-08T10:00 to:2026-06-08T11:00\n"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "life.txt")
            output_path = os.path.join(temp_dir, "open_tasks.life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)

            stdout, stderr, code = run_cli(
                "filter",
                input_path,
                "--open",
                "--type",
                "task",
                "-o",
                output_path,
            )

            self.assertEqual("", stdout)
            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            with open(output_path, "r", encoding="utf-8") as handle:
                self.assertEqual(
                    "[ ] T Open_Task due:2026-06-08 project:work\n",
                    handle.read(),
                )

    def test_filter_cli_future_and_person_filters(self):
        text = (
            "[ ] E Past from:2026-06-05T10:00 to:2026-06-05T11:00\n"
            "[ ] E Future from:2026-06-08T10:00 to:2026-06-08T11:00\n"
            "[/] S Self_Away from:2026-06-06T15:30 state:away\n"
            "[/] S Alice_Focus from:2026-06-06T16:00 state:focus person:alice\n"
        )

        stdout, stderr, code = run_cli(
            "filter",
            "--type",
            "event",
            "--after",
            "2026-06-07",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Future", normalized)
        self.assertNotIn("Past", normalized)
        self.assertNotIn("Self_Away", normalized)

        stdout, stderr, code = run_cli(
            "filter",
            "--type",
            "status",
            "--person",
            "self",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Self_Away", normalized)
        self.assertNotIn("Alice_Focus", normalized)

    def test_filter_life_output_preserves_original_line_unless_canonical(self):
        text = (
            '[ ] T "Open_Task" due:2026-06-08 project:research\n'
            '[x] T "Done_Task" due:2026-06-08 done:2026-06-08\n'
        )

        stdout, stderr, code = run_cli(
            "filter",
            "--open",
            "--type",
            "task",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            '[ ] T "Open_Task" due:2026-06-08 project:research\n',
            normalize_newlines(stdout),
        )

        stdout, stderr, code = run_cli(
            "filter",
            "--open",
            "--type",
            "task",
            "--canonical",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            "[ ] T Open_Task due:2026-06-08 project:research\n",
            normalize_newlines(stdout),
        )

    def test_filter_canonical_outputs_explicit_parent_without_indent(self):
        text = "[ ] T Project id:proj_research\n  [ ] T Literature_Review id:task_lit\n"

        stdout, stderr, code = run_cli("filter", input_text=text)

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(text, normalize_newlines(stdout))

        stdout, stderr, code = run_cli("filter", "--canonical", input_text=text)

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            "[ ] T Project id:proj_research\n"
            "[ ] T Literature_Review id:task_lit parent:proj_research\n",
            normalize_newlines(stdout),
        )

    def test_filter_one_sided_time_filter_ignores_floating_at(self):
        text = (
            "[ ] H Daily repeat:daily at:18:00\n"
            "[ ] D Past due:2026-06-06\n"
            "[ ] D Future due:2026-06-08\n"
        )

        stdout, stderr, code = run_cli(
            "filter",
            "--before",
            "2026-06-07",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Past", normalized)
        self.assertNotIn("Daily", normalized)
        self.assertNotIn("Future", normalized)

    def test_filter_time_range_expands_rrule_daily_byday_until(self):
        text = (
            "[ ] H Workday_Checkin repeat:RRULE:FREQ=DAILY;BYDAY=MO,TU,WE,TH,FR;UNTIL=20260610 "
            "at:09:00\n"
        )

        stdout, stderr, code = run_cli(
            "filter",
            "--after",
            "2026-06-08",
            "--before",
            "2026-06-08",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(text, normalize_newlines(stdout))

        stdout, stderr, code = run_cli(
            "filter",
            "--after",
            "2026-06-13",
            "--before",
            "2026-06-13",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual("", normalize_newlines(stdout))

    def test_filter_cli_people_filters(self):
        text = (
            "[ ] T Alice_Task due:2026-06-08 assignee:alice owner:team_a\n"
            "[ ] T Bob_Task due:2026-06-08 assignee:bob owner:team_b\n"
            "[ ] E Review from:2026-06-08T10:00 to:2026-06-08T11:00 attendee:alice\n"
        )

        stdout, stderr, code = run_cli(
            "filter",
            "--assignee",
            "alice",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Alice_Task", normalized)
        self.assertNotIn("Bob_Task", normalized)
        self.assertNotIn("Review", normalized)

        stdout, stderr, code = run_cli(
            "to-json",
            "--owner",
            "team_b",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        self.assertEqual(["Bob_Task"], [entry["title"] for entry in data])

        stdout, stderr, code = run_cli(
            "filter",
            "--attendee",
            "alice",
            input_text=text,
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Review", normalized)
        self.assertNotIn("Alice_Task", normalized)

    def test_filter_user_team_and_tag_modes_with_config(self):
        text = (
            "[ ] T Alice_Task due:2026-06-08 assignee:alice tag:urgent tag:review\n"
            "[ ] T Bob_Task due:2026-06-08 assignee:bob tag:urgent\n"
            "[ ] T Team_Direct due:2026-06-08 team:research tag:deep\n"
            "[ ] T Hidden due:2026-06-08 assignee:carol tag:archive\n"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = os.path.join(temp_dir, "lifetxt.json")
            with open(config_path, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(
                    {
                        "users": {"alice": {"aliases": ["a"]}},
                        "teams": {"research": {"members": ["alice"]}},
                        "tags": {
                            "aliases": {"review": ["code-review"]},
                            "groups": {"review_pack": ["urgent", "review"]},
                        },
                    },
                    handle,
                )

            stdout, stderr, code = run_cli(
                "--config",
                config_path,
                "filter",
                "--user",
                "a",
                input_text=text,
            )

            normalized = normalize_newlines(stdout)
            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("Alice_Task", normalized)
            self.assertNotIn("Bob_Task", normalized)

            stdout, stderr, code = run_cli(
                "--config",
                config_path,
                "filter",
                "--team",
                "research",
                input_text=text,
            )

            normalized = normalize_newlines(stdout)
            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("Alice_Task", normalized)
            self.assertIn("Team_Direct", normalized)
            self.assertNotIn("Bob_Task", normalized)

            stdout, stderr, code = run_cli(
                "--config",
                config_path,
                "filter",
                "--tag",
                "code-review",
                input_text=text,
            )

            normalized = normalize_newlines(stdout)
            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("Alice_Task", normalized)
            self.assertNotIn("Bob_Task", normalized)

            stdout, stderr, code = run_cli(
                "filter",
                "--tag-all",
                "urgent,review",
                "--exclude-tag",
                "archive",
                input_text=text,
            )

            normalized = normalize_newlines(stdout)
            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("Alice_Task", normalized)
            self.assertNotIn("Bob_Task", normalized)
            self.assertNotIn("Hidden", normalized)

    def test_to_json_and_to_jsonl_filters(self):
        text = (
            "[ ] T Open_Task due:2026-06-08 project:research\n"
            "[x] T Done_Task due:2026-06-08 done:2026-06-08 project:research\n"
            "[ ] T Other_Task due:2026-06-08 project:life\n"
        )

        stdout, stderr, code = run_cli(
            "to-json",
            "--open",
            "--type",
            "task",
            "--project",
            "research",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        self.assertEqual(["Open_Task"], [entry["title"] for entry in data])

        stdout, stderr, code = run_cli(
            "to-jsonl",
            "--project",
            "life",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        rows = [json.loads(line) for line in stdout.splitlines()]
        self.assertEqual(["Other_Task"], [entry["title"] for entry in rows])

    def test_to_csv_and_from_csv_round_trip_with_filters(self):
        text = (
            "[ ] T Open_Task due:2026-06-08 project:research tag:a tag:b\n"
            "[x] T Done_Task due:2026-06-08 done:2026-06-08 project:research\n"
            '[N] J "Research day" on:2026-06-08 project:research mood:good\n'
            "| First line.\n"
            "| Second line.\n"
        )

        stdout, stderr, code = run_cli(
            "to-csv",
            "--type",
            "journal",
            "--project",
            "research",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("status,type,title", stdout.splitlines()[0])
        self.assertIn("Research day", stdout)
        self.assertNotIn("Open_Task", stdout)

        life_stdout, stderr, code = run_cli("from-csv", input_text=stdout)

        normalized = normalize_newlines(life_stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn('[N] J "Research day"', normalized)
        self.assertIn("| First line.", normalized)
        self.assertIn("| Second line.", normalized)

    def test_links_cli_outputs_reference_records(self):
        text = (
            "[ ] T Root id:task_root\n"
            "[ ] T Child id:task_child parent:task_root depends_on:task_root\n"
            "[N] N Note id:note_001 related:task_child\n"
        )

        stdout, stderr, code = run_cli(
            "links",
            "--id",
            "task_root",
            "--direction",
            "incoming",
            "--format",
            "json",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        compact = [
            (
                record["relation"],
                record["source_id"],
                record["target_id"],
                record["status"],
            )
            for record in data
        ]
        self.assertEqual(
            [
                ("parent", "task_child", "task_root", "ok"),
                ("depends_on", "task_child", "task_root", "ok"),
            ],
            compact,
        )

    def test_links_cli_filters_by_relation(self):
        text = (
            "[ ] T Root id:task_root\n"
            "[ ] T Other id:task_other\n"
            "[ ] T Child id:task_child parent:task_root depends_on:task_root blocks:task_other\n"
        )

        stdout, stderr, code = run_cli(
            "links",
            "--relation",
            "depends_on,blocks",
            "--format",
            "json",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        self.assertEqual(
            ["blocks", "depends_on"], sorted(record["relation"] for record in data)
        )

    def test_links_cli_chain_traces_depends_on_and_blocks(self):
        text = (
            "[ ] T Setup id:task_setup\n"
            "[ ] T Gate id:task_gate blocks:task_report\n"
            "[ ] T Report id:task_report depends_on:task_setup\n"
        )

        stdout, stderr, code = run_cli(
            "links",
            "--chain",
            "task_report",
            "--format",
            "json",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        self.assertEqual("task_report", data[0]["id"])
        relations = sorted(dep["relation"] for dep in data[0]["deps"])
        self.assertEqual(["blocks", "depends_on"], relations)

    def test_deps_cli_root_and_blocked_filter(self):
        text = (
            "[x] T Done_Setup id:task_done done:2026-06-01\n"
            "[ ] T Open_Setup id:task_open\n"
            "[ ] T Waiting id:task_waiting depends_on:task_open\n"
            "[ ] T Not_Blocked id:task_not_blocked depends_on:task_done\n"
        )

        stdout, stderr, code = run_cli(
            "deps",
            "--root",
            "task_waiting",
            "--format",
            "json",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        self.assertEqual("task_waiting", data[0]["id"])
        self.assertEqual("task_open", data[0]["deps"][0]["id"])

        stdout, stderr, code = run_cli("deps", "--blocked", input_text=text)

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        normalized = normalize_newlines(stdout)
        self.assertIn("task_waiting", normalized)
        self.assertNotIn("task_not_blocked", normalized)

    def test_deps_cli_mermaid_dot_and_depth(self):
        text = (
            "[ ] T Root id:task_root depends_on:task_mid\n"
            "[ ] T Mid id:task_mid depends_on:task_leaf\n"
            "[ ] T Leaf id:task_leaf\n"
        )

        stdout, stderr, code = run_cli(
            "deps",
            "--root",
            "task_root",
            "--format",
            "mermaid",
            "--depth",
            "1",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        out = normalize_newlines(stdout)
        self.assertIn("graph LR", out)
        self.assertIn("task_root", out)
        self.assertIn("task_mid", out)
        self.assertIn("truncated", out)
        self.assertNotIn("task_leaf", out)

        stdout, stderr, code = run_cli(
            "deps",
            "--root",
            "task_root",
            "--format",
            "dot",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        out = normalize_newlines(stdout)
        self.assertIn("digraph deps", out)
        self.assertIn("task_root -> task_mid", out)
        self.assertIn("task_mid -> task_leaf", out)

    def test_deps_cli_depth_zero_outputs_root_only(self):
        text = "[ ] T Root id:task_root depends_on:task_mid\n[ ] T Mid id:task_mid\n"

        stdout, stderr, code = run_cli(
            "deps",
            "--root",
            "task_root",
            "--depth",
            "0",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        out = normalize_newlines(stdout)
        self.assertIn("task_root", out)
        self.assertIn("truncated", out)
        self.assertNotIn("task_mid", out)

    def test_multiple_life_input_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "first.life.txt")
            second_path = os.path.join(temp_dir, "second.life.txt")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First due:2026-06-08")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Second due:2026-06-09\n")

            stdout, stderr, code = run_cli(
                "filter",
                first_path,
                second_path,
                "--open",
                "--format",
                "json",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            data = json.loads(stdout)
            self.assertEqual(["First", "Second"], [entry["title"] for entry in data])

    def test_to_json_records_source_metadata_for_file_inputs(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "first.life.txt")
            second_path = os.path.join(temp_dir, "second.life.txt")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Root id:task_root\n")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Child id:task_child parent:task_root\n")

            stdout, stderr, code = run_cli(
                "to-json",
                first_path,
                second_path,
                "--pretty",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            data = json.loads(stdout)
            by_title = {entry["title"]: entry for entry in data}
            self.assertEqual(
                "first.life.txt",
                os.path.basename(by_title["Root"]["_source_file"]),
            )
            self.assertEqual(1, by_title["Root"]["_source_line"])
            self.assertEqual(
                "second.life.txt",
                os.path.basename(by_title["Child"]["_source_file"]),
            )
            self.assertEqual(1, by_title["Child"]["_source_line"])

    def test_to_jsonl_records_source_metadata_for_single_file_input(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First id:task_001\n")

            stdout, stderr, code = run_cli("to-jsonl", path)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            rows = [json.loads(line) for line in stdout.splitlines()]
            self.assertEqual(1, len(rows))
            self.assertEqual("life.txt", os.path.basename(rows[0]["_source_file"]))
            self.assertEqual(1, rows[0]["_source_line"])

    def test_check_cli_resolves_references_across_input_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "first.life.txt")
            second_path = os.path.join(temp_dir, "second.life.txt")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Root id:task_root\n")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(
                    "[ ] T Child id:task_child parent:task_root depends_on:task_root\n"
                )

            stdout, stderr, code = run_cli("check", first_path, second_path)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertNotIn("W215", stdout)

            stdout, stderr, code = run_cli("check", second_path)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("WARNING W215", stdout)
            self.assertIn(os.path.basename(second_path), stdout)

    def test_links_cli_reports_cross_file_source_locations(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "first.life.txt")
            second_path = os.path.join(temp_dir, "second.life.txt")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Root id:task_root\n")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Child id:task_child parent:task_root\n")

            stdout, stderr, code = run_cli(
                "links",
                first_path,
                second_path,
                "--id",
                "task_root",
                "--direction",
                "incoming",
                "--format",
                "json",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            data = json.loads(stdout)
            self.assertEqual(1, len(data))
            self.assertIn(os.path.basename(second_path), data[0]["source_location"])
            self.assertIn(os.path.basename(first_path), data[0]["target_location"])

    def test_sources_cli_reports_source_ownership(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "first.life.txt")
            second_path = os.path.join(temp_dir, "second.life.txt")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First id:first\n")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Parent id:parent\n")
                handle.write("  [ ] T Child id:child parent:parent\n")

            stdout, stderr, code = run_cli(
                "sources",
                first_path,
                second_path,
                "--format",
                "json",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            data = json.loads(stdout)
            items = data["items"]
            self.assertEqual(
                ["First", "Parent", "Child"], [entry["title"] for entry in items]
            )
            self.assertEqual(
                ["first.life.txt", "second.life.txt", "second.life.txt"],
                [os.path.basename(entry["source"]) for entry in items],
            )
            self.assertEqual([1, 1, 2], [entry["line"] for entry in items])
            self.assertEqual("parent", items[2]["parent"])
            self.assertEqual(2, items[2]["indent"])
            self.assertIn("directives", data)

    def test_sources_cli_filters_missing_ids_and_preserves_warnings(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Missing\n")
                handle.write("[ ] T Duplicate id:task_001\n")
                handle.write("[ ] T Duplicate_2 id:task_001\n")

            stdout, stderr, code = run_cli("sources", path, "--missing-id")

            self.assertEqual(0, code)
            self.assertIn("Source ownership (id): 1 item(s)", stdout)
            self.assertIn("Missing", stdout)
            self.assertNotIn("Duplicate_2", stdout)
            self.assertIn("WARNING W213", stderr)

    def test_glob_and_directory_life_input_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "first_life.txt")
            second_path = os.path.join(temp_dir, "second.life.txt")
            ignored_path = os.path.join(temp_dir, "ignored.md")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First due:2026-06-08\n")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Second due:2026-06-09\n")
            with open(ignored_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Ignored due:2026-06-10\n")

            stdout, stderr, code = run_cli(
                "filter",
                os.path.join(temp_dir, "*life.txt"),
                "--format",
                "json",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            data = json.loads(stdout)
            self.assertEqual(
                ["First", "Second"], sorted(entry["title"] for entry in data)
            )

            stdout, stderr, code = run_cli("check", temp_dir)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("OK: 2 item(s)", normalize_newlines(stdout))

    def test_multiple_life_input_diagnostics_include_source(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "first.life.txt")
            second_path = os.path.join(temp_dir, "second.life.txt")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First due:2026-06-08\n")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Broken Title due:2026-06-09\n")

            stdout, stderr, code = run_cli("check", first_path, second_path)

            normalized = normalize_newlines(stdout)
            self.assertEqual("", stderr)
            self.assertEqual(1, code)
            self.assertIn(os.path.basename(second_path), normalized)
            self.assertIn(":1:", normalized)
            self.assertIn("E010", normalized)

    def test_utf8_bom_life_file_is_accepted(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "bom.life.txt")
            with open(path, "w", encoding="utf-8-sig", newline="\n") as handle:
                handle.write("[ ] T First due:2026-06-08\n")

            stdout, stderr, code = run_cli("check", path)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("OK: 1 item(s)", normalize_newlines(stdout))

    def test_multiple_json_input_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "first.json")
            second_path = os.path.join(temp_dir, "second.json")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(
                    {"status": "[ ]", "type": "T", "title": "First", "details": {}},
                    handle,
                )
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(
                    {"status": "[N]", "type": "N", "title": "Second", "details": {}},
                    handle,
                )

            stdout, stderr, code = run_cli("from-json", first_path, second_path)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertEqual("[ ] T First\n[N] N Second\n", normalize_newlines(stdout))

    def test_from_json_canonical_outputs_explicit_parent_without_indent(self):
        payload = [
            {
                "status": "[ ]",
                "type": "T",
                "title": "Project",
                "details": {"id": ["proj_research"]},
            },
            {
                "status": "[ ]",
                "type": "T",
                "title": "Literature Review",
                "indent": 2,
                "details": {"id": ["task_lit"]},
            },
        ]

        stdout, stderr, code = run_cli("from-json", input_text=json.dumps(payload))

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            '[ ] T Project id:proj_research\n  [ ] T "Literature Review" id:task_lit\n',
            normalize_newlines(stdout),
        )

        stdout, stderr, code = run_cli(
            "from-json",
            "--canonical",
            input_text=json.dumps(payload),
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            "[ ] T Project id:proj_research\n"
            '[ ] T "Literature Review" id:task_lit parent:proj_research\n',
            normalize_newlines(stdout),
        )


class LifeTxtExportCliTests(unittest.TestCase):
    """`lifetxt export` is a routing-only dispatcher: it must produce output
    byte-for-byte identical to the equivalent existing command (#688)."""

    _FIXTURE = (
        "[ ] T Open_Task due:2026-06-08 project:work\n"
        "[x] T Done_Task due:2026-06-08 done:2026-06-08 project:work\n"
        "[ ] E Meeting from:2026-06-08T10:00 to:2026-06-08T11:00\n"
    )

    def test_export_json_matches_to_json(self):
        stdout_a, stderr_a, code_a = run_cli(
            "export", "--format", "json", "--pretty", input_text=self._FIXTURE
        )
        stdout_b, stderr_b, code_b = run_cli(
            "to-json", "--pretty", input_text=self._FIXTURE
        )
        self.assertEqual(0, code_a)
        self.assertEqual(0, code_b)
        self.assertEqual("", stderr_a)
        self.assertEqual(normalize_newlines(stdout_b), normalize_newlines(stdout_a))

    def test_export_jsonl_matches_to_jsonl(self):
        stdout_a, _, code_a = run_cli(
            "export", "--format", "jsonl", input_text=self._FIXTURE
        )
        stdout_b, _, code_b = run_cli("to-jsonl", input_text=self._FIXTURE)
        self.assertEqual(0, code_a)
        self.assertEqual(0, code_b)
        self.assertEqual(normalize_newlines(stdout_b), normalize_newlines(stdout_a))

    def test_export_csv_matches_to_csv(self):
        stdout_a, _, code_a = run_cli(
            "export", "--format", "csv", input_text=self._FIXTURE
        )
        stdout_b, _, code_b = run_cli("to-csv", input_text=self._FIXTURE)
        self.assertEqual(0, code_a)
        self.assertEqual(0, code_b)
        self.assertEqual(normalize_newlines(stdout_b), normalize_newlines(stdout_a))

    def test_export_json_applies_filters_like_to_json(self):
        stdout_a, _, code_a = run_cli(
            "export",
            "--format",
            "json",
            "--open",
            "--type",
            "task",
            input_text=self._FIXTURE,
        )
        stdout_b, _, code_b = run_cli(
            "to-json", "--open", "--type", "task", input_text=self._FIXTURE
        )
        self.assertEqual(0, code_a)
        self.assertEqual(0, code_b)
        self.assertEqual(normalize_newlines(stdout_b), normalize_newlines(stdout_a))
        self.assertIn("Open_Task", stdout_a)
        self.assertNotIn("Done_Task", stdout_a)

    def test_export_markdown_matches_share(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(self._FIXTURE)
            out_a = os.path.join(temp_dir, "a.md")
            out_b = os.path.join(temp_dir, "b.md")
            _, _, code_a = run_cli(
                "export", input_path, "--format", "markdown", "-o", out_a
            )
            _, _, code_b = run_cli(
                "share", input_path, "--format", "markdown", "-o", out_b
            )
            self.assertEqual(0, code_a)
            self.assertEqual(0, code_b)
            with open(out_a, encoding="utf-8") as handle:
                text_a = handle.read()
            with open(out_b, encoding="utf-8") as handle:
                text_b = handle.read()
            self.assertEqual(text_b, text_a)

    def test_export_output_file_matches_to_csv_output_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            out_a = os.path.join(temp_dir, "a.csv")
            out_b = os.path.join(temp_dir, "b.csv")
            run_cli(
                "export",
                "--format",
                "csv",
                "-o",
                out_a,
                input_text=self._FIXTURE,
            )
            run_cli("to-csv", "-o", out_b, input_text=self._FIXTURE)
            with open(out_a, encoding="utf-8") as handle:
                text_a = handle.read()
            with open(out_b, encoding="utf-8") as handle:
                text_b = handle.read()
            self.assertEqual(text_b, text_a)

    def test_export_unsupported_format_rejected_by_argparse(self):
        _, stderr, code = run_cli(
            "export", "--format", "not-a-real-format", input_text=self._FIXTURE
        )
        self.assertNotEqual(0, code)
        self.assertIn("invalid choice", stderr)

    def test_export_requires_format(self):
        _, stderr, code = run_cli("export", input_text=self._FIXTURE)
        self.assertNotEqual(0, code)
        self.assertIn("--format", stderr)

    def test_export_help(self):
        stdout, stderr, code = run_cli("export", "--help")
        self.assertEqual(0, code)
        self.assertIn("--format", stdout)


class LifeTxtNativeLifeFormatTests(unittest.TestCase):
    """`export --format life` / `import --preset life` (#689)."""

    _FIXTURE = (
        '[ ] T "Repeated tags" id:t1 tag:alpha tag:beta project:work '
        "custom_field:value1 custom_field:value2\n"
        "[N] J Multiline_Note id:t2\n"
        "| first line\n"
        "| second line\n"
        "[ ] T Child id:t3 parent:t1\n"
    )

    def test_export_life_matches_filter_native_output(self):
        stdout_a, _, code_a = run_cli(
            "export", "--format", "life", input_text=self._FIXTURE
        )
        stdout_b, _, code_b = run_cli("filter", input_text=self._FIXTURE)
        self.assertEqual(0, code_a)
        self.assertEqual(0, code_b)
        self.assertEqual(normalize_newlines(stdout_b), normalize_newlines(stdout_a))

    def test_export_life_canonical_matches_filter_canonical(self):
        stdout_a, _, code_a = run_cli(
            "export",
            "--format",
            "life",
            "--canonical",
            input_text=self._FIXTURE,
        )
        stdout_b, _, code_b = run_cli("filter", "--canonical", input_text=self._FIXTURE)
        self.assertEqual(0, code_a)
        self.assertEqual(0, code_b)
        self.assertEqual(normalize_newlines(stdout_b), normalize_newlines(stdout_a))

    def test_export_then_import_life_round_trips_multiline_and_repeated_details(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(self._FIXTURE)
            subset_path = os.path.join(temp_dir, "subset.life.txt")
            restored_path = os.path.join(temp_dir, "restored.life.txt")

            _, stderr_a, code_a = run_cli(
                "export", input_path, "--format", "life", "-o", subset_path
            )
            self.assertEqual(0, code_a, stderr_a)
            with open(subset_path, encoding="utf-8") as handle:
                subset_text = handle.read()
            self.assertEqual(
                normalize_newlines(self._FIXTURE), normalize_newlines(subset_text)
            )

            _, stderr_b, code_b = run_cli(
                "import", subset_path, "--preset", "life", "-o", restored_path
            )
            self.assertEqual(0, code_b, stderr_b)
            with open(restored_path, encoding="utf-8") as handle:
                restored_text = handle.read()
            self.assertEqual(
                normalize_newlines(subset_text), normalize_newlines(restored_text)
            )

    def test_import_life_extension_inference_for_compound_extension(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "subset.life.txt")
            output_path = os.path.join(temp_dir, "restored.life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Task id:t1\n")
            _, stderr, code = run_cli("import", input_path, "-o", output_path)
            self.assertEqual(0, code, stderr)
            with open(output_path, encoding="utf-8") as handle:
                self.assertIn("Task", handle.read())

    def test_import_plain_txt_is_never_guessed_as_native(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "plain.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Task id:t1\n")
            _, stderr, code = run_cli("import", input_path, "-o", "out.life.txt")
            self.assertNotEqual(0, code)
            self.assertIn("--preset", stderr)

    def test_import_life_refuses_invalid_syntax_before_writing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "broken.life.txt")
            output_path = os.path.join(temp_dir, "out.life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write('[ ] T "Unterminated quote\n')
            _, stderr, code = run_cli(
                "import", input_path, "--preset", "life", "-o", output_path
            )
            self.assertEqual(1, code)
            self.assertTrue(stderr.strip())
            self.assertFalse(os.path.exists(output_path))

    def test_import_life_append_merges_into_existing_output(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = os.path.join(temp_dir, "life.txt")
            with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Existing id:e1\n")
            input_path = os.path.join(temp_dir, "subset.life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T New id:n1\n")
            _, stderr, code = run_cli(
                "import",
                input_path,
                "--preset",
                "life",
                "-o",
                output_path,
                "--append",
            )
            self.assertEqual(0, code, stderr)
            with open(output_path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("Existing", text)
            self.assertIn("New", text)

    def test_import_life_warns_about_dropped_directives(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "with_directive.life.txt")
            output_path = os.path.join(temp_dir, "out.life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("#! timezone: Asia/Tokyo\n\n[ ] T Task id:t1\n")
            _, stderr, code = run_cli(
                "import", input_path, "--preset", "life", "-o", output_path
            )
            self.assertEqual(0, code, stderr)
            self.assertIn("directive", stderr.lower())
            self.assertIn("timezone", stderr)


class LifeTxtSqliteCliTests(unittest.TestCase):
    """`export --format sqlite` / `import --preset sqlite` (#691)."""

    _FIXTURE = (
        '[ ] T "Write report" id:t1 due:2026-06-08 tag:urgent tag:review project:work\n'
        "[N] J Journal_Entry id:t2\n"
        "| first line\n"
        "| second line\n"
    )

    def test_export_then_import_round_trips_status_kind_title_and_details(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(self._FIXTURE)
            db_path = os.path.join(temp_dir, "life.db")
            restored_path = os.path.join(temp_dir, "restored.life.txt")

            _, stderr_a, code_a = run_cli(
                "export", input_path, "--format", "sqlite", "-o", db_path
            )
            self.assertEqual(0, code_a, stderr_a)
            self.assertTrue(os.path.exists(db_path))

            _, stderr_b, code_b = run_cli(
                "import", db_path, "--preset", "sqlite", "-o", restored_path
            )
            self.assertEqual(0, code_b, stderr_b)
            with open(restored_path, encoding="utf-8") as handle:
                restored = handle.read()
            self.assertIn("Write_report", restored.replace('"', "").replace(" ", "_"))
            self.assertIn("id:t1", restored)
            self.assertIn("tag:urgent", restored)
            self.assertIn("tag:review", restored)
            self.assertIn("Journal_Entry", restored)
            self.assertIn("first line", restored)
            self.assertIn("second line", restored)

            _, stderr_c, code_c = run_cli("check", restored_path)
            self.assertEqual(0, code_c, stderr_c)

    def test_sqlite_extension_inference_for_import(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Task id:t1\n")
            db_path = os.path.join(temp_dir, "life.sqlite")
            restored_path = os.path.join(temp_dir, "restored.life.txt")
            run_cli("export", input_path, "--format", "sqlite", "-o", db_path)
            _, stderr, code = run_cli("import", db_path, "-o", restored_path)
            self.assertEqual(0, code, stderr)
            with open(restored_path, encoding="utf-8") as handle:
                self.assertIn("Task", handle.read())

    def test_export_sqlite_requires_output(self):
        _, stderr, code = run_cli(
            "export", "--format", "sqlite", input_text=self._FIXTURE
        )
        self.assertNotEqual(0, code)
        self.assertIn("--output", stderr)

    def test_import_refuses_a_corrupt_database_before_writing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bad_db = os.path.join(temp_dir, "bad.db")
            with open(bad_db, "wb") as handle:
                handle.write(b"not a real sqlite file")
            out_path = os.path.join(temp_dir, "out.life.txt")
            _, stderr, code = run_cli(
                "import", bad_db, "--preset", "sqlite", "-o", out_path
            )
            self.assertNotEqual(0, code)
            self.assertFalse(os.path.exists(out_path))

    def test_export_sqlite_applies_filters(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "filtered.db")
            restored_path = os.path.join(temp_dir, "restored.life.txt")
            run_cli(
                "export",
                "--format",
                "sqlite",
                "--type",
                "task",
                "-o",
                db_path,
                input_text=self._FIXTURE,
            )
            run_cli("import", db_path, "--preset", "sqlite", "-o", restored_path)
            with open(restored_path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("Write_report".replace("_", " "), text.replace('"', ""))
            self.assertNotIn("Journal_Entry", text)


class LifeTxtLifetxtzCliTests(unittest.TestCase):
    """`export --format lifetxtz` / `import` (.lifetxtz) (#693)."""

    _FIXTURE = (
        '[ ] T "Write report" id:t1 due:2026-06-08 tag:urgent tag:review project:work\n'
        "[N] J Journal_Entry id:t2\n"
        "| first line\n"
        "| second line\n"
    )

    def test_export_then_import_round_trips_status_kind_title_and_details(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(self._FIXTURE)
            archive_path = os.path.join(temp_dir, "life.lifetxtz")
            restored_path = os.path.join(temp_dir, "restored.life.txt")

            _, stderr_a, code_a = run_cli(
                "export", input_path, "--format", "lifetxtz", "-o", archive_path
            )
            self.assertEqual(0, code_a, stderr_a)
            self.assertTrue(os.path.exists(archive_path))

            _, stderr_b, code_b = run_cli("import", archive_path, "-o", restored_path)
            self.assertEqual(0, code_b, stderr_b)
            with open(restored_path, encoding="utf-8") as handle:
                restored = handle.read()
            self.assertIn("id:t1", restored)
            self.assertIn("tag:urgent", restored)
            self.assertIn("tag:review", restored)
            self.assertIn("Journal_Entry", restored)
            self.assertIn("first line", restored)
            self.assertIn("second line", restored)

            _, stderr_c, code_c = run_cli("check", restored_path)
            self.assertEqual(0, code_c, stderr_c)

    def test_export_lifetxtz_requires_output(self):
        _, stderr, code = run_cli(
            "export", "--format", "lifetxtz", input_text=self._FIXTURE
        )
        self.assertNotEqual(0, code)
        self.assertIn("--output", stderr)

    def test_import_refuses_a_corrupt_archive_before_writing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bad_archive = os.path.join(temp_dir, "bad.lifetxtz")
            with open(bad_archive, "wb") as handle:
                handle.write(b"not a real zip archive")
            out_path = os.path.join(temp_dir, "out.life.txt")
            _, stderr, code = run_cli("import", bad_archive, "-o", out_path)
            self.assertNotEqual(0, code)
            self.assertFalse(os.path.exists(out_path))

    def test_export_lifetxtz_applies_filters(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            archive_path = os.path.join(temp_dir, "filtered.lifetxtz")
            restored_path = os.path.join(temp_dir, "restored.life.txt")
            run_cli(
                "export",
                "--format",
                "lifetxtz",
                "--type",
                "task",
                "-o",
                archive_path,
                input_text=self._FIXTURE,
            )
            run_cli("import", archive_path, "-o", restored_path)
            with open(restored_path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("id:t1", text)
            self.assertNotIn("Journal_Entry", text)


class LifeTxtDirectiveTests(unittest.TestCase):
    def test_parse_directives_extracts_block(self):
        from lifetxt.parser import parse_directives

        text = "#! self: alice\n#! timezone: UTC\n#! project: work\n[ ] T Task\n"
        directives = parse_directives(text)
        self.assertEqual("alice", directives["self"])
        self.assertEqual("UTC", directives["timezone"])
        self.assertEqual("work", directives["project"])

    def test_parse_directives_stops_at_blank_line(self):
        from lifetxt.parser import parse_directives

        text = "#! self: alice\n\n#! timezone: UTC\n"
        directives = parse_directives(text)
        self.assertEqual({"self": "alice"}, dict(directives))

    def test_parse_directives_stops_at_non_directive(self):
        from lifetxt.parser import parse_directives

        text = "#! self: alice\n# regular comment\n#! timezone: UTC\n"
        directives = parse_directives(text)
        self.assertEqual({"self": "alice"}, dict(directives))

    def test_parse_directives_empty_file(self):
        from lifetxt.parser import parse_directives

        self.assertEqual({}, dict(parse_directives("")))

    def test_parse_directives_no_directives(self):
        from lifetxt.parser import parse_directives

        text = "[ ] T Task\n"
        self.assertEqual({}, dict(parse_directives(text)))

    def test_parse_directives_ignored_by_item_parser(self):
        text = "#! self: alice\n#! project: work\n[ ] T Task\n"
        items, diagnostics = parse_text(text)
        self.assertEqual(1, len(items))
        self.assertEqual("Task", items[0].title)
        self.assertEqual([], [d for d in diagnostics if d.severity == "error"])

    def test_sources_json_includes_directives(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write("#! self: alice\n#! timezone: UTC\n[ ] T Task\n")
            stdout, stderr, code = run_cli("sources", path, "--format", "json")
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertIn("items", data)
            self.assertIn("directives", data)
            source_key = list(data["directives"].keys())[0]
            self.assertEqual("alice", data["directives"][source_key]["self"])
            self.assertEqual("UTC", data["directives"][source_key]["timezone"])

    def test_sources_json_empty_directives_when_none(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write("[ ] T Task\n")
            stdout, stderr, code = run_cli("sources", path, "--format", "json")
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            source_key = list(data["directives"].keys())[0]
            self.assertEqual({}, data["directives"][source_key])

    def test_sources_text_shows_directives(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write("#! self: alice\n[ ] T Task\n")
            stdout, stderr, code = run_cli("sources", path)
            self.assertEqual(0, code, stderr)
            self.assertIn("#! self: alice", stdout)


class LifeTxtQuickCliTests(unittest.TestCase):
    def test_quick_appends_task_to_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "quick",
                "Buy_milk",
                "--append",
                path,
            )
            self.assertEqual(0, code, stderr)
            self.assertIn("Buy_milk", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("[ ] T Buy_milk", content)

    def test_quick_applies_detail_flags(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            run_cli(
                "quick",
                "Buy_milk",
                "--due",
                "2026-12-31",
                "--project",
                "home",
                "--append",
                path,
            )
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:2026-12-31", content)
            self.assertIn("project:home", content)

    def test_quick_applies_progress_flag(self):
        # #647: --progress is added automatically by registering "progress"
        # in assist.DETAIL_FLAGS, the same mechanism every other detail flag
        # (due, project, priority, ...) already goes through for quick/q/add
        # and assist -- no dedicated flag-handling code was written for it.
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "quick", "Write_paper", "--progress", "3/10", "--append", path
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:3/10", content)

    def test_add_alias_applies_progress_flag(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "add", "Write_paper", "--progress", "75%", "--append", path
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:75%", content)

    def test_quick_resolves_today(self):
        import datetime as dt

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            before_today = dt.date.today().isoformat()
            _stdout, stderr, code = run_cli(
                "quick", "Task", "--due", "today", "--append", path
            )
            after_today = dt.date.today().isoformat()
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            expected_lines = {
                "[ ] T Task due:%s\n" % before_today,
                "[ ] T Task due:%s\n" % after_today,
            }
            self.assertIn(content, expected_lines)

    def test_quick_resolves_tomorrow(self):
        import datetime as dt

        tomorrow_iso = (dt.date.today() + dt.timedelta(days=1)).isoformat()
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            run_cli("quick", "Task", "--due", "tomorrow", "--append", path)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:%s" % tomorrow_iso, content)

    def test_quick_alias_q_works(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli("q", "Quick_task", "--append", path)
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("Quick_task", content)

    def test_quick_fails_without_output_file(self):
        stdout, stderr, code = run_cli("quick", "Task")
        self.assertEqual(1, code)
        self.assertIn("No output file", stderr)

    def test_quick_appends_to_existing_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write("[ ] T Existing\n")
            run_cli("quick", "New_task", "--append", path)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("Existing", content)
            self.assertIn("New_task", content)

    def test_quick_reads_title_from_stdin(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "quick", "-", "--append", path, input_text="Captured_from_stdin\n"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("Captured_from_stdin", content)

    def test_quick_stdin_empty_title_fails_loud(self):
        stdout, stderr, code = run_cli(
            "quick", "-", "--append", "unused.life.txt", input_text="\n"
        )
        self.assertEqual(1, code)
        self.assertIn("requires a non-empty title", stderr)


class LifeTxtCapturePresetCliTests(unittest.TestCase):
    """`--preset NAME` on quick/q/add (#594): a defaults layer, never an
    invisible override -- explicit shorthand/CLI flags always win, and
    tags merge rather than replace."""

    def _config_with_presets(self, temp_dir, presets):
        cfg_path = os.path.join(temp_dir, ".lifetxt.json")
        with open(cfg_path, "w", encoding="utf-8") as f:
            json.dump({"capture": {"presets": presets}}, f)
        return cfg_path

    WORK_TASK_PRESET = {
        "work-task": {
            "type": "T",
            "project": "work",
            "tags": ["work"],
            "priority": "normal",
        }
    }

    def test_plain_preset_use_applies_every_configured_field(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            cfg = self._config_with_presets(temp_dir, self.WORK_TASK_PRESET)
            life = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "--config",
                cfg,
                "quick",
                "--preset",
                "work-task",
                "Prepare proposal",
                "--append",
                life,
            )
            self.assertEqual(0, code, stderr)
            with open(life, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("project:work", content)
            self.assertIn("priority:normal", content)
            self.assertIn("tag:work", content)

    def test_explicit_shorthand_overrides_preset_scalar(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            cfg = self._config_with_presets(temp_dir, self.WORK_TASK_PRESET)
            life = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "--config",
                cfg,
                "quick",
                "--preset",
                "work-task",
                "Fix bug !high",
                "--append",
                life,
            )
            self.assertEqual(0, code, stderr)
            with open(life, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("priority:high", content)
            self.assertNotIn("priority:normal", content)
            self.assertIn("project:work", content)

    def test_explicit_cli_flag_overrides_preset_scalar(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            cfg = self._config_with_presets(temp_dir, self.WORK_TASK_PRESET)
            life = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "--config",
                cfg,
                "quick",
                "--preset",
                "work-task",
                "Errand",
                "--project",
                "errands",
                "--append",
                life,
            )
            self.assertEqual(0, code, stderr)
            with open(life, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("project:errands", content)
            self.assertNotIn("project:work", content)
            self.assertIn("priority:normal", content)

    def test_explicit_tag_merges_with_preset_tags_deduplicated(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            cfg = self._config_with_presets(temp_dir, self.WORK_TASK_PRESET)
            life = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "--config",
                cfg,
                "quick",
                "--preset",
                "work-task",
                "Buy adapter #hardware",
                "--append",
                life,
            )
            self.assertEqual(0, code, stderr)
            with open(life, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(1, content.count("tag:hardware"))
            self.assertEqual(1, content.count("tag:work"))

    def test_preset_type_and_status_apply_when_not_explicit(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            cfg = self._config_with_presets(
                temp_dir, {"idea": {"type": "N", "tags": ["idea"]}}
            )
            life = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "--config",
                cfg,
                "quick",
                "--preset",
                "idea",
                "Try local-first sync",
                "--append",
                life,
            )
            self.assertEqual(0, code, stderr)
            with open(life, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("[N] N", content)
            self.assertIn("tag:idea", content)

    def test_stdin_title_capture_works_with_preset(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            cfg = self._config_with_presets(temp_dir, self.WORK_TASK_PRESET)
            life = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "--config",
                cfg,
                "quick",
                "--preset",
                "work-task",
                "-",
                "--append",
                life,
                input_text="From stdin\n",
            )
            self.assertEqual(0, code, stderr)
            with open(life, encoding="utf-8") as f:
                content = f.read()
            self.assertIn('"From stdin"', content)
            self.assertIn("project:work", content)

    def test_q_and_add_inherit_preset_from_the_same_command_contract(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            cfg = self._config_with_presets(temp_dir, self.WORK_TASK_PRESET)
            q_life = os.path.join(temp_dir, "q.txt")
            add_life = os.path.join(temp_dir, "add.txt")
            _out, q_err, q_code = run_cli(
                "--config",
                cfg,
                "q",
                "--preset",
                "work-task",
                "Via_q",
                "--append",
                q_life,
            )
            _out, add_err, add_code = run_cli(
                "--config",
                cfg,
                "add",
                "--preset",
                "work-task",
                "Via_add",
                "--append",
                add_life,
            )
            self.assertEqual(0, q_code, q_err)
            self.assertEqual(0, add_code, add_err)
            with open(q_life, encoding="utf-8") as f:
                self.assertIn("project:work", f.read())
            with open(add_life, encoding="utf-8") as f:
                self.assertIn("project:work", f.read())

    def test_unknown_preset_fails_loudly_and_lists_available_names(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            cfg = self._config_with_presets(temp_dir, self.WORK_TASK_PRESET)
            life = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "--config",
                cfg,
                "quick",
                "--preset",
                "nope",
                "Should fail",
                "--append",
                life,
            )
            self.assertEqual(1, code)
            self.assertIn("nope", stderr)
            self.assertIn("work-task", stderr)
            self.assertFalse(os.path.exists(life))

    def test_malformed_preset_definition_is_rejected_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            cfg = self._config_with_presets(
                temp_dir, {"broken": {"type": "T", "shell": "rm -rf /"}}
            )
            life = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "--config",
                cfg,
                "quick",
                "--preset",
                "broken",
                "Should fail",
                "--append",
                life,
            )
            self.assertEqual(1, code)
            self.assertIn("shell", stderr)
            self.assertFalse(os.path.exists(life))

    def test_no_preset_given_leaves_quick_behavior_unchanged(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            cfg = self._config_with_presets(temp_dir, self.WORK_TASK_PRESET)
            life = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "--config", cfg, "quick", "Plain_capture", "--append", life
            )
            self.assertEqual(0, code, stderr)
            with open(life, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("[ ] T Plain_capture", content)
            self.assertNotIn("project:", content)
            self.assertNotIn("priority:", content)


class LifeTxtAddAliasCliTests(unittest.TestCase):
    """`add` is a top-level alias for `quick`/`q` (#591): same parser, same
    handler, same mutation path -- these mirror LifeTxtQuickCliTests's own
    cases through the `add` spelling rather than re-testing quick's behavior
    a second time."""

    def test_add_appends_task_to_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli("add", "Buy_milk", "--append", path)
            self.assertEqual(0, code, stderr)
            self.assertIn("Buy_milk", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("[ ] T Buy_milk", content)

    def test_add_expands_capture_shorthand_like_quick(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "add",
                "Buy milk @home #errand !high ^tomorrow",
                "--append",
                path,
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn('"Buy milk"', content)
            self.assertIn("project:home", content)
            self.assertIn("tag:errand", content)
            self.assertIn("priority:high", content)
            import datetime as dt

            tomorrow_iso = (dt.date.today() + dt.timedelta(days=1)).isoformat()
            self.assertIn("due:%s" % tomorrow_iso, content)

    def test_add_explicit_flag_overrides_shorthand(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "add",
                "Buy milk @home",
                "--project",
                "errands",
                "--append",
                path,
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("project:errands", content)
            self.assertNotIn("project:home", content)

    def test_add_reads_title_from_stdin(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "add", "-", "--append", path, input_text="Captured_from_stdin\n"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("Captured_from_stdin", content)

    def test_add_stdin_empty_title_fails_loud(self):
        stdout, stderr, code = run_cli(
            "add", "-", "--append", "unused.life.txt", input_text="\n"
        )
        self.assertEqual(1, code)
        self.assertIn("requires a non-empty title", stderr)

    def test_add_explicit_todo_syntax_uses_shared_decoder(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "add",
                "--syntax",
                "todo",
                "(A) 2026-10-26 Prepare proposal +日本語 @office "
                "due:2026-10-30 owner:alice",
                "--append",
                path,
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn('T "Prepare proposal"', content)
            self.assertIn("priority:A", content)
            self.assertIn("created:2026-10-26", content)
            self.assertIn("project:日本語", content)
            self.assertIn("context:office", content)
            self.assertIn("due:2026-10-30", content)
            self.assertIn("owner:alice", content)
            self.assertIn("source:todo.txt", content)

    def test_add_todo_syntax_preserves_completed_dates_and_explicit_identity(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "add",
                "--syntax",
                "todo",
                "x 2026-10-26 2026-10-20 Send report pri:B id:task_1",
                "--append",
                path,
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn('[x] T "Send report"', content)
            self.assertIn("done:2026-10-26", content)
            self.assertIn("created:2026-10-20", content)
            self.assertIn("priority:B", content)
            self.assertIn("id:task_1", content)

    def test_add_todo_syntax_rejects_multiline_stdin_before_write(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "add",
                "--syntax",
                "todo",
                "-",
                "--append",
                path,
                input_text="First task\nSecond task\n",
            )
            self.assertEqual(1, code)
            self.assertIn("one line only", stderr)
            self.assertFalse(os.path.exists(path))

    def test_add_todo_syntax_rejects_invalid_date_before_write(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "add",
                "--syntax",
                "todo",
                "2026-02-30 Invalid date",
                "--append",
                path,
            )
            self.assertEqual(1, code)
            self.assertIn("W203", stderr)
            self.assertFalse(os.path.exists(path))

    def test_add_todo_syntax_rejects_semantic_override_flags(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            stdout, stderr, code = run_cli(
                "add",
                "--syntax",
                "todo",
                "Task +Work",
                "--project",
                "Other",
                "--append",
                path,
            )
            self.assertEqual(1, code)
            self.assertIn("cannot be combined", stderr)
            self.assertIn("--project", stderr)
            self.assertFalse(os.path.exists(path))

    def test_add_help_names_it_as_a_quick_capture_alias(self):
        stdout, stderr, code = run_cli("add", "--help")
        self.assertEqual(0, code, stderr)
        self.assertIn("quick", stdout.lower())

    def test_quick_and_q_remain_unaffected_by_the_add_alias(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            quick_path = os.path.join(temp_dir, "quick.txt")
            q_path = os.path.join(temp_dir, "q.txt")
            _, quick_err, quick_code = run_cli("quick", "Task", "--append", quick_path)
            _, q_err, q_code = run_cli("q", "Task", "--append", q_path)
            self.assertEqual(0, quick_code, quick_err)
            self.assertEqual(0, q_code, q_err)
            with open(quick_path, encoding="utf-8") as f:
                self.assertIn("[ ] T Task", f.read())
            with open(q_path, encoding="utf-8") as f:
                self.assertIn("[ ] T Task", f.read())


class LifeTxtDoneCliTests(unittest.TestCase):
    SOURCE_TEXT = "[ ] T Buy_milk id:t001\n[ ] T Clean_house id:t002\n[ ] T Walk_dog\n"

    def test_done_by_id_marks_complete(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.SOURCE_TEXT)
            stdout, stderr, code = run_cli("done", path, "t001")
            self.assertEqual(0, code, stderr)
            self.assertIn("Done:", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("[x] T Buy_milk", content)
            self.assertIn("[ ] T Clean_house", content)

    def test_done_by_unique_id_prefix_marks_complete(self):
        # #653: a unique id: prefix resolves to the same item as the full
        # id:, reusing the shared resolver every ID-selecting command goes
        # through -- no command-specific prefix logic was added here.
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(
                    "[ ] T Buy_milk id:t001abcdef\n[ ] T Clean_house id:t002ghijkl\n"
                )
            stdout, stderr, code = run_cli("done", path, "t001")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("[x] T Buy_milk", content)
            self.assertIn("[ ] T Clean_house", content)

    def test_done_by_ambiguous_id_prefix_fails_naming_every_candidate(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.SOURCE_TEXT)
            stdout, stderr, code = run_cli("done", path, "t0")
            self.assertNotEqual(0, code)
            self.assertIn("Ambiguous ID prefix", stderr)
            self.assertIn("t001", stderr)
            self.assertIn("t002", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertNotIn("[x]", content)

    def test_done_by_id_appends_done_date(self):
        import datetime as dt

        today_iso = dt.date.today().isoformat()
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.SOURCE_TEXT)
            run_cli("done", path, "t001")
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("done:%s" % today_iso, content)

    def test_done_by_line_number(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.SOURCE_TEXT)
            stdout, stderr, code = run_cli("done", path, "--line", "2")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("[x] T Clean_house", content)

    def test_done_by_text_unique_match(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.SOURCE_TEXT)
            stdout, stderr, code = run_cli("done", path, "--text", "Walk")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("[x] T Walk_dog", content)

    def test_done_by_text_multiple_matches_prompt(self):
        source = "[ ] T Buy_milk\n[ ] T Buy_bread\n[ ] T Sleep\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli(
                "done", path, "--text", "Buy", input_text="1\n"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("[x] T Buy_milk", content)
            self.assertIn("[ ] T Buy_bread", content)

    def test_done_already_done_no_rewrite(self):
        import datetime as dt

        date = dt.date.today().isoformat()
        source = "[x] T Done_task id:t001 done:%s\n" % date
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli("done", path, "t001")
            self.assertEqual(0, code, stderr)
            self.assertIn("Already done", stdout)

    def test_done_missing_id_error(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.SOURCE_TEXT)
            stdout, stderr, code = run_cli("done", path, "nonexistent")
            self.assertEqual(1, code)

    def test_done_accepts_explicit_date(self):
        source = "[ ] T Buy_milk id:t001\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli("done", path, "t001", "--date", "2026-05-01")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("done:2026-05-01", content)


class LifeTxtProgressCliTests(unittest.TestCase):
    """Covers #660 (`--delta`) and #665 (`--set`): `lifetxt progress`."""

    def _write(self, temp_dir, source):
        path = os.path.join(temp_dir, "life.txt")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(source)
        return path

    def test_increments_a_fraction_and_keeps_total(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] T Experiment id:experiment_1 progress:3/10\n"
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--delta", "+1"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:4/10", content)

    def test_decrements_a_fraction_and_keeps_total(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] T Experiment id:experiment_1 progress:3/10\n"
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--delta=-1"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:2/10", content)

    def test_increments_a_percentage(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:task_1 progress:40%\n")
            stdout, stderr, code = run_cli(
                "progress", path, "task_1", "--delta", "+10%"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:50%", content)

    def test_decrements_a_percentage(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:task_1 progress:40%\n")
            stdout, stderr, code = run_cli("progress", path, "task_1", "--delta=-15%")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:25%", content)

    def test_rejects_percentage_delta_against_a_fraction(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] T Experiment id:experiment_1 progress:3/10\n"
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--delta", "+10%"
            )
            self.assertEqual(1, code)
            self.assertIn("fraction", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:3/10", content)

    def test_rejects_fraction_delta_against_a_percentage(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:task_1 progress:40%\n")
            stdout, stderr, code = run_cli("progress", path, "task_1", "--delta", "+1")
            self.assertEqual(1, code)
            self.assertIn("percentage", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:40%", content)

    def test_rejects_a_fraction_result_above_total(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] T Experiment id:experiment_1 progress:9/10\n"
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--delta", "+5"
            )
            self.assertEqual(1, code)
            self.assertIn("must not exceed total", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:9/10", content)

    def test_rejects_a_fraction_result_below_zero(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] T Experiment id:experiment_1 progress:3/10\n"
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--delta=-100"
            )
            self.assertEqual(1, code)
            self.assertIn("must not be negative", stderr)

    def test_rejects_a_percentage_result_above_100(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:task_1 progress:95%\n")
            stdout, stderr, code = run_cli(
                "progress", path, "task_1", "--delta", "+10%"
            )
            self.assertEqual(1, code)
            self.assertIn("out of range", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:95%", content)

    def test_rejects_a_percentage_result_below_0(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:task_1 progress:5%\n")
            stdout, stderr, code = run_cli("progress", path, "task_1", "--delta=-10%")
            self.assertEqual(1, code)
            self.assertIn("out of range", stderr)

    def test_missing_progress_is_never_treated_as_zero(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T No_progress id:task_2\n")
            stdout, stderr, code = run_cli("progress", path, "task_2", "--delta", "+1")
            self.assertEqual(1, code)
            self.assertIn("has no progress:", stderr)

    def test_invalid_delta_syntax_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:task_1 progress:40%\n")
            stdout, stderr, code = run_cli(
                "progress", path, "task_1", "--delta", "banana"
            )
            self.assertEqual(1, code)
            self.assertIn("Invalid --delta", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:40%", content)

    def test_dry_run_reports_the_change_without_writing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] T Experiment id:experiment_1 progress:3/10\n"
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--delta", "+1", "--dry-run"
            )
            self.assertEqual(0, code, stderr)
            self.assertIn("progress:4/10", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:3/10", content)
            self.assertNotIn("progress:4/10", content)
            self.assertNotIn("record:progress_event", content)

    def test_a_tiny_percentage_delta_is_not_rounded_away(self):
        # A CodeX review finding: %g formatting defaults to 6 significant
        # digits, so a tiny delta against an existing precise value was
        # silently lost (50% + 0.000001% produced 50%, an unchanged
        # no-op). Decimal-based arithmetic on the raw text preserves it.
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] T Experiment id:experiment_1 progress:50%\n"
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--delta", "+0.000001%"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:50.000001%", content)

    def test_a_long_percentage_delta_fails_loudly_instead_of_overflowing(self):
        # A CodeX review finding: float(amount_text) on an extremely long
        # digit string overflows to inf, and int() on inf then raised an
        # uncaught OverflowError instead of a clean CLI error.
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] T Experiment id:experiment_1 progress:50%\n"
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--delta=+" + "9" * 400 + "%"
            )
            self.assertEqual(1, code)
            self.assertIn("out of range", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:50%", content)

    def test_a_long_fraction_delta_fails_loudly_instead_of_overflowing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] T Experiment id:experiment_1 progress:3/10\n"
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--delta=+" + "9" * 400
            )
            self.assertEqual(1, code)
            self.assertIn("must not exceed total", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:3/10", content)

    def test_resolves_by_unique_id_prefix(self):
        # #653/#660: progress reuses the shared resolver, so a short unique
        # id: prefix works exactly like on done/start/complete.
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[ ] T Experiment id:experiment_1abcdef progress:3/10\n"
                "[ ] T Other id:other_1ghijkl progress:1/2\n",
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--delta", "+1"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:4/10", content)
            self.assertIn("progress:1/2", content)

    def test_selects_by_line(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[ ] T First id:t1 progress:1/2\n[ ] T Second id:t2 progress:1/4\n",
            )
            stdout, stderr, code = run_cli(
                "progress", path, "--line", "2", "--delta", "+1"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:1/2", content)
            self.assertIn("progress:2/4", content)

    def test_selects_by_text(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[ ] T Buy_milk id:t1 progress:1/2\n[ ] T Walk_dog id:t2 progress:1/4\n",
            )
            stdout, stderr, code = run_cli(
                "progress", path, "--text", "Walk", "--delta", "+1"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:1/2", content)
            self.assertIn("progress:2/4", content)

    def test_set_replaces_a_percentage_value(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:task_1 progress:40%\n")
            stdout, stderr, code = run_cli("progress", path, "task_1", "--set", "75%")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            item_line, event_line = content.splitlines()
            self.assertIn("progress:75%", item_line)
            self.assertNotIn("progress:40%", item_line)
            self.assertIn("before_progress:40%", event_line)
            self.assertIn("after_progress:75%", event_line)

    def test_set_replaces_a_fraction_value(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] T Experiment id:experiment_1 progress:3/10\n"
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--set", "8/10"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            item_line, event_line = content.splitlines()
            self.assertIn("progress:8/10", item_line)
            self.assertNotIn("progress:3/10", item_line)
            self.assertIn("before_progress:3/10", event_line)
            self.assertIn("after_progress:8/10", event_line)

    def test_set_works_when_the_item_has_no_existing_progress(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:task_1\n")
            stdout, stderr, code = run_cli("progress", path, "task_1", "--set", "0%")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:0%", content)
            self.assertIn("record:progress_event", content)
            self.assertIn("before_missing:true", content)

    def test_set_rejects_an_out_of_range_value_before_any_write(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:task_1 progress:40%\n")
            stdout, stderr, code = run_cli("progress", path, "task_1", "--set", "150%")
            self.assertEqual(1, code)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:40%", content)
            self.assertNotIn("progress:150%", content)

    def test_set_rejects_an_invalid_fraction_before_any_write(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] T Experiment id:experiment_1 progress:3/10\n"
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--set", "12/10"
            )
            self.assertEqual(1, code)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:3/10", content)

    def test_set_and_delta_are_mutually_exclusive(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:task_1 progress:40%\n")
            stdout, stderr, code = run_cli(
                "progress", path, "task_1", "--set", "75%", "--delta", "+1%"
            )
            self.assertEqual(2, code)
            self.assertIn("not allowed with argument", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:40%", content)

    def test_set_dry_run_reports_without_writing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:task_1 progress:40%\n")
            stdout, stderr, code = run_cli(
                "progress", path, "task_1", "--set", "75%", "--dry-run"
            )
            self.assertEqual(0, code, stderr)
            self.assertIn("progress:75%", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:40%", content)
            self.assertNotIn("progress:75%", content)
            self.assertNotIn("record:progress_event", content)

    def test_progress_write_requires_a_stable_item_id_for_history(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task progress:40%\n")
            stdout, stderr, code = run_cli(
                "progress", path, "--line", "1", "--set", "75%"
            )
            self.assertEqual(1, code)
            self.assertIn("requires a stable id:", stderr)
            with open(path, encoding="utf-8") as f:
                self.assertEqual("[ ] T Task progress:40%\n", f.read())

    def test_progress_dry_run_does_not_require_an_id(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task progress:40%\n")
            stdout, stderr, code = run_cli(
                "progress", path, "--line", "1", "--set", "75%", "--dry-run"
            )
            self.assertEqual(0, code, stderr)
            self.assertIn("Would change progress:40% to progress:75%", stdout)
            with open(path, encoding="utf-8") as f:
                self.assertEqual("[ ] T Task progress:40%\n", f.read())

    def test_check_reports_incomplete_progress_history(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[ ] T Task id:task_1 progress:50%\n"
                "[N] N Progress_task_1_000001 record:progress_event "
                "id:PE-task_1-000001 parent:task_1 at:2026-09-08T09:00:00Z "
                "sequence:1 transaction:PTX-task_1-000001 "
                "source_revision:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa "
                "operation:set before_progress:25% after_progress:40%\n",
            )
            stdout, stderr, code = run_cli("check", path)
            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("WARNING W243", stdout)
            self.assertIn("current progress does not match", stdout)

    def test_set_resolves_by_unique_id_prefix(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[ ] T Experiment id:experiment_1abcdef progress:3/10\n"
                "[ ] T Other id:other_1ghijkl progress:1/2\n",
            )
            stdout, stderr, code = run_cli(
                "progress", path, "experiment_1", "--set", "9/10"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("progress:9/10", content)
            self.assertIn("progress:1/2", content)


class LifeTxtCloneCliTests(unittest.TestCase):
    """Covers #659: `lifetxt clone` derives a new item from an existing one."""

    def _write(self, temp_dir, source):
        path = os.path.join(temp_dir, "life.txt")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(source)
        return path

    def test_clones_a_task_resetting_identity_and_history_fields(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                '[/] T "Experiment condition A" id:experiment_01 '
                "project:research priority:A progress:8/10 "
                "created:2026-01-01 updated:2026-08-01\n",
            )
            stdout, stderr, code = run_cli("clone", path, "experiment_01")
            self.assertEqual(0, code, stderr)
            self.assertIn("Cloned:", stdout)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertEqual(2, len(lines))
            # Original item is byte-for-byte unchanged.
            self.assertEqual(
                '[/] T "Experiment condition A" id:experiment_01 '
                "project:research priority:A progress:8/10 "
                "created:2026-01-01 updated:2026-08-01",
                lines[0],
            )
            new_line = lines[1]
            self.assertTrue(new_line.startswith("[ ] T"))
            self.assertIn("project:research", new_line)
            self.assertIn("priority:A", new_line)
            for excluded in (
                "id:experiment_01",
                "progress:",
                "created:",
                "updated:",
            ):
                self.assertNotIn(excluded, new_line)

    def test_new_item_gets_no_id_when_auto_ids_are_disabled(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Original id:orig_1 project:work\n")
            stdout, stderr, code = run_cli("clone", path, "orig_1")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertNotIn("id:", lines[1])

    def test_new_item_gets_a_fresh_unique_id_when_auto_ids_are_enabled(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Original id:orig_1 project:work\n")
            config_path = os.path.join(temp_dir, "config.json")
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump({"ids": {"auto": True}}, f)
            stdout, stderr, code = run_cli(
                "--config", config_path, "clone", path, "orig_1"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertIn("id:", lines[1])
            new_id = lines[1].split("id:", 1)[1].split()[0]
            self.assertNotEqual("orig_1", new_id)

    def test_status_defaults_to_open_for_ordinary_kinds(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[x] T Done_task id:t1 done:2026-01-01\n")
            stdout, stderr, code = run_cli("clone", path, "t1")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertTrue(lines[1].startswith("[ ] T"))
            self.assertNotIn("done:", lines[1])

    def test_note_kind_keeps_note_status(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[N] N Meeting_notes id:note1 project:research\n"
            )
            stdout, stderr, code = run_cli("clone", path, "note1")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertTrue(lines[1].startswith("[N] N"))

    def test_open_presence_status_clones_as_active(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[/] S Busy id:status1 state:busy from:2026-09-01T09:00\n",
            )
            stdout, stderr, code = run_cli("clone", path, "status1")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertTrue(lines[1].startswith("[/] S"))

    def test_closed_presence_status_clones_as_done(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[x] S Busy id:status1 state:busy from:2026-09-01T09:00 "
                "to:2026-09-01T10:00\n",
            )
            stdout, stderr, code = run_cli("clone", path, "status1")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertTrue(lines[1].startswith("[x] S"))

    def test_missing_id_fails_loudly(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Original id:orig_1\n")
            stdout, stderr, code = run_cli("clone", path, "nonexistent")
            self.assertEqual(1, code)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(1, content.count("\n"))

    def test_resolves_by_unique_id_prefix(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[ ] T First id:abc123def456 project:work\n"
                "[ ] T Second id:xyz789ghi000 project:home\n",
            )
            stdout, stderr, code = run_cli("clone", path, "abc1")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertEqual(3, len(lines))
            self.assertIn("project:work", lines[2])

    def test_ambiguous_id_prefix_fails_naming_every_candidate(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[ ] T First id:abc123def456\n[ ] T Second id:abc999xyz000\n",
            )
            stdout, stderr, code = run_cli("clone", path, "abc")
            self.assertEqual(1, code)
            self.assertIn("Ambiguous ID prefix", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(2, content.count("\n"))

    def test_selects_by_line(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[ ] T First id:t1 project:work\n[ ] T Second id:t2 project:home\n",
            )
            stdout, stderr, code = run_cli("clone", path, "--line", "2")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertIn("project:home", lines[2])

    def test_selects_by_text(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[ ] T Buy_milk id:t1 project:home\n[ ] T Walk_dog id:t2 project:home\n",
            )
            stdout, stderr, code = run_cli("clone", path, "--text", "Walk")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertIn("Walk_dog", lines[2])

    def test_dry_run_reports_the_generated_item_without_writing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Original id:orig_1 project:work\n")
            stdout, stderr, code = run_cli("clone", path, "orig_1", "--dry-run")
            self.assertEqual(0, code, stderr)
            self.assertIn("project:work", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(1, content.count("\n"))

    def test_generated_clone_passes_check(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                '[/] T "Experiment condition A" id:experiment_01 '
                "project:research priority:A progress:8/10\n",
            )
            stdout, stderr, code = run_cli("clone", path, "experiment_01")
            self.assertEqual(0, code, stderr)
            stdout, stderr, code = run_cli("check", path)
            self.assertEqual(0, code, stderr)
            self.assertIn("OK: 2 item(s)", stdout)


class LifeTxtReopenCliTests(unittest.TestCase):
    """Covers #664: `lifetxt reopen` undoes an item's completion."""

    def _write(self, temp_dir, source):
        path = os.path.join(temp_dir, "life.txt")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(source)
        return path

    def test_reopens_a_completed_task_removing_done_and_preserving_details(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[x] T Task id:t1 done:2026-09-01 project:home priority:A\n",
            )
            stdout, stderr, code = run_cli("reopen", path, "t1")
            self.assertEqual(0, code, stderr)
            self.assertIn("Reopened:", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertTrue(content.startswith("[ ] T Task"))
            self.assertNotIn("done:", content)
            self.assertIn("project:home", content)
            self.assertIn("priority:A", content)

    def test_note_kind_reopens_to_note_status(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            # N is never [x] in ordinary use, so mark it [x] directly to
            # exercise the kind-aware default status regardless of how it
            # got there.
            path = self._write(temp_dir, "[x] N Meeting_notes id:n1 done:2026-09-01\n")
            stdout, stderr, code = run_cli("reopen", path, "n1")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertTrue(content.startswith("[N] N"))
            self.assertNotIn("done:", content)

    def test_already_open_item_is_a_deterministic_noop(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1 project:home\n")
            stdout, stderr, code = run_cli("reopen", path, "t1")
            self.assertEqual(0, code, stderr)
            self.assertIn("Already open", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual("[ ] T Task id:t1 project:home\n", content)

    def test_habit_is_refused_with_an_actionable_message(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] H Exercise id:h1 done:2026-06-01 done:2026-06-02\n"
            )
            stdout, stderr, code = run_cli("reopen", path, "h1")
            self.assertEqual(1, code)
            self.assertIn("Habit", stderr)
            self.assertIn("assist --update", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("done:2026-06-01", content)
            self.assertIn("done:2026-06-02", content)

    def test_resolves_by_unique_id_prefix(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[x] T First id:abc123def456 done:2026-09-01\n"
                "[x] T Second id:xyz789ghi000 done:2026-09-01\n",
            )
            stdout, stderr, code = run_cli("reopen", path, "abc1")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertTrue(lines[0].startswith("[ ] T First"))
            self.assertTrue(lines[1].startswith("[x] T Second"))

    def test_ambiguous_id_prefix_fails_without_mutation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[x] T First id:abc123def456 done:2026-09-01\n"
                "[x] T Second id:abc999xyz000 done:2026-09-01\n",
            )
            stdout, stderr, code = run_cli("reopen", path, "abc")
            self.assertEqual(1, code)
            self.assertIn("Ambiguous ID prefix", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(2, content.count("done:2026-09-01"))

    def test_missing_id_fails_loudly(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[x] T Task id:t1 done:2026-09-01\n")
            stdout, stderr, code = run_cli("reopen", path, "nonexistent")
            self.assertEqual(1, code)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("done:2026-09-01", content)

    def test_selects_by_line(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[x] T First id:t1 done:2026-09-01\n[ ] T Second id:t2 project:home\n",
            )
            stdout, stderr, code = run_cli("reopen", path, "--line", "1")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertTrue(lines[0].startswith("[ ] T First"))

    def test_selects_by_text(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[x] T Buy_milk id:t1 done:2026-09-01\n"
                "[ ] T Walk_dog id:t2 project:home\n",
            )
            stdout, stderr, code = run_cli("reopen", path, "--text", "Buy")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertTrue(lines[0].startswith("[ ] T Buy_milk"))

    def test_dry_run_reports_without_writing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[x] T Task id:t1 done:2026-09-01 project:home\n"
            )
            stdout, stderr, code = run_cli("reopen", path, "t1", "--dry-run")
            self.assertEqual(0, code, stderr)
            self.assertIn("[dry-run]", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("done:2026-09-01", content)
            self.assertTrue(content.startswith("[x] T Task"))

    def test_reopened_item_passes_check(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[x] T Task id:t1 done:2026-09-01 project:home\n"
            )
            stdout, stderr, code = run_cli("reopen", path, "t1")
            self.assertEqual(0, code, stderr)
            stdout, stderr, code = run_cli("check", path)
            self.assertEqual(0, code, stderr)
            self.assertIn("OK: 2 item(s)", stdout)


class LifeTxtDueCliTests(unittest.TestCase):
    """Covers #666: `lifetxt due` sets, replaces, or clears due:.

    Includes #667's relative-date shorthand (today/tomorrow/+Nd/...),
    resolved through the exact same lifetxt.shorthand.resolve_date_token
    quick's --due/--do/--until flags already use."""

    def _write(self, temp_dir, source):
        path = os.path.join(temp_dir, "life.txt")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(source)
        return path

    def test_shorthand_today_resolves_to_the_workspace_aware_current_date(self):
        import datetime as dt

        today_iso = dt.date.today().isoformat()
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1\n")
            stdout, stderr, code = run_cli("due", path, "t1", "today")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:%s" % today_iso, content)

    def test_shorthand_tomorrow_resolves_to_the_next_calendar_date(self):
        import datetime as dt

        tomorrow_iso = (dt.date.today() + dt.timedelta(days=1)).isoformat()
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1\n")
            stdout, stderr, code = run_cli("due", path, "t1", "tomorrow")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:%s" % tomorrow_iso, content)

    def test_shorthand_offset_resolves_deterministically(self):
        import datetime as dt

        expected_iso = (dt.date.today() + dt.timedelta(days=3)).isoformat()
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1\n")
            stdout, stderr, code = run_cli("due", path, "t1", "+3d")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:%s" % expected_iso, content)

    def test_explicit_iso_date_is_unaffected_by_shorthand_resolution(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1\n")
            stdout, stderr, code = run_cli("due", path, "t1", "2026-12-25")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:2026-12-25", content)

    def test_unrecognized_shorthand_fails_with_actionable_guidance(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1 due:2026-01-01\n")
            stdout, stderr, code = run_cli("due", path, "t1", "next monday-ish")
            self.assertEqual(1, code)
            self.assertIn("is not a date", stderr)
            self.assertIn("today", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:2026-01-01", content)

    def test_sets_due_on_an_item_with_none(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1 project:home\n")
            stdout, stderr, code = run_cli("due", path, "t1", "2026-09-07")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:2026-09-07", content)
            self.assertIn("project:home", content)

    def test_replaces_an_existing_due(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1 due:2026-01-01\n")
            stdout, stderr, code = run_cli("due", path, "t1", "2026-09-07")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:2026-09-07", content)
            self.assertNotIn("due:2026-01-01", content)

    def test_clear_removes_due(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir, "[ ] T Task id:t1 due:2026-09-07 project:home\n"
            )
            stdout, stderr, code = run_cli("due", path, "t1", "--clear")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertNotIn("due:", content)
            self.assertIn("project:home", content)

    def test_clear_on_item_with_no_due_is_a_noop(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1 project:home\n")
            stdout, stderr, code = run_cli("due", path, "t1", "--clear")
            self.assertEqual(0, code, stderr)
            self.assertIn("No due:", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual("[ ] T Task id:t1 project:home\n", content)

    def test_date_and_clear_together_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1\n")
            stdout, stderr, code = run_cli("due", path, "t1", "2026-09-07", "--clear")
            self.assertEqual(1, code)
            self.assertIn("either a date or --clear", stderr)

    def test_no_date_and_no_clear_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1\n")
            stdout, stderr, code = run_cli("due", path, "t1")
            self.assertEqual(1, code)
            self.assertIn("Specify a due date", stderr)

    def test_invalid_date_is_rejected_before_any_write(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1 due:2026-01-01\n")
            stdout, stderr, code = run_cli("due", path, "t1", "not-a-date")
            self.assertEqual(1, code)
            self.assertIn("is not a date", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:2026-01-01", content)

    def test_resolves_by_unique_id_prefix(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[ ] T First id:abc123def456\n[ ] T Second id:xyz789ghi000\n",
            )
            stdout, stderr, code = run_cli("due", path, "abc1", "2026-09-07")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            self.assertIn("due:2026-09-07", lines[0])
            self.assertNotIn("due:", lines[1])

    def test_ambiguous_id_prefix_fails_without_mutation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(
                temp_dir,
                "[ ] T First id:abc123def456\n[ ] T Second id:abc999xyz000\n",
            )
            stdout, stderr, code = run_cli("due", path, "abc", "2026-09-07")
            self.assertEqual(1, code)
            self.assertIn("Ambiguous ID prefix", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertNotIn("due:", content)

    def test_missing_id_fails_loudly(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1\n")
            stdout, stderr, code = run_cli("due", path, "nope", "2026-09-07")
            self.assertEqual(1, code)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertNotIn("due:", content)

    def test_dry_run_reports_without_writing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1\n")
            stdout, stderr, code = run_cli("due", path, "t1", "2026-09-07", "--dry-run")
            self.assertEqual(0, code, stderr)
            self.assertIn("due:2026-09-07", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertNotIn("due:", content)

    def test_updated_item_passes_check(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "[ ] T Task id:t1\n")
            stdout, stderr, code = run_cli("due", path, "t1", "2026-09-07")
            self.assertEqual(0, code, stderr)
            stdout, stderr, code = run_cli("check", path)
            self.assertEqual(0, code, stderr)
            self.assertIn("OK: 2 item(s)", stdout)


class LifeTxtDoneHabitCliTests(unittest.TestCase):
    def test_done_habit_appends_log_and_keeps_status_open(self):
        source = "[ ] H Exercise repeat:daily project:health id:h1\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli("done", path, "h1", "--date", "2026-06-01")
            self.assertEqual(0, code, stderr)
            self.assertIn("Logged:", stdout)
            self.assertIn("streak: 1 day(s)", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("[ ] H Exercise", content)
            self.assertIn("done:2026-06-01", content)

    def test_done_habit_accumulates_multiple_dates_and_streak(self):
        source = "[ ] H Exercise repeat:daily project:health id:h1\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            run_cli("done", path, "h1", "--date", "2026-06-01")
            run_cli("done", path, "h1", "--date", "2026-06-02")
            stdout, stderr, code = run_cli("done", path, "h1", "--date", "2026-06-03")
            self.assertEqual(0, code, stderr)
            self.assertIn("streak: 3 day(s)", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("done:2026-06-01", content)
            self.assertIn("done:2026-06-02", content)
            self.assertIn("done:2026-06-03", content)

    def test_done_habit_same_day_duplicate_fails_loud(self):
        source = "[ ] H Exercise repeat:daily id:h1 done:2026-06-01\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli("done", path, "h1", "--date", "2026-06-01")
            self.assertEqual(1, code)
            self.assertIn("already has done:2026-06-01", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(source, content)

    def test_done_habit_same_day_duplicate_with_force_succeeds(self):
        source = "[ ] H Exercise repeat:daily id:h1 done:2026-06-01\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli(
                "done", path, "h1", "--date", "2026-06-01", "--force"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(2, content.count("done:2026-06-01"))


class LifeTxtCompleteCliTests(unittest.TestCase):
    def test_complete_repeat_task_marks_done_and_materializes_next(self):
        source = "[ ] T Water_plants repeat:daily due:2026-07-01 project:home id:t1\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli(
                "complete", path, "t1", "--date", "2026-07-08"
            )
            self.assertEqual(0, code, stderr)
            self.assertIn("Completed:", stdout)
            self.assertIn("Next:", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            lines = [
                line
                for line in content.splitlines()
                if line.strip() and "record:item_event" not in line
            ]
            self.assertEqual(2, len(lines))
            self.assertIn("[x] T Water_plants", lines[0])
            self.assertIn("done:2026-07-08", lines[0])
            self.assertIn("[ ] T Water_plants", lines[1])
            self.assertIn("due:2026-07-02", lines[1])
            self.assertNotIn("done:", lines[1])

    def test_complete_next_occurrence_gets_a_fresh_unique_id(self):
        source = "[ ] T Water_plants repeat:daily due:2026-07-01 id:t1\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            run_cli("complete", path, "t1", "--date", "2026-07-08")
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(1, content.count("id:t1"))

    def test_complete_no_repeat_behaves_like_done(self):
        source = "[ ] T Standalone due:2026-07-05 id:p1\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli(
                "complete", path, "p1", "--date", "2026-07-08"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            lines = [
                line
                for line in content.splitlines()
                if line.strip() and "record:item_event" not in line
            ]
            self.assertEqual(1, len(lines))
            self.assertIn("[x] T Standalone", lines[0])

    def test_complete_series_ended_no_new_occurrence(self):
        source = "[ ] T Series repeat:daily until:2026-07-08 due:2026-07-08 id:s1\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli(
                "complete", path, "s1", "--date", "2026-07-08"
            )
            self.assertEqual(0, code, stderr)
            self.assertIn("series ended", stdout.lower())
            with open(path, encoding="utf-8") as f:
                content = f.read()
            lines = [
                line
                for line in content.splitlines()
                if line.strip() and "record:item_event" not in line
            ]
            self.assertEqual(1, len(lines))
            self.assertIn("[x] T Series", lines[0])

    def test_complete_missing_due_with_repeat_base_due_fails_loud(self):
        source = "[ ] T NoDue repeat:daily id:s2\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli("complete", path, "s2")
            self.assertEqual(1, code)
            self.assertIn("repeat_base:due requires", stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(source, content)

    def test_complete_byday_rule_materializes_the_next_weekday(self):
        # 2026-07-06 is a Monday, so the next occurrence of MO,WE,FR is the
        # Wednesday. This used to be refused outright.
        source = '[ ] T ByDay repeat:"RRULE:FREQ=WEEKLY;BYDAY=MO,WE,FR" due:2026-07-06 id:s3\n'
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli("complete", path, "s3")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:2026-07-08", content)

    def test_complete_positional_byday_rule_materializes_correctly(self):
        # First Monday of August 2026 is the 3rd; of September, the 7th.
        source = (
            '[ ] T Board repeat:"RRULE:FREQ=MONTHLY;BYDAY=1MO" due:2026-08-03 id:s4\n'
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli("complete", path, "s4")
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:2026-09-07", content)

    def test_complete_repeat_base_done_anchors_on_completion_date(self):
        source = "[ ] T DoneBased repeat:weekly repeat_base:done id:d1\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli(
                "complete", path, "d1", "--date", "2026-07-08"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("due:2026-07-15", content)

    def test_complete_already_done_no_rewrite(self):
        source = "[x] T Done_task repeat:daily due:2026-07-01 id:t1 done:2026-07-01\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli("complete", path, "t1")
            self.assertEqual(0, code, stderr)
            self.assertIn("Already done", stdout)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(source, content)

    def test_complete_dry_run_does_not_write(self):
        source = "[ ] T Water_plants repeat:daily due:2026-07-01 id:t1\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(source)
            stdout, stderr, code = run_cli(
                "complete", path, "t1", "--date", "2026-07-08", "--dry-run"
            )
            self.assertEqual(0, code, stderr)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(source, content)


class LifeTxtSummaryCliTests(unittest.TestCase):
    SOURCE_TEXT = (
        "[ ] T Buy_milk id:t001 due:2026-06-01\n"
        "[x] T Clean_house id:t002 done:2026-06-02\n"
        "[N] N A_note\n"
    )

    def test_summary_text_output(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.SOURCE_TEXT)
            stdout, stderr, code = run_cli("summary", path)
            self.assertEqual(0, code, stderr)
            self.assertIn("Items:", stdout)
            self.assertIn("3", stdout)
            self.assertIn("Lines:", stdout)

    def test_summary_json_output(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.SOURCE_TEXT)
            stdout, stderr, code = run_cli("summary", path, "--format", "json")
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertEqual(3, data["item_count"])
            self.assertEqual(3, data["line_count"])
            self.assertIn("type_counts", data)
            self.assertIn("status_counts", data)

    def test_summary_counts_by_type(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.SOURCE_TEXT)
            stdout, stderr, code = run_cli("summary", path, "--format", "json")
            data = json.loads(stdout)
            self.assertEqual(2, data["type_counts"].get("T", 0))
            self.assertEqual(1, data["type_counts"].get("N", 0))

    def test_summary_counts_ids(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.SOURCE_TEXT)
            stdout, stderr, code = run_cli("summary", path, "--format", "json")
            data = json.loads(stdout)
            self.assertEqual(2, data["ids_present"])
            self.assertEqual(1, data["ids_missing"])

    def test_summary_date_range(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(self.SOURCE_TEXT)
            stdout, stderr, code = run_cli("summary", path, "--format", "json")
            data = json.loads(stdout)
            self.assertEqual("2026-06-01", data["date_min"])
            self.assertEqual("2026-06-02", data["date_max"])

    def test_summary_empty_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write("")
            stdout, stderr, code = run_cli("summary", path, "--format", "json")
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertEqual(0, data["item_count"])
            self.assertEqual(0, data["line_count"])


class LifeTxtDoneEdgeCaseTests(unittest.TestCase):
    SOURCE = "[ ] T Buy_milk id:t001\n[ ] T Clean_house id:t002\n"

    def test_done_text_no_match_exits_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.SOURCE)
            stdout, stderr, code = run_cli(
                "done", path, "--text", "xyz_nonexistent_999"
            )
            self.assertEqual(1, code)
            self.assertIn("xyz_nonexistent_999", stderr)

    def test_done_line_on_blank_exits_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T First_item\n\n[ ] T Third_item\n")
            stdout, stderr, code = run_cli("done", path, "--line", "2")
            self.assertEqual(1, code)

    def test_done_no_args_exits_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.SOURCE)
            stdout, stderr, code = run_cli("done", path)
            self.assertEqual(1, code)


class LifeTxtSummaryEdgeCaseTests(unittest.TestCase):
    def test_summary_multi_file_returns_array(self):
        with tempfile.TemporaryDirectory() as tmp:
            path1 = os.path.join(tmp, "a.txt")
            path2 = os.path.join(tmp, "b.txt")
            with open(path1, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_A id:A001\n")
            with open(path2, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_B id:B001\n")
            stdout, stderr, code = run_cli("summary", path1, path2, "--format", "json")
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertIsInstance(data, list)
            self.assertEqual(2, len(data))
            sources = [d["source"] for d in data]
            self.assertIn(path1, sources)
            self.assertIn(path2, sources)

    def test_summary_pretty_indents_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_one\n")
            stdout, stderr, code = run_cli(
                "summary", path, "--format", "json", "--pretty"
            )
            self.assertEqual(0, code, stderr)
            self.assertIn("  ", stdout)
            data = json.loads(stdout)
            self.assertIn("item_count", data)

    def test_summary_single_file_returns_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_one\n")
            stdout, stderr, code = run_cli("summary", path, "--format", "json")
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertIsInstance(data, dict)
            self.assertIn("item_count", data)


class LifeTxtIcsImportCliTests(unittest.TestCase):
    def test_import_ics_cli_converts_google_event(self):
        ics = (
            "BEGIN:VCALENDAR\n"
            "BEGIN:VEVENT\n"
            "UID:event-1@example.com\n"
            "SUMMARY:Research Meeting\n"
            "DTSTART;TZID=Asia/Tokyo:20260608T130000\n"
            "DTEND;TZID=Asia/Tokyo:20260608T143000\n"
            "LOCATION:Meeting Room A\n"
            "DESCRIPTION:Bring outline\n"
            "ORGANIZER;CN=Prof. Smith:mailto:prof@example.com\n"
            "ATTENDEE;CN=Alice:mailto:alice@example.com\n"
            "ATTENDEE:mailto:bob@example.com\n"
            "URL:https://example.com/meet\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )

        stdout, stderr, code = run_cli(
            "import-ics",
            "--project",
            "research",
            "--tag",
            "imported",
            input_text=ics,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            '[ ] E "Research Meeting" id:event-1@example.com '
            "source:ics uid:event-1@example.com "
            "from:2026-06-08T13:00 to:2026-06-08T14:30 "
            'loc:"Meeting Room A" note:"Bring outline" '
            "url:https://example.com/meet "
            'owner:"Prof. Smith" attendee:Alice attendee:bob@example.com '
            "project:research tag:imported\n",
            normalize_newlines(stdout),
        )

    def test_import_ics_cli_converts_multi_day_all_day_event(self):
        ics = (
            "BEGIN:VCALENDAR\n"
            "BEGIN:VEVENT\n"
            "UID:all-day@example.com\n"
            "SUMMARY:Conference\n"
            "DTSTART;VALUE=DATE:20260608\n"
            "DTEND;VALUE=DATE:20260610\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )

        stdout, stderr, code = run_cli("import-ics", input_text=ics)

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            "[ ] E Conference id:all-day@example.com "
            "source:ics uid:all-day@example.com "
            "on:2026-06-08 on:2026-06-09\n",
            normalize_newlines(stdout),
        )

    def test_import_ics_cli_preserves_cancelled_recurring_categories(self):
        ics = (
            "BEGIN:VCALENDAR\n"
            "BEGIN:VEVENT\n"
            "UID:cancel@example.com\n"
            "SUMMARY:Canceled\n"
            "STATUS:CANCELLED\n"
            "DTSTART:20260608T130000\n"
            "RRULE:FREQ=WEEKLY;INTERVAL=1\n"
            "CATEGORIES:work,important\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )

        stdout, stderr, code = run_cli("import-ics", input_text=ics)

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            "[-] E Canceled id:cancel@example.com source:ics uid:cancel@example.com "
            "from:2026-06-08T13:00 "
            "repeat:RRULE:FREQ=WEEKLY;INTERVAL=1 "
            "tag:work tag:important reason:canceled\n",
            normalize_newlines(stdout),
        )

    def test_import_ics_cli_maps_tentative_status(self):
        ics = (
            "BEGIN:VCALENDAR\n"
            "BEGIN:VEVENT\n"
            "UID:tentative@example.com\n"
            "SUMMARY:Tentative\n"
            "STATUS:TENTATIVE\n"
            "DTSTART:20260608T130000\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )

        stdout, stderr, code = run_cli("import-ics", input_text=ics)

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            "[?] E Tentative id:tentative@example.com source:ics uid:tentative@example.com "
            "from:2026-06-08T13:00\n",
            normalize_newlines(stdout),
        )

    def test_import_ics_cli_appends_to_output_file(self):
        ics = (
            "BEGIN:VCALENDAR\n"
            "BEGIN:VEVENT\n"
            "UID:event@example.com\n"
            "SUMMARY:Review\n"
            "DTSTART:20260608T100000\n"
            "DTEND:20260608T103000\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "calendar.ics")
            output_path = os.path.join(temp_dir, "life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(ics)
            with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("# existing")

            stdout, stderr, code = run_cli(
                "import-ics",
                input_path,
                "-o",
                output_path,
                "--append",
            )

            self.assertEqual("", stdout)
            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            with open(output_path, "r", encoding="utf-8") as handle:
                self.assertEqual(
                    "# existing\n"
                    "[ ] E Review id:event@example.com "
                    "source:ics uid:event@example.com "
                    "from:2026-06-08T10:00 to:2026-06-08T10:30\n",
                    handle.read(),
                )

    def test_import_ics_markdown_preset_converts_task_list(self):
        stdout, stderr, code = run_cli(
            "import-ics",
            "--preset",
            "markdown",
            "--project",
            "inbox",
            "--tag",
            "imported",
            input_text="- [ ] Review docs\n",
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            "[ ] T Review_docs source:markdown project:inbox tag:imported\n",
            normalize_newlines(stdout),
        )

    def test_import_ics_todoist_preset_converts_csv(self):
        csv_text = (
            "ID,Content,Project,Description,Date,Priority,Labels,Completed\n"
            '123,Write docs,Docs,Use spec,2026-06-12,4,"writing,docs",\n'
        )

        stdout, stderr, code = run_cli(
            "import-ics", "--preset", "todoist", input_text=csv_text
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            "[ ] T Write_docs source:todoist uid:123 id:todoist-123 project:Docs "
            'note:"Use spec" due:2026-06-12 priority:A tag:writing tag:docs\n',
            normalize_newlines(stdout),
        )

    def test_import_ics_github_preset_converts_issues_json(self):
        issues = [
            {
                "number": 42,
                "title": "Fix import",
                "state": "closed",
                "body": "Handle edge case",
                "html_url": "https://github.com/example/repo/issues/42",
                "user": {"login": "alice"},
                "assignees": [{"login": "bob"}],
                "labels": [{"name": "bug"}, {"name": "cli"}],
                "created_at": "2026-06-01T10:20:30Z",
                "updated_at": "2026-06-02T11:00:00Z",
                "closed_at": "2026-06-03T12:00:00Z",
            },
            {
                "number": 43,
                "title": "Skip PR",
                "state": "open",
                "pull_request": {},
            },
        ]

        stdout, stderr, code = run_cli(
            "import-ics",
            "--preset",
            "github",
            "--project",
            "repo",
            input_text=json.dumps(issues),
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            "[x] T Fix_import source:github id:github-42 ref:github-42 "
            "url:https://github.com/example/repo/issues/42 project:repo "
            'note:"Handle edge case" owner:alice assignee:bob tag:bug tag:cli '
            "created:2026-06-01T10:20 updated:2026-06-02T11:00 done:2026-06-03T12:00\n",
            normalize_newlines(stdout),
        )


class LifeTxtImportCliTests(unittest.TestCase):
    """`import` is a routing-only dispatcher over `import-ics` (#593): every
    case here is checked for byte-for-byte parity against the equivalent
    `import-ics --preset ...` invocation, the actual authoritative
    implementation, rather than asserting a second copy of the expected
    conversion output."""

    ICS_TEXT = (
        "BEGIN:VCALENDAR\n"
        "BEGIN:VEVENT\n"
        "UID:event-1@example.com\n"
        "SUMMARY:Research Meeting\n"
        "DTSTART:20260608T130000\n"
        "DTEND:20260608T143000\n"
        "END:VEVENT\n"
        "END:VCALENDAR\n"
    )
    MARKDOWN_TEXT = "- [ ] Review docs\n"
    TODOIST_CSV_TEXT = (
        "ID,Content,Project,Description,Date,Priority,Labels,Completed\n"
        '123,Write docs,Docs,Use spec,2026-06-12,4,"writing,docs",\n'
    )
    GITHUB_JSON_TEXT = json.dumps(
        [{"number": 42, "title": "Fix import", "state": "open"}]
    )

    def _write(self, temp_dir, name, text):
        path = os.path.join(temp_dir, name)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        return path

    def test_import_infers_ics_preset_from_extension(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "calendar.ics", self.ICS_TEXT)
            expected_stdout, _stderr, expected_code = run_cli(
                "import-ics", path, "--preset", "ics"
            )
            stdout, stderr, code = run_cli("import", path)
            self.assertEqual(0, code, stderr)
            self.assertEqual(expected_code, code)
            self.assertEqual(expected_stdout, stdout)
            self.assertIn("Research Meeting", stdout)

    def test_import_infers_markdown_preset_from_extension(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "tasks.md", self.MARKDOWN_TEXT)
            expected_stdout, _stderr, _code = run_cli(
                "import-ics", path, "--preset", "markdown"
            )
            stdout, stderr, code = run_cli("import", path)
            self.assertEqual(0, code, stderr)
            self.assertEqual(expected_stdout, stdout)
            self.assertIn("Review_docs", stdout)

    def test_import_infers_markdown_preset_for_the_markdown_extension_variant(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "tasks.markdown", self.MARKDOWN_TEXT)
            stdout, stderr, code = run_cli("import", path)
            self.assertEqual(0, code, stderr)
            self.assertIn("Review_docs", stdout)

    def test_import_delegates_to_the_todoist_preset_explicitly(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "todoist_export.csv", self.TODOIST_CSV_TEXT)
            expected_stdout, _stderr, _code = run_cli(
                "import-ics", path, "--preset", "todoist"
            )
            stdout, stderr, code = run_cli("import", path, "--preset", "todoist")
            self.assertEqual(0, code, stderr)
            self.assertEqual(expected_stdout, stdout)
            self.assertIn("Write_docs", stdout)

    def test_import_delegates_to_the_github_preset_explicitly(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "github_issues.json", self.GITHUB_JSON_TEXT)
            expected_stdout, _stderr, _code = run_cli(
                "import-ics", path, "--preset", "github"
            )
            stdout, stderr, code = run_cli("import", path, "--preset", "github")
            self.assertEqual(0, code, stderr)
            self.assertEqual(expected_stdout, stdout)
            self.assertIn("Fix_import", stdout)

    def test_import_refuses_an_ambiguous_csv_input_without_a_preset(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "todoist_export.csv", self.TODOIST_CSV_TEXT)
            stdout, stderr, code = run_cli("import", path)
            self.assertEqual(1, code)
            self.assertIn("--preset", stderr)
            self.assertIn("todoist_export.csv", stderr)

    def test_import_refuses_an_ambiguous_json_input_without_a_preset(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write(temp_dir, "github_issues.json", self.GITHUB_JSON_TEXT)
            stdout, stderr, code = run_cli("import", path)
            self.assertEqual(1, code)
            self.assertIn("--preset", stderr)

    def test_import_from_stdin_requires_an_explicit_preset(self):
        stdout, stderr, code = run_cli("import", input_text=self.ICS_TEXT)
        self.assertEqual(1, code)
        self.assertIn("--preset", stderr)

    def test_import_help_lists_the_supported_presets(self):
        stdout, stderr, code = run_cli("import", "--help")
        self.assertEqual(0, code, stderr)
        self.assertIn("ics", stdout)
        self.assertIn("markdown", stdout)
        self.assertIn("todoist", stdout)
        self.assertIn("github", stdout)

    def test_existing_import_ics_command_is_unaffected(self):
        stdout, stderr, code = run_cli("import-ics", input_text=self.ICS_TEXT)
        self.assertEqual(0, code, stderr)
        self.assertIn("Research Meeting", stdout)


class LifeTxtIcsSyncCliTests(unittest.TestCase):
    def test_sync_ics_cli_reads_url_env_and_writes_generated_file(self):
        ics = (
            "BEGIN:VCALENDAR\n"
            "BEGIN:VEVENT\n"
            "UID:sync-event@example.com\n"
            "SUMMARY:Synced Event\n"
            "DTSTART:20260608T100000\n"
            "DTEND:20260608T103000\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "calendar.ics")
            output_path = os.path.join(temp_dir, "generated", "generated.life.txt")
            cache_dir = os.path.join(temp_dir, "cache")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(ics)

            stdout, stderr, code = run_cli(
                "sync-ics",
                "--url-env",
                "LIFETXT_TEST_ICS",
                "-o",
                output_path,
                "--cache-dir",
                cache_dir,
                "--tag",
                "google",
                env_update={"LIFETXT_TEST_ICS": Path(input_path).as_uri()},
            )

            self.assertEqual("", stdout)
            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            with open(output_path, "r", encoding="utf-8") as handle:
                self.assertEqual(
                    '[ ] E "Synced Event" id:sync-event@example.com '
                    "source:ics uid:sync-event@example.com "
                    "from:2026-06-08T10:00 to:2026-06-08T10:30 tag:google\n",
                    handle.read(),
                )
            self.assertEqual(1, len(os.listdir(cache_dir)))

    def test_sync_ics_cli_dry_run_does_not_write_output_or_cache(self):
        ics = (
            "BEGIN:VCALENDAR\n"
            "BEGIN:VEVENT\n"
            "UID:dry-run@example.com\n"
            "SUMMARY:Dry Run\n"
            "DTSTART:20260608T100000\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "calendar.ics")
            output_path = os.path.join(temp_dir, "generated.life.txt")
            cache_dir = os.path.join(temp_dir, "cache")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(ics)

            stdout, stderr, code = run_cli(
                "sync-ics",
                "--url",
                Path(input_path).as_uri(),
                "-o",
                output_path,
                "--cache-dir",
                cache_dir,
                "--dry-run",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertEqual(
                '[ ] E "Dry Run" id:dry-run@example.com source:ics uid:dry-run@example.com '
                "from:2026-06-08T10:00\n",
                normalize_newlines(stdout),
            )
            self.assertFalse(os.path.exists(output_path))
            self.assertFalse(os.path.exists(cache_dir))

    def test_sync_ics_merge_existing_updates_preserves_comments_and_soft_deletes(self):
        ics = (
            "BEGIN:VCALENDAR\n"
            "BEGIN:VEVENT\n"
            "UID:keep@example.com\n"
            "SUMMARY:Updated Event\n"
            "DTSTART:20260608T100000\n"
            "END:VEVENT\n"
            "BEGIN:VEVENT\n"
            "UID:new@example.com\n"
            "SUMMARY:New Event\n"
            "DTSTART:20260609T110000\n"
            "END:VEVENT\n"
            "END:VCALENDAR\n"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "calendar.ics")
            output_path = os.path.join(temp_dir, "generated.life.txt")
            with open(input_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(ics)
            with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(
                    "# generated calendar\n"
                    "[ ] E Old_Event id:keep@example.com source:ics uid:keep@example.com from:2026-06-01T09:00\n"
                    "[ ] E Gone_Event id:gone@example.com source:ics uid:gone@example.com from:2026-06-01T10:00\n"
                    "# keep this comment\n"
                )

            stdout, stderr, code = run_cli(
                "sync-ics",
                "--url",
                Path(input_path).as_uri(),
                "-o",
                output_path,
                "--merge-existing",
                "--soft-delete-missing",
            )

            self.assertEqual("", stdout)
            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            content = Path(output_path).read_text(encoding="utf-8")
            self.assertIn("# generated calendar", content)
            self.assertIn("# keep this comment", content)
            self.assertIn(
                '[ ] E "Updated Event" id:keep@example.com source:ics uid:keep@example.com from:2026-06-08T10:00',
                content,
            )
            self.assertIn(
                "[-] E Gone_Event id:gone@example.com source:ics uid:gone@example.com "
                "from:2026-06-01T10:00 reason:missing_from_feed",
                content,
            )
            self.assertIn(
                '[ ] E "New Event" id:new@example.com source:ics uid:new@example.com from:2026-06-09T11:00',
                content,
            )

    def test_sync_ics_cli_requires_source(self):
        stdout, stderr, code = run_cli("sync-ics")

        self.assertEqual("", stdout)
        self.assertEqual(1, code)
        self.assertIn("Specify at least one --url or --url-env.", stderr)


class LifeTxtIdDiagnosticsTests(unittest.TestCase):
    def test_ids_cli_text_reports_duplicates_and_missing_ids(self):
        text = "[ ] T First id:task_001\n[ ] T Second id:task_001\n[ ] N Missing\n"

        stdout, stderr, code = run_cli("ids", input_text=text)

        self.assertEqual(0, code)
        self.assertIn(
            "ID audit (id): 3 item(s), 1 id(s), 1 duplicate id(s), 1 missing id item(s)",
            stdout,
        )
        self.assertIn("Duplicate IDs:", stdout)
        self.assertIn("task_001", stdout)
        self.assertIn("Missing IDs:", stdout)
        self.assertIn("Missing", stdout)
        self.assertIn("WARNING W213", stderr)

    def test_ids_cli_json_missing_only(self):
        text = "[ ] T First id:task_001\n[ ] T Missing\n"

        stdout, stderr, code = run_cli(
            "ids",
            "--only",
            "missing",
            "--format",
            "json",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        self.assertEqual("id", data["key"])
        self.assertEqual(1, data["missing_count"])
        self.assertEqual("Missing", data["missing"][0]["title"])

    def test_ids_cli_cross_file_duplicate_shows_marker_and_count(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "a.life.txt")
            second_path = os.path.join(temp_dir, "b.life.txt")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Alpha id:dup_001\n")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Beta id:dup_001\n")

            stdout, stderr, code = run_cli("ids", first_path, second_path)

            self.assertEqual(0, code)
            self.assertIn("1 cross-file", stdout)
            self.assertIn("dup_001*", stdout)
            self.assertIn("* = duplicate spans multiple files", stdout)

    def test_ids_cli_cross_file_duplicate_json_includes_count_and_flag(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "a.life.txt")
            second_path = os.path.join(temp_dir, "b.life.txt")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Alpha id:dup_001\n")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Beta id:dup_001\n")

            stdout, stderr, code = run_cli(
                "ids", first_path, second_path, "--format", "json"
            )

            self.assertEqual(0, code)
            data = json.loads(stdout)
            self.assertEqual(1, data["cross_file_duplicate_count"])
            self.assertEqual(1, len(data["cross_file_duplicates"]))
            self.assertEqual("dup_001", data["cross_file_duplicates"][0]["id"])
            self.assertTrue(data["cross_file_duplicates"][0]["cross_file"])

    def test_ids_cli_same_file_duplicate_no_cross_file_marker(self):
        text = "[ ] T First id:task_001\n[ ] T Second id:task_001\n"

        stdout, stderr, code = run_cli("ids", input_text=text)

        self.assertEqual(0, code)
        self.assertNotIn("cross-file", stdout)
        self.assertNotIn("*", stdout)

    def test_ids_assign_dry_run_does_not_modify_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            text = "[ ] T Missing\n"
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)

            stdout, stderr, code = run_cli("ids", path, "--assign", "--dry-run")

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("Planned ID assignments: 1 item(s)", stdout)
            self.assertRegex(stdout, r"task_\d{14}")
            with open(path, "r", encoding="utf-8") as handle:
                self.assertEqual(text, handle.read())

    def test_ids_assign_writes_ids_and_backup(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Missing\n")

            stdout, stderr, code = run_cli("ids", path, "--assign", "--backup")

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("ID assignments: 1 item(s)", stdout)
            with open(path, "r", encoding="utf-8") as handle:
                self.assertRegex(handle.read(), r"^\[ \] T Missing id:task_\d{14}\n$")
            with open(path + ".bak", "r", encoding="utf-8") as handle:
                self.assertEqual("[ ] T Missing\n", handle.read())

    def test_ids_assign_custom_key_and_prefix(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Missing\n")
                handle.write("[ ] M Ping sender:self recipient:alice\n")

            stdout, stderr, code = run_cli(
                "ids",
                path,
                "--assign",
                "--key",
                "uid",
                "--prefix",
                "item",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("ID assignments: 2 item(s)", stdout)
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            self.assertRegex(text, r"^\[ \] T Missing uid:item_\d{14}\n")
            self.assertRegex(
                text,
                r"\[ \] M Ping sender:self recipient:alice uid:item_\d{14}_2\n$",
            )

    def test_check_cli_warns_for_cross_file_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "first.life.txt")
            second_path = os.path.join(temp_dir, "second.life.txt")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First id:task_001\n")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Second id:task_001\n")

            stdout, stderr, code = run_cli("check", first_path, second_path)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("WARNING W213", stdout)
            self.assertIn("Duplicate id:task_001", stdout)
            self.assertIn("first.life.txt:1", stdout)

    def test_check_cli_filters_diagnostics_by_code_severity_and_category(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First id:task_001 parent:missing from:not-a-date\n")
                handle.write("[ ] T Second id:task_001\n")

            stdout, stderr, code = run_cli("check", path, "--code", "W213")

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("WARNING W213", stdout)
            self.assertNotIn("WARNING W202", stdout)
            self.assertNotIn("WARNING W215", stdout)

            stdout, stderr, code = run_cli(
                "check",
                path,
                "--severity",
                "warning",
                "--category",
                "reference",
                "--format",
                "json",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            data = json.loads(stdout)
            self.assertEqual(["W215"], [entry["code"] for entry in data])
            self.assertEqual(["reference"], [entry["category"] for entry in data])

    def test_check_cli_filter_exit_code_uses_matching_diagnostics_only(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Broken Title due:2026-06-12\n")

            stdout, stderr, code = run_cli("check", path, "--severity", "warning")

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("0 matching diagnostic", stdout)

    def test_webapp_read_life_inputs_warns_for_cross_file_duplicate_ids(self):
        from lifetxt import webapp

        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "first.life.txt")
            second_path = os.path.join(temp_dir, "second.life.txt")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First id:task_001\n")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Second id:task_001\n")

            _items, diagnostics = webapp.read_life_inputs([first_path, second_path])

            duplicate_warnings = [d for d in diagnostics if d.code == "W213"]
            self.assertEqual(1, len(duplicate_warnings))
            self.assertEqual(second_path, duplicate_warnings[0].source)
            self.assertIn("Duplicate id:task_001", duplicate_warnings[0].message)


class LifeTxtNotifyTests(unittest.TestCase):
    def test_notification_records_for_recipient(self):
        from lifetxt.notifier import notification_records

        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_at:2026-06-06T09:00 note:hello\n"
            "[ ] M Other id:msg_002 sender:bob recipient:alice "
            "notify_at:2026-06-06T09:00\n"
            "[x] M Done id:msg_003 sender:bob recipient:self "
            "notify_at:2026-06-06T09:00 done:2026-06-06T09:01\n"
        )
        items, diagnostics = parse_text(text)
        self.assertFalse(any(d.severity == "error" for d in diagnostics))

        records = notification_records(
            items,
            recipient="self",
            now=datetime(2026, 6, 6, 9, 0),
        )

        self.assertEqual(1, len(records))
        self.assertEqual("msg_001", records[0]["id"])
        self.assertEqual("Ping", records[0]["title"])
        self.assertEqual("hello", records[0]["body"])

    def test_notification_records_skip_ack_and_future_snooze(self):
        from lifetxt.notifier import notification_records

        text = (
            "[ ] M Acked id:msg_001 sender:bob recipient:self "
            "notify_at:2026-06-06T09:00 ack:2026-06-06T09:01\n"
            "[ ] M Snoozed id:msg_002 sender:bob recipient:self "
            "notify_at:2026-06-06T09:00 snooze_until:2026-06-06T09:30\n"
            "[ ] M Ready id:msg_003 sender:bob recipient:self "
            "notify_at:2026-06-06T09:00 snooze_until:2026-06-06T08:30\n"
        )
        items, diagnostics = parse_text(text)
        self.assertFalse(any(d.severity == "error" for d in diagnostics))

        records = notification_records(
            items,
            recipient="self",
            now=datetime(2026, 6, 6, 9, 0),
        )

        self.assertEqual(["msg_003"], [record["id"] for record in records])

    def test_notification_records_accept_seconds(self):
        from lifetxt.notifier import notification_records

        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_at:2026-06-06T09:00:30\n"
        )
        items, diagnostics = parse_text(text)
        self.assertFalse(any(d.severity == "error" for d in diagnostics))

        records = notification_records(
            items,
            recipient="self",
            now=datetime(2026, 6, 6, 9, 0, 30),
        )

        self.assertEqual(1, len(records))
        self.assertEqual("2026-06-06T09:00:30", records[0]["when"])

    def test_notification_email_body_and_subject(self):
        from lifetxt.notifier import (
            format_notification_email,
            notification_email_subject,
            notification_records,
        )

        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_at:2026-06-06T09:00 body:hello\n"
        )
        items, diagnostics = parse_text(text)
        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        records = notification_records(
            items,
            recipient="self",
            now=datetime(2026, 6, 6, 9, 0),
        )

        body = format_notification_email(records, recipient="self")
        self.assertIn("Recipient: self", body)
        self.assertIn("1. Ping", body)
        self.assertIn("From: bob", body)
        self.assertIn("Body: hello", body)
        self.assertEqual(
            "lifetxt notifications: 1 due message",
            notification_email_subject(records),
        )

    def test_watch_notifications_persists_seen_state(self):
        from lifetxt.notifier import notification_records, watch_notifications

        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_at:2026-06-06T09:00\n"
        )
        items, diagnostics = parse_text(text)
        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        records = notification_records(
            items,
            recipient="self",
            now=datetime(2026, 6, 6, 9, 0),
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = os.path.join(temp_dir, "notifications.json")
            first_output = io.StringIO()
            second_output = io.StringIO()

            watch_notifications(
                lambda: records,
                once=True,
                output=first_output,
                state_file=state_path,
            )
            watch_notifications(
                lambda: records,
                once=True,
                output=second_output,
                state_file=state_path,
            )

            self.assertIn("Ping", first_output.getvalue())
            self.assertEqual("", second_output.getvalue())
            with open(state_path, "r", encoding="utf-8") as handle:
                state = json.load(handle)
            self.assertIn(records[0]["notification_id"], state["seen"])

    def test_watch_notifications_delivers_emitted_records(self):
        from lifetxt.notifier import notification_records, watch_notifications

        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_at:2026-06-06T09:00\n"
        )
        items, diagnostics = parse_text(text)
        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        records = notification_records(
            items,
            recipient="self",
            now=datetime(2026, 6, 6, 9, 0),
        )
        delivered = []

        watch_notifications(
            lambda: records,
            once=True,
            output=io.StringIO(),
            deliver=lambda emitted: delivered.extend(emitted),
        )

        self.assertEqual(["msg_001"], [record["id"] for record in delivered])

    def test_notify_cli_json_output(self):
        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_from:2000-01-01T00:00 notify_to:2999-01-01T00:00 "
            "note:short body:long_message\n"
        )

        stdout, stderr, code = run_cli(
            "notify",
            "--recipient",
            "self",
            "--format",
            "json",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        data = json.loads(stdout)
        self.assertEqual("msg_001", data[0]["id"])
        self.assertEqual("long_message", data[0]["body"])

    def test_notify_cli_email_dry_run(self):
        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_from:2000-01-01T00:00 notify_to:2999-01-01T00:00 "
            "body:hello\n"
        )

        stdout, stderr, code = run_cli(
            "notify",
            "--recipient",
            "self",
            "--email",
            "--email-to",
            "me@example.com",
            "--dry-run",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("[dry-run] Would email 1 notification(s)", stdout)
        self.assertIn("me@example.com", stdout)
        self.assertIn("1. Ping", stdout)
        self.assertIn("Body: hello", stdout)

    def test_notify_cli_email_requires_recipient_address(self):
        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_from:2000-01-01T00:00 notify_to:2999-01-01T00:00\n"
        )

        stdout, stderr, code = run_cli(
            "notify",
            "--recipient",
            "self",
            "--email",
            "--dry-run",
            input_text=text,
        )

        self.assertEqual("", stdout)
        self.assertEqual(1, code)
        self.assertIn("--email-to", stderr)

    def test_notify_cli_email_dry_run_with_smtp_port(self):
        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_from:2000-01-01T00:00 notify_to:2999-01-01T00:00 "
            "body:hello\n"
        )

        stdout, stderr, code = run_cli(
            "notify",
            "--recipient",
            "self",
            "--email",
            "--email-to",
            "me@example.com",
            "--smtp-port",
            "587",
            "--dry-run",
            input_text=text,
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("port 587", stdout)

    def test_notify_cli_email_dry_run_without_smtp_port_omits_port_note(self):
        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_from:2000-01-01T00:00 notify_to:2999-01-01T00:00 "
            "body:hello\n"
        )

        stdout, stderr, code = run_cli(
            "notify",
            "--recipient",
            "self",
            "--email",
            "--email-to",
            "me@example.com",
            "--dry-run",
            input_text=text,
        )

        self.assertEqual(0, code)
        self.assertNotIn("port", stdout)

    def test_notify_cli_invalid_smtp_port_fails_before_dry_run_output(self):
        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_from:2000-01-01T00:00 notify_to:2999-01-01T00:00 "
            "body:hello\n"
        )

        stdout, stderr, code = run_cli(
            "notify",
            "--recipient",
            "self",
            "--email",
            "--email-to",
            "me@example.com",
            "--smtp-port",
            "99999",
            "--dry-run",
            input_text=text,
        )

        self.assertEqual("", stdout)
        self.assertEqual(1, code)
        self.assertIn("SMTP port", stderr)

    def test_notify_email_batch_uses_shared_smtp_transport_with_port(self):
        from lifetxt import cli as lifetxt_cli

        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_at:2026-06-06T09:00 body:hello\n"
        )
        items, diagnostics = parse_text(text)
        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        from lifetxt.notifier import notification_records

        records = notification_records(
            items, recipient="self", now=datetime(2026, 6, 6, 9, 0)
        )
        self.assertEqual(1, len(records))

        args = argparse.Namespace(
            email_to="me@example.com",
            smtp_host_env="H",
            smtp_user_env="U",
            smtp_pass_env="P",
            smtp_port=None,
            email_subject=None,
            dry_run=False,
        )
        smtp_instance = mock.MagicMock()
        smtp_instance.__enter__.return_value = smtp_instance
        output = io.StringIO()
        with mock.patch("smtplib.SMTP", return_value=smtp_instance) as smtp_cls:
            with mock.patch.dict(
                os.environ,
                {"H": "smtp.example.com", "U": "me", "P": "secret"},
                clear=True,
            ):
                result = lifetxt_cli._send_notification_email_batch(
                    records,
                    recipient="self",
                    args=args,
                    email_config={"smtp_port": 587},
                    output=output,
                )
        self.assertTrue(result)
        smtp_cls.assert_called_once_with("smtp.example.com", 587, timeout=10)
        smtp_instance.starttls.assert_called_once()
        smtp_instance.login.assert_called_once_with("me", "secret")
        self.assertIn("Sent notification email to me@example.com", output.getvalue())

    def test_notify_email_batch_without_port_preserves_default_smtplib_call(self):
        from lifetxt import cli as lifetxt_cli

        text = (
            "[ ] M Ping id:msg_001 sender:bob recipient:self "
            "notify_at:2026-06-06T09:00 body:hello\n"
        )
        items, diagnostics = parse_text(text)
        from lifetxt.notifier import notification_records

        records = notification_records(
            items, recipient="self", now=datetime(2026, 6, 6, 9, 0)
        )

        args = argparse.Namespace(
            email_to="me@example.com",
            smtp_host_env="H",
            smtp_user_env="U",
            smtp_pass_env="P",
            smtp_port=None,
            email_subject=None,
            dry_run=False,
        )
        smtp_instance = mock.MagicMock()
        smtp_instance.__enter__.return_value = smtp_instance
        with mock.patch("smtplib.SMTP", return_value=smtp_instance) as smtp_cls:
            with mock.patch.dict(
                os.environ,
                {"H": "smtp.example.com", "U": "me", "P": "secret"},
                clear=True,
            ):
                lifetxt_cli._send_notification_email_batch(
                    records,
                    recipient="self",
                    args=args,
                    email_config={},
                    output=io.StringIO(),
                )
        smtp_cls.assert_called_once_with("smtp.example.com", timeout=10)


class LifeTxtWebConfigAndCheckLineTests(unittest.TestCase):
    def test_check_line_valid_item_returns_ok(self):
        from lifetxt.parser import parse_text as pt

        text = "[ ] T Valid_task due:2026-06-30\n"
        items, diags = pt(text)
        self.assertEqual(1, len(items))
        self.assertFalse(any(d.severity == "error" for d in diags))

    def test_check_line_invalid_item_has_error_diagnostic(self):
        from lifetxt.parser import parse_text as pt

        text = "NOTAVALIDLINE\n"
        items, diags = pt(text)
        self.assertEqual(0, len(items))

    def test_webapp_check_line_function_ok(self):
        from lifetxt.webapp import create_app

        items, diags = parse_text("[ ] T Good_task project:work\n")
        has_error = any(d.severity == "error" for d in diags)
        self.assertFalse(has_error)

    def test_public_git_config_defaults(self):
        from lifetxt.webapp import public_git_config

        result = public_git_config({})
        self.assertFalse(result["enable_api"])
        self.assertTrue(result["ui_poll"])
        self.assertEqual(60, result["ui_poll_seconds"])

    def test_public_web_config_due_soon_days(self):
        from lifetxt.webapp import public_web_config

        result = public_web_config({"web": {"due_soon_days": "7"}})
        self.assertEqual(7, result["due_soon_days"])

    def test_public_web_config_due_soon_days_default(self):
        from lifetxt.webapp import public_web_config

        result = public_web_config({})
        self.assertEqual(3, result["due_soon_days"])

    def test_public_web_config_week_start_default_monday(self):
        from lifetxt.webapp import public_web_config

        result = public_web_config({})
        self.assertEqual("monday", result["week_start"])

    def test_public_web_config_week_start_sunday(self):
        from lifetxt.webapp import public_web_config

        for value in ("sunday", "Sun", "0", "7", "SUNDAY"):
            result = public_web_config({"web": {"week_start": value}})
            self.assertEqual("sunday", result["week_start"], value)

    def test_public_web_config_week_start_invalid_falls_back_to_monday(self):
        from lifetxt.webapp import public_web_config

        result = public_web_config({"web": {"week_start": "friday"}})
        self.assertEqual("monday", result["week_start"])

    def test_config_api_reports_the_workspace_aware_today(self):
        # A CodeX review finding against #658: the Web UI's relative-time
        # display computed instant-based (hour/minute) diffs using the
        # browser's own local clock, disagreeing with the CLI/TUI's
        # date-based, workspace-timezone-aware relative_time(). /api/config
        # now exposes the same timezone_today() the server itself already
        # uses, so relativeTime() in web_assets_js_14.js can align with it.
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.timezone_policy import today as timezone_today
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        response = client.get("/api/config")
        self.assertEqual(200, response.status_code)
        self.assertEqual(timezone_today().isoformat(), response.json()["today"])

    def test_config_api_reuses_shared_status_state_vocabulary(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.presence import COMMON_STATES
        from lifetxt.webapp import create_app

        response = TestClient(create_app(paths=[])).get("/api/config")
        self.assertEqual(200, response.status_code)
        self.assertEqual(list(COMMON_STATES), response.json()["status_states"])

    def test_index_page_includes_calendar_view(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        self.assertIn('data-page="calendar"', html)
        self.assertIn("function loadCalendar", html)
        self.assertIn('data-view="calendar"', html)

    def test_display_mode_auto_refresh_honors_configured_interval(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        start = html.index("function configureAutoRefresh")
        end = html.index("function configureNotificationPolling")
        body = html[start:end]
        self.assertIn("appConfig?.web?.display_refresh", body)
        # The old bug hardcoded "60" as the only Display/Kiosk fallback,
        # bypassing the configured value entirely.
        self.assertNotIn('"60"', body)

    def test_calendar_places_a_record_on_every_matched_day(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        # The old bug (_calRecordDay) only ever placed a record on
        # matches[0]'s day; every other on:/repeat match was silently
        # dropped from the calendar grid. Confirm the replacement iterates
        # every match instead of reading only the first.
        self.assertIn("function _calRecordDayPlacements", html)
        self.assertNotIn("function _calRecordDay(", html)
        start = html.index("function _calRecordDayPlacements")
        end = html.index("function _calEntryHtml")
        body = html[start:end]
        self.assertIn("for (const match of matches)", body)
        # The rendering call site must pass each entry's own day-specific
        # `when`, not fall back to always reading matches[0] again.
        self.assertIn(
            "shown.map(e => "
            "_calEntryHtml(e.record, e.when, e.dayIndex, e.dayTotal))",
            html,
        )

    def test_calendar_shows_a_day_span_badge_on_multiday_records_only(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        # A single-day record must never render a "day X of Y" badge; it
        # only makes sense once a record spans more than one cell.
        self.assertIn("cal-entry-span", html)
        start = html.index("function _calEntryHtml")
        end = html.index("async function loadCalendar")
        body = html[start:end]
        self.assertIn("dayTotal > 1", body)
        self.assertIn("dayIndex", body)

    def test_calendar_places_a_record_on_every_day_even_with_occurrence_start(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        # agenda_records() always derives occurrence_start from matches[0],
        # so a real multi-day on: import (or any record with more than one
        # match) carries both fields at once. Checking occurrence_start
        # before matches collapsed every such record back down to a single
        # day -- the #194/#195 regression, reintroduced through a field
        # that fixture never populated.
        start = html.index("function _calRecordDayPlacements")
        end = html.index("function _calEntryHtml")
        body = html[start:end]
        matches_index = body.index("const matches = record.matches")
        occurrence_index = body.index("if (record.occurrence_start) {")
        self.assertLess(
            matches_index,
            occurrence_index,
            "matches must be checked before occurrence_start, since agenda_records() "
            "always derives occurrence_start from matches[0]",
        )

    def test_timeline_places_a_record_on_every_in_window_match(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        # The old bug (_tlDisplayInfo reading (record.matches || [])[0]) only
        # ever rendered one row per record, dropping every other in-window
        # match for a multi-day on: span or a repeat habit -- the #229
        # regression found alongside #220's identical Calendar bug.
        self.assertIn("function _tlRecordEntries", html)
        start = html.index("function _tlRecordEntries")
        end = html.index("function _tlNowLine")
        body = html[start:end]
        self.assertIn("record.matches && record.matches.length", body)
        self.assertIn("matches.map((match, i)", body)
        # loadTimeline must flatMap every record's entries, not map one
        # display per record.
        load_start = html.index("async function loadTimeline")
        load_end = html.index("// ── Calendar view")
        load_body = html[load_start:load_end]
        self.assertIn(
            ".flatMap(record => _tlRecordEntries(record, from, to))", load_body
        )
        self.assertIn(
            "_tlRow(record, nowIso, entry.display, entry.match, entry.matchIndex, entry.matchTotal)",
            load_body,
        )

    def test_timeline_row_shows_a_span_badge_for_multi_match_records(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        start = html.index("function _tlRow")
        end = html.index("async function loadTimeline")
        body = html[start:end]
        self.assertIn("matchTotal > 1", body)
        # The occurrence badge must be sourced from this row's own match
        # (each repeat occurrence carries its own occurrence_index), not
        # only ever the record-level convenience field.
        self.assertIn("match && match.occurrence_index !== undefined", body)

    def test_agenda_places_a_record_on_every_in_window_match(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        # The old bug rendered exactly one row per data.records entry,
        # ignoring every match beyond matches[0] -- the #229 regression for
        # Agenda's flat list.
        self.assertIn("function _agendaRecordEntries", html)
        start = html.index("function _agendaRecordEntries")
        end = html.index("async function loadAgenda")
        body = html[start:end]
        self.assertIn("record.matches && record.matches.length", body)
        self.assertIn("matches.map((match, i)", body)
        load_start = html.index("async function loadAgenda")
        load_end = html.index("// ── Presence rendering")
        load_body = html[load_start:load_end]
        self.assertIn(".flatMap(record => _agendaRecordEntries(record))", load_body)
        # The empty state, limit, and "view all N" counts must reflect the
        # expanded entry count, not the pre-expansion record count -- a
        # record with 3 in-window matches should count as 3 toward the limit.
        self.assertIn('entries.length ? "" : guidedEmptyState', load_body)
        self.assertIn("entries.slice(0, limit)", load_body)

    def test_items_view_serves_the_progress_badge_helper_and_markup(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        # #651: the Items view shows a progress bar+label component for a
        # progress: detail, without inventing a second UI-only data model --
        # buildProgressBadge() reads item.details.progress directly.
        self.assertIn("function progressInfo", html)
        self.assertIn("function buildProgressBadge", html)
        self.assertIn("buildProgressBadge(item.details)", html)
        self.assertIn("progress-badge", html)
        self.assertIn("progress-fill", html)
        # The generic Details textarea is still the only edit surface for
        # progress: (no dedicated per-key input, matching every other
        # detail); it just documents the key via its placeholder/help text.
        self.assertIn("progress:75%", html)

    def test_help_modal_has_a_searchable_command_reference(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        # Before this feature, the help modal (opened via ?) only ever showed
        # keyboard shortcuts -- there was no way to browse or search the
        # slash-command catalog without already knowing Ctrl+K existed.
        self.assertIn('id="help-command-search"', html)
        self.assertIn('id="help-command-list"', html)
        self.assertIn("function renderHelpModalCommands", html)
        start = html.index("function renderHelpModalCommands")
        end = html.index("function openHelpModal")
        body = html[start:end]
        # Reuses the shared catalog and matcher rather than reimplementing
        # filtering, so it can never disagree with the command palette or
        # /api/commands about what a command means.
        self.assertIn("matchingCommands(typed)", body)
        self.assertIn("loadCommandCatalog()", body)
        self.assertIn("TUI only", body)
        open_start = html.index("function openHelpModal")
        open_end = html.index("function closeHelpModal")
        open_body = html[open_start:open_end]
        self.assertIn("renderHelpModalCommands()", open_body)

    def test_help_modal_supports_keyboard_navigation(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        # Up/down arrow selection plus Enter-to-run, matching the Ctrl+K
        # command palette's existing keyboard UX (_cmdkMoveFocus).
        self.assertIn("function _helpCmdMoveFocus", html)
        self.assertIn("function _runHelpModalCommand", html)
        self.assertIn('search.addEventListener("keydown"', html)
        start = html.index('search.addEventListener("keydown"')
        end = html.index("});", start)
        body = html[start:end]
        self.assertIn("ArrowDown", body)
        self.assertIn("ArrowUp", body)
        self.assertIn("Enter", body)
        # Opening the modal must focus the search box (not the first button)
        # so arrow-key navigation works without an extra click.
        open_start = html.index("function openHelpModal")
        open_end = html.index("function closeHelpModal")
        open_body = html[open_start:open_end]
        self.assertIn('"#help-command-search"', open_body)

    def test_today_view_is_served_and_backed_by_the_command_center_endpoint(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        # A reachable tab plus a distinct page section, matching the pattern
        # every other view (Dashboard, Focus, Review, ...) already follows.
        self.assertIn('data-view="today"', html)
        self.assertIn('data-page="today"', html)
        for element_id in (
            "today-now",
            "today-attention",
            "today-inbox",
            "today-upcoming",
        ):
            self.assertIn('id="%s"' % element_id, html)
        # The view must be a thin renderer over the canonical endpoint, not a
        # second aggregation: it calls GET /api/command-center and nothing
        # that recomputes due/blocked/waiting/next-action/inbox itself.
        self.assertIn('api("/api/command-center")', html)
        load_start = html.index("async function loadToday()")
        load_end = html.index("\n    }", load_start)
        load_body = html[load_start:load_end]
        for forbidden in ("/api/items", "/api/agenda", "/api/stats"):
            self.assertNotIn(forbidden, load_body)

    def test_saved_view_and_area_selects_are_served_and_backed_by_the_new_apis(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        client = TestClient(create_app(paths=[]))
        html = client.get("/").text
        self.assertIn('id="saved-view-select"', html)
        self.assertIn('id="area-select"', html)
        self.assertIn('onchange="applySavedView(this.value)"', html)
        self.assertIn('onchange="applyArea(this.value)"', html)
        self.assertIn('onclick="populateSavedViewsAndAreas(true)"', html)
        self.assertIn('path: "/api/saved-views"', html)
        self.assertIn('path: "/api/areas"', html)
        self.assertIn("async function applySavedView(name)", html)
        self.assertIn("async function applyArea(name)", html)

    def test_public_web_config_theme_and_dashboard_nested(self):
        from lifetxt.webapp import public_web_config

        result = public_web_config(
            {
                "web": {
                    "theme": {"accent": "#123456", "not_a_token": "ignored"},
                    "dashboard": {
                        "cards": ["projects", "today", "missing"],
                        "limits": {"today": "4", "projects": 2},
                    },
                }
            }
        )
        self.assertEqual({"accent": "#123456"}, dict(result["theme"]))
        self.assertEqual(["projects", "today"], result["dashboard"]["cards"])
        self.assertEqual(
            {"today": 4, "projects": 2}, dict(result["dashboard"]["limits"])
        )

    def test_public_web_config_theme_and_dashboard_dotted_keys(self):
        from lifetxt.webapp import public_web_config

        result = public_web_config(
            {
                "web": {
                    "theme.accent": "#0f766e",
                    "dashboard.cards": "needs_attention,completions",
                    "dashboard.limit.needs_attention": "3",
                }
            }
        )
        self.assertEqual("#0f766e", result["theme"]["accent"])
        self.assertEqual(
            ["needs_attention", "completions"], result["dashboard"]["cards"]
        )
        self.assertEqual({"needs_attention": 3}, dict(result["dashboard"]["limits"]))


class LifeTxtItemsRawTests(unittest.TestCase):
    def test_items_raw_parse_valid_line(self):
        from lifetxt.parser import parse_text

        text = "[ ] T Buy_milk due:2026-06-30 project:home\n"
        items, diags = parse_text(text)
        self.assertEqual(1, len(items))
        self.assertFalse(any(d.severity == "error" for d in diags))

    def test_items_raw_empty_line_parses_nothing(self):
        from lifetxt.parser import parse_text

        text = "\n"
        items, diags = parse_text(text)
        self.assertEqual(0, len(items))

    def test_items_raw_invalid_line_has_no_items(self):
        from lifetxt.parser import parse_text

        text = "NOT A VALID LINE\n"
        items, diags = parse_text(text)
        self.assertEqual(0, len(items))

    def test_items_raw_write_appends_newline(self):
        import tempfile, os
        from lifetxt.webapp import write_text, read_text, ensure_parent_dir

        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False, mode="w") as f:
            f.write("[ ] T Existing_task\n")
            path = f.name
        try:
            existing = read_text(path)
            raw = "[ ] T New_task"
            prefix = "\n" if existing and not existing.endswith(("\n", "\r")) else ""
            write_text(path, existing + prefix + raw + "\n")
            content = read_text(path)
            lines = content.splitlines()
            self.assertIn("[ ] T New_task", lines)
            self.assertEqual(2, len(lines))
        finally:
            os.unlink(path)


class LifeTxtWebApiTests(unittest.TestCase):
    def _client(self, paths, writable_path=None, config=None, read_only=False):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt.webapp import create_app

        try:
            return TestClient(
                create_app(
                    paths,
                    writable_path=writable_path,
                    config=config or {},
                    read_only=read_only,
                )
            )
        except Exception as exc:
            self.skipTest(f"FastAPI test client could not start: {exc}")

    def test_items_parse_api_returns_parser_item(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("", encoding="utf-8")
            client = self._client([path], writable_path=path)

            response = client.post(
                "/api/items/parse",
                json={
                    "line": '[N] J "Research day" on:2026-06-23 tag:lab\n| Wrote notes'
                },
            )

            self.assertEqual(200, response.status_code)
            data = response.json()
            self.assertTrue(data["ok"])
            self.assertEqual(1, data["item_count"])
            self.assertEqual("J", data["items"][0]["type"])
            self.assertEqual("Research day", data["items"][0]["title"])
            self.assertEqual(["Wrote notes"], data["items"][0]["details"]["body"])
            self.assertFalse(data["items"][0]["editable"])

    def test_canonical_item_id_route_returns_exact_match(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                '[ ] T "Write report" id:task-001\n[ ] T Other id:task-002\n',
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get("/api/items/task-001")

            self.assertEqual(200, response.status_code)
            item = response.json()["item"]
            self.assertEqual("task-001", item["id"])
            self.assertEqual("Write report", item["title"])

    def test_canonical_item_id_route_matches_the_by_id_route(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                '[ ] T "Write report" id:task-001\n', encoding="utf-8"
            )
            client = self._client([path], writable_path=path)

            canonical = client.get("/api/items/task-001")
            by_id = client.get("/api/items/id/task-001")

            self.assertEqual(200, canonical.status_code)
            self.assertEqual(canonical.json(), by_id.json())

    def test_canonical_item_id_route_unknown_id_is_404(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("[ ] T Task id:task-001\n", encoding="utf-8")
            client = self._client([path], writable_path=path)

            response = client.get("/api/items/does-not-exist")

            self.assertEqual(404, response.status_code)
            self.assertIn("does-not-exist", response.json()["message"])

    def test_canonical_item_id_route_url_encoded_id_resolves(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text('[ ] T "Space task" id:"a b"\n', encoding="utf-8")
            client = self._client([path], writable_path=path)

            response = client.get("/api/items/a%20b")

            self.assertEqual(200, response.status_code)
            self.assertEqual("a b", response.json()["item"]["id"])

    def test_canonical_item_id_route_numeric_id_prefers_matching_line(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("[ ] T First\n[ ] T Second id:2\n", encoding="utf-8")
            client = self._client([path], writable_path=path)

            # Line 2 exists, so the historical by-line-number behavior wins
            # for a purely-numeric path segment -- matching the pre-#837
            # /api/items/{line_no} route exactly.
            response = client.get("/api/items/2")

            self.assertEqual(200, response.status_code)
            self.assertEqual("Second", response.json()["item"]["title"])

    def test_canonical_item_id_route_numeric_id_falls_back_when_no_line_matches(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("[ ] T Task id:404\n", encoding="utf-8")
            client = self._client([path], writable_path=path)

            # Only one line exists, so line 404 does not match: fall back to
            # treating "404" as a canonical (all-digit) id instead.
            response = client.get("/api/items/404")

            self.assertEqual(200, response.status_code)
            self.assertEqual("404", response.json()["item"]["id"])

    def test_existing_by_line_number_route_is_unaffected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("[ ] T Task\n", encoding="utf-8")
            client = self._client([path], writable_path=path)

            response = client.get("/api/items/1")

            self.assertEqual(200, response.status_code)
            self.assertEqual("Task", response.json()["item"]["title"])

    def test_read_only_api_allows_parse_but_blocks_writes(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("", encoding="utf-8")
            client = self._client([path], writable_path=path, read_only=True)

            parse_response = client.post(
                "/api/items/parse",
                json={"line": "[ ] T Read_only_preview"},
            )
            write_response = client.post(
                "/api/items",
                json={"status": "[ ]", "type": "T", "title": "Blocked", "details": {}},
            )

            self.assertEqual(200, parse_response.status_code)
            self.assertEqual(403, write_response.status_code)

    def test_items_api_boolean_false_query_values_do_not_filter(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Open id:task_open\n[x] T Done id:task_done\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            false_response = client.get("/api/items?open_only=false&blocked=false")
            true_response = client.get("/api/items?open_only=true")

            self.assertEqual(200, false_response.status_code)
            self.assertEqual(2, false_response.json()["count"])
            self.assertEqual(200, true_response.status_code)
            self.assertEqual(1, true_response.json()["count"])

    def test_items_api_fuzzy_query_parameter(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                '[ ] T "Weekly stats review" id:T-1\n',
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            without_fuzzy = client.get("/api/items?q=sttats")
            with_fuzzy = client.get("/api/items?q=sttats&fuzzy=true")

            self.assertEqual(200, without_fuzzy.status_code)
            self.assertEqual(0, without_fuzzy.json()["count"])
            self.assertEqual(200, with_fuzzy.status_code)
            self.assertEqual(1, with_fuzzy.json()["count"])
            self.assertEqual(
                "Weekly stats review", with_fuzzy.json()["items"][0]["title"]
            )

    def test_command_center_api_returns_the_canonical_shape(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "#! timezone: UTC\n"
                "[ ] T Overdue project:work due:2000-01-01 id:t1\n"
                "[ ] T Blocked project:work depends_on:t1 id:t2\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get("/api/command-center")

            self.assertEqual(200, response.status_code)
            data = response.json()
            for key in (
                "mode",
                "overdue",
                "due_today",
                "next_actions",
                "inbox",
                "counts",
            ):
                self.assertIn(key, data)
            self.assertEqual(["Overdue"], [r["title"] for r in data["overdue"]])
            self.assertEqual(["Blocked"], [r["title"] for r in data["blocked"]])
            self.assertEqual(0, data["inbox"]["pending_count"])
            self.assertEqual([], data["inbox"]["pending"])

    def test_command_center_api_matches_the_direct_engine_call(self):
        from lifetxt import webapp
        from lifetxt.command_center import command_center
        from lifetxt.timezone_policy import today as timezone_today

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "#! timezone: UTC\n[ ] T Idea id:t1\n", encoding="utf-8"
            )
            client = self._client([path], writable_path=path)
            items, _diags = webapp.read_life_inputs([path], {})

            response = client.get("/api/command-center")

            expected = command_center(items, {}, timezone_today())
            self.assertEqual(
                [r["title"] for r in expected["next_actions"]],
                [r["title"] for r in response.json()["next_actions"]],
            )

    def test_command_center_api_respects_horizon_and_person_parameters(self):
        import datetime

        soon = (datetime.date.today() + datetime.timedelta(days=5)).isoformat()
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "#! timezone: UTC\n"
                "[ ] T Soon project:work due:%s\n"
                "[ ] M Ping sender:alice recipient:bob body:hi\n" % soon,
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            narrow = client.get("/api/command-center?horizon=1")
            wide = client.get("/api/command-center?horizon=30")
            scoped = client.get("/api/command-center?person=carol")

            self.assertEqual(200, narrow.status_code)
            self.assertEqual(0, narrow.json()["counts"]["upcoming"])
            self.assertEqual(200, wide.status_code)
            self.assertEqual(1, wide.json()["counts"]["upcoming"])
            self.assertEqual(200, scoped.status_code)
            self.assertEqual(0, scoped.json()["counts"]["messages"])

    def test_command_center_api_respects_saved_view_and_area_scope(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "#! timezone: UTC\n"
                "[ ] T Home_task project:home area:home\n"
                "[ ] T Work_task project:work area:work\n",
                encoding="utf-8",
            )
            config = {"saved_views": {"home": {"query": "area:home"}}}
            client = self._client([path], writable_path=path, config=config)

            by_area = client.get("/api/command-center?area=home")
            by_view = client.get("/api/command-center?saved_view=home")
            unscoped = client.get("/api/command-center")

            self.assertEqual(200, by_area.status_code)
            self.assertEqual(
                ["Home_task"], [r["title"] for r in by_area.json()["next_actions"]]
            )
            self.assertEqual(200, by_view.status_code)
            self.assertEqual(
                ["Home_task"], [r["title"] for r in by_view.json()["next_actions"]]
            )
            self.assertEqual(200, unscoped.status_code)
            self.assertEqual(2, len(unscoped.json()["next_actions"]))

    def test_command_center_api_unknown_area_returns_400(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("#! timezone: UTC\n[ ] T Task\n", encoding="utf-8")
            client = self._client([path], writable_path=path)

            response = client.get("/api/command-center?area=nope")

            self.assertEqual(400, response.status_code)

    def test_saved_views_api_lists_configured_views(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "#! timezone: UTC\n[ ] T Task priority:high\n", encoding="utf-8"
            )
            config = {"saved_views": {"urgent": "priority:high"}}
            client = self._client([path], writable_path=path, config=config)

            response = client.get("/api/saved-views")

            self.assertEqual(200, response.status_code)
            views = response.json()["views"]
            self.assertEqual(1, len(views))
            self.assertEqual("urgent", views[0]["name"])
            self.assertEqual("priority:high", views[0]["query"])

    def test_saved_views_api_reports_no_views_when_none_configured(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("", encoding="utf-8")
            client = self._client([path], writable_path=path)

            response = client.get("/api/saved-views")

            self.assertEqual(200, response.status_code)
            self.assertEqual([], response.json()["views"])

    def test_saved_view_run_api_delegates_to_the_engine(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "#! timezone: UTC\n"
                "[ ] T Urgent_Task priority:high id:t1\n"
                "[ ] T Normal_Task id:t2\n",
                encoding="utf-8",
            )
            config = {"saved_views": {"urgent": "priority:high"}}
            client = self._client([path], writable_path=path, config=config)

            response = client.get("/api/saved-views/urgent")

            self.assertEqual(200, response.status_code)
            data = response.json()
            self.assertEqual(1, data["count"])
            self.assertEqual("Urgent_Task", data["items"][0]["title"])

    def test_saved_view_run_api_unknown_name_returns_404(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("", encoding="utf-8")
            client = self._client([path], writable_path=path)

            response = client.get("/api/saved-views/nope")

            self.assertEqual(404, response.status_code)
            self.assertIn("nope", response.json()["message"])

    def test_areas_api_lists_areas_with_progress(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "#! timezone: UTC\n[ ] T Buy_Milk project:home area:home\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get("/api/areas")

            self.assertEqual(200, response.status_code)
            names = [a["name"] for a in response.json()["areas"]]
            self.assertIn("home", names)

    def test_area_detail_api_delegates_to_the_engine(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "#! timezone: UTC\n[ ] T Buy_Milk project:home area:home\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get("/api/areas/home")

            self.assertEqual(200, response.status_code)
            data = response.json()
            self.assertEqual("home", data["name"])
            self.assertEqual(1, data["task_total"])
            self.assertEqual(
                ["Buy_Milk"], [item["title"] for item in data["open_items"]]
            )

    def test_area_detail_api_unknown_name_returns_404(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("", encoding="utf-8")
            client = self._client([path], writable_path=path)

            response = client.get("/api/areas/nope")

            self.assertEqual(404, response.status_code)
            self.assertIn("nope", response.json()["message"])

    def test_saved_views_and_areas_apis_available_on_a_read_only_client(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("", encoding="utf-8")
            client = self._client([path], writable_path=path, read_only=True)

            self.assertEqual(200, client.get("/api/saved-views").status_code)
            self.assertEqual(200, client.get("/api/areas").status_code)

    def test_command_center_api_invalid_horizon_returns_400(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("", encoding="utf-8")
            client = self._client([path], writable_path=path)

            response = client.get("/api/command-center?horizon=not-a-number")

            self.assertEqual(400, response.status_code)

    def test_command_center_api_available_on_a_read_only_client(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("", encoding="utf-8")
            client = self._client([path], writable_path=path, read_only=True)

            response = client.get("/api/command-center")

            self.assertEqual(200, response.status_code)

    def test_messages_api_boolean_false_query_value_does_not_filter(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] M Open_Message id:msg_open sender:alice recipient:self notify_at:2026-06-06T12:00\n"
                "[x] M Done_Message id:msg_done sender:alice recipient:self notify_at:2026-06-06T13:00\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            false_response = client.get("/api/messages?open_only=false")
            true_response = client.get("/api/messages?open_only=true")

            self.assertEqual(200, false_response.status_code)
            self.assertEqual(2, false_response.json()["count"])
            self.assertEqual(200, true_response.status_code)
            self.assertEqual(1, true_response.json()["count"])

    def test_agenda_api_boolean_false_query_value_does_not_filter(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] E Open_Event id:event_open from:2026-06-06T12:00\n"
                "[x] E Done_Event id:event_done from:2026-06-06T13:00\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            false_response = client.get(
                "/api/agenda?from=2026-06-06&to=2026-06-06&open_only=false"
            )
            true_response = client.get(
                "/api/agenda?from=2026-06-06&to=2026-06-06&open_only=true"
            )

            self.assertEqual(200, false_response.status_code)
            self.assertEqual(2, false_response.json()["count"])
            self.assertEqual(200, true_response.status_code)
            self.assertEqual(1, true_response.json()["count"])

    def test_status_api_boolean_false_query_value_does_not_filter_active(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[/] S Working id:status_working from:2026-06-06T09:00 state:working person:self\n"
                "[x] S Meeting id:status_meeting from:2026-06-06T10:00 to:2026-06-06T11:00 state:meeting person:self\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            false_response = client.get("/api/status?active=false")
            true_response = client.get("/api/status?active=true")

            self.assertEqual(200, false_response.status_code)
            self.assertEqual("meeting", false_response.json()["records"][0]["state"])
            self.assertEqual(200, true_response.status_code)
            self.assertEqual("working", true_response.json()["records"][0]["state"])

    def test_items_api_marks_mixed_writable_and_generated_sources(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            writable = os.path.join(temp_dir, "life.txt")
            generated = os.path.join(temp_dir, "generated.life.txt")
            Path(writable).write_text("[ ] T Editable id:task_001\n", encoding="utf-8")
            Path(generated).write_text(
                "[ ] E Synced id:event_001 from:2026-06-08T10:00\n",
                encoding="utf-8",
            )
            client = self._client(
                [writable, generated],
                writable_path=writable,
                config={"sync_ics": {"generated_paths": [generated]}},
            )

            response = client.get("/api/items?sort=title")

            self.assertEqual(200, response.status_code)
            by_id = {item["id"]: item for item in response.json()["items"]}
            self.assertTrue(by_id["task_001"]["editable"])
            self.assertFalse(by_id["task_001"]["generated"])
            self.assertFalse(by_id["event_001"]["editable"])
            self.assertTrue(by_id["event_001"]["generated"])

    def test_chart_mood_api_empty_range_returns_null_points(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[N] J Morning on:2026-06-01 mood:happy\n", encoding="utf-8"
            )
            client = self._client([path], writable_path=path)

            response = client.get(
                "/api/chart/mood?from=2026-07-01&to=2026-07-03&group=daily"
            )

            self.assertEqual(200, response.status_code)
            data = response.json()
            self.assertEqual(["2026-07-01", "2026-07-02", "2026-07-03"], data["labels"])
            self.assertEqual([None, None, None], data["datasets"][0]["data"])
            self.assertEqual({}, data["counts"])

    def test_status_api_active_false_includes_ended_records(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[/] S Working from:2026-07-07T09:00 state:busy person:alice\n"
                "[/] S Lecture from:2026-07-07T10:00 to:2026-07-07T12:00 state:away person:bob\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            all_latest = client.get("/api/status?active=false")
            active_only = client.get("/api/status?active=true")
            default = client.get("/api/status")

            self.assertEqual(200, all_latest.status_code)
            self.assertEqual(
                [("alice", True), ("bob", False)],
                [(r["person"], r["active"]) for r in all_latest.json()["records"]],
            )
            self.assertEqual(
                ["alice"],
                [r["person"] for r in active_only.json()["records"]],
            )
            self.assertEqual(2, default.json()["count"])

    def test_review_api_returns_shared_report_shape(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[x] T Done_task done:2026-01-15 id:T001 project:demo elapsed:1h30m\n"
                "[ ] T Open_task id:T002\n"
                "[x] H Exercise\n"
                "[ ] H Exercise\n"
                '[N] J "Good day" on:2026-01-15 mood:good\n',
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get("/api/review?month=2026-01")

            self.assertEqual(200, response.status_code)
            data = response.json()
            self.assertEqual("2026-01-01", data["from"])
            self.assertEqual("2026-01-31", data["to"])
            self.assertEqual(1, data["completed_tasks"])
            self.assertEqual(1, data["open_tasks"])
            self.assertEqual("Done_task", data["completed"][0]["title"])
            self.assertEqual("T001", data["completed"][0]["id"])
            self.assertEqual(50, data["habits"]["Exercise"]["completion_rate"])
            self.assertEqual(
                [{"date": "2026-01-15", "mood": "good"}], data["mood_trend"]
            )
            self.assertEqual({"demo": "1h30m"}, data["elapsed_by_project"])

    def test_review_api_rejects_invalid_month_and_filters_project(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[x] T In_project done:2026-01-15 project:alpha\n"
                "[x] T Other_project done:2026-01-15 project:beta\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            bad = client.get("/api/review?month=not-a-month")
            filtered = client.get("/api/review?month=2026-01&project=alpha")

            self.assertEqual(400, bad.status_code)
            self.assertEqual(200, filtered.status_code)
            self.assertEqual(1, filtered.json()["completed_tasks"])
            self.assertEqual("In_project", filtered.json()["completed"][0]["title"])

    def test_graph_and_message_thread_api_use_ids(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Root id:task_root\n"
                "[ ] T Child id:task_child depends_on:task_root\n"
                "[ ] M Ping id:msg_001 sender:alice recipient:self\n"
                "[ ] M Reply id:msg_002 parent:msg_001 sender:self recipient:alice\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            graph = client.get("/api/graph?root=task_root").json()
            thread = client.get("/api/messages/thread/msg_001").json()

            self.assertEqual(
                {"task_root", "task_child"}, {node["id"] for node in graph["nodes"]}
            )
            self.assertEqual(
                [("task_child", "task_root")],
                [(edge["source"], edge["target"]) for edge in graph["edges"]],
            )
            self.assertEqual(
                ["msg_001", "msg_002"], [item["id"] for item in thread["items"]]
            )

    def test_temporal_thread_api_uses_the_shared_lifecycle_contract(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] E Plan id:plan on:2026-09-08\n"
                "[x] E Actual id:actual on:2026-09-08 realizes:plan\n"
                "[ ] E Next id:next follows:actual\n"
                "[ ] E Old id:old on:2026-09-10\n"
                "[ ] E Conflict id:conflict on:2026-09-01 follows:old\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get("/api/temporal-thread/actual?depth=1&nodes=2")

            self.assertEqual(200, response.status_code)
            data = response.json()
            self.assertEqual("temporal-thread-v1", data["schema"])
            self.assertEqual(
                ["plan"], [r["id"] for r in data["relations"]["realized_plans"]]
            )
            self.assertEqual(
                ["next"], [r["id"] for r in data["relations"]["successors"]]
            )
            self.assertTrue(data["explicit"]["truncated"])

            conflict = client.get("/api/temporal-thread/conflict").json()
            self.assertEqual(
                "follows", conflict["consistency"]["warnings"][0]["relation"]
            )

    def test_temporal_thread_api_rejects_invalid_bounds(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("[ ] N Item id:item\n", encoding="utf-8")
            client = self._client([path], writable_path=path)

            response = client.get("/api/temporal-thread/item?depth=-1")

            self.assertEqual(422, response.status_code)

    def test_agenda_api_marks_recurrence_occurrences_generated(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] E Training repeat:RRULE:FREQ=WEEKLY;BYDAY=MO,WE;COUNT=3 "
                "from:2026-06-01T09:00 to:2026-06-01T10:00 id:event_training\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get("/api/agenda?from=2026-06-03&to=2026-06-03")

            self.assertEqual(200, response.status_code)
            records = response.json()["records"]
            self.assertEqual(1, len(records))
            self.assertTrue(records[0]["generated"])
            self.assertEqual("event_training", records[0]["source_id"])
            self.assertEqual(2, records[0]["occurrence_index"])

    def test_chart_elapsed_api_filters_by_range_and_project(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[x] T Old done:2026-06-01 elapsed:30m project:work\n"
                "[x] T New done:2026-06-10 elapsed:1h project:work\n"
                "[x] T Other done:2026-06-10 elapsed:2h project:home\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get(
                "/api/chart/elapsed?from=2026-06-10&to=2026-06-10&project=work"
            )

            self.assertEqual(200, response.status_code)
            data = response.json()
            self.assertEqual(["work"], data["labels"])
            self.assertEqual([60], data["datasets"][0]["data"])
            self.assertEqual({"from": "2026-06-10", "to": "2026-06-10"}, data["range"])

    def test_message_reply_api_appends_reply_and_keeps_thread(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] M Ping id:msg_001 sender:alice recipient:self\n",
                encoding="utf-8",
            )
            client = self._client(
                [path],
                writable_path=path,
                config={"ids": {"auto": True}, "user": {"name": "self"}},
            )

            response = client.post(
                "/api/messages/id/msg_001/reply",
                json={"title": "Reply", "body": "Received"},
            )
            thread = client.get("/api/messages/thread/msg_001")

            self.assertEqual(201, response.status_code)
            self.assertEqual(200, thread.status_code)
            items = thread.json()["items"]
            self.assertEqual(
                ["msg_001", response.json()["item"]["id"]],
                [item["id"] for item in items],
            )
            self.assertEqual(["msg_001"], response.json()["item"]["details"]["parent"])

    def test_blockers_api_returns_transitive_chain(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Leaf id:task_leaf depends_on:task_mid\n"
                "[ ] T Mid id:task_mid depends_on:task_root\n"
                "[ ] T Root id:task_root\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get("/api/blockers?id=task_leaf")

            self.assertEqual(200, response.status_code)
            data = response.json()
            self.assertTrue(data["blocked"])
            self.assertEqual(2, data["count"])
            self.assertEqual(
                [("task_mid", 1), ("task_root", 2)],
                [(entry["blocker_id"], entry["level"]) for entry in data["chain"]],
            )
            self.assertNotIn("_blocked_item_key", data["chain"][0])

    def test_blockers_api_unblocked_and_missing_item(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Free id:task_free\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            unblocked = client.get("/api/blockers?id=task_free")
            missing = client.get("/api/blockers?id=task_nope")

            self.assertEqual(200, unblocked.status_code)
            self.assertFalse(unblocked.json()["blocked"])
            self.assertEqual([], unblocked.json()["chain"])
            self.assertEqual(404, missing.status_code)

    def test_agenda_api_annotates_and_filters_blocked_records(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Blocked_task id:task_blocked due:2026-06-10 depends_on:task_pre\n"
                "[ ] T Prerequisite id:task_pre due:2026-06-10\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            all_records = client.get(
                "/api/agenda?from=2026-06-10&to=2026-06-10"
            ).json()["records"]
            only = client.get(
                "/api/agenda?from=2026-06-10&to=2026-06-10&blocked=only"
            ).json()["records"]
            hidden = client.get(
                "/api/agenda?from=2026-06-10&to=2026-06-10&blocked=hide"
            ).json()["records"]

            by_title = {record["title"]: record for record in all_records}
            self.assertTrue(by_title["Blocked_task"]["blocked"])
            self.assertEqual(
                ["task_pre"],
                [b["id"] for b in by_title["Blocked_task"]["blocked_by"]],
            )
            self.assertFalse(by_title["Prerequisite"]["blocked"])
            self.assertEqual(["Blocked_task"], [record["title"] for record in only])
            self.assertEqual(["Prerequisite"], [record["title"] for record in hidden])

    def test_graph_api_marks_missing_reference_targets(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Child id:task_child depends_on:task_ghost\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get("/api/graph")

            self.assertEqual(200, response.status_code)
            nodes = {node["id"]: node for node in response.json()["nodes"]}
            self.assertFalse(nodes["task_child"]["missing"])
            self.assertTrue(nodes["task_ghost"]["missing"])

    def test_blockers_api_handles_cycles_and_depth_limits(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Alpha id:task_a depends_on:task_b\n"
                "[ ] T Beta id:task_b depends_on:task_a\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            depth_one = client.get("/api/blockers?id=task_a&depth=1")
            clamped = client.get("/api/blockers?id=task_a&depth=20")
            invalid = client.get("/api/blockers?id=task_a&depth=not-a-number")

            self.assertEqual(200, depth_one.status_code)
            self.assertEqual(1, depth_one.json()["count"])
            self.assertEqual(
                ["task_b"], [entry["blocker_id"] for entry in depth_one.json()["chain"]]
            )
            self.assertEqual(200, clamped.status_code)
            self.assertEqual(2, clamped.json()["count"])
            self.assertEqual(200, invalid.status_code)
            self.assertEqual(2, invalid.json()["count"])

    def test_graph_api_root_depth_handles_reachable_cycle(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Alpha id:task_a depends_on:task_b\n"
                "[ ] T Beta id:task_b depends_on:task_c\n"
                "[ ] T Gamma id:task_c depends_on:task_a\n"
                "[ ] T Other id:task_other depends_on:task_ghost\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            depth_one = client.get("/api/graph?root=task_a&depth=1")
            invalid_depth = client.get("/api/graph?root=task_a&depth=not-a-number")

            self.assertEqual(200, depth_one.status_code)
            self.assertEqual(
                {"task_a", "task_b", "task_c"},
                {node["id"] for node in depth_one.json()["nodes"]},
            )
            self.assertEqual(200, invalid_depth.status_code)
            self.assertEqual(
                {"task_a", "task_b", "task_c"},
                {node["id"] for node in invalid_depth.json()["nodes"]},
            )
            self.assertNotIn(
                "task_other", {node["id"] for node in invalid_depth.json()["nodes"]}
            )

    def test_graph_api_relations_filter_narrows_edges(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Alpha id:task_a depends_on:task_b related:task_c\n"
                "[ ] T Beta id:task_b\n"
                "[ ] T Gamma id:task_c\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            unfiltered = client.get("/api/graph").json()
            filtered = client.get("/api/graph?relations=depends_on").json()

            self.assertEqual(
                {"depends_on", "related"},
                {e["relation"] for e in unfiltered["edges"]},
            )
            self.assertEqual({"depends_on"}, {e["relation"] for e in filtered["edges"]})
            self.assertEqual({"task_a", "task_b"}, {n["id"] for n in filtered["nodes"]})

    def test_graph_api_default_response_shape_is_unchanged(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Alpha id:task_a depends_on:task_b\n[ ] T Beta id:task_b\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get("/api/graph").json()

            self.assertEqual(1, len(response["edges"]))
            self.assertNotIn("kind", response["edges"][0])

    def test_graph_api_include_temporal_overlays_edges_tagged_by_kind(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Alpha id:task_a depends_on:task_b due:2026-06-10\n"
                "[ ] T Beta id:task_b\n"
                "[ ] T Nearby id:task_near due:2026-06-11\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get("/api/graph?root=task_a&include_temporal=true").json()

            kinds = {e["kind"] for e in response["edges"]}
            self.assertEqual({"structural", "temporal"}, kinds)
            temporal_edges = [e for e in response["edges"] if e["kind"] == "temporal"]
            self.assertTrue(any(e["target"] == "task_near" for e in temporal_edges))
            self.assertIn("task_near", {n["id"] for n in response["nodes"]})

    def test_graph_api_include_temporal_without_root_has_no_effect(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Alpha id:task_a depends_on:task_b\n[ ] T Beta id:task_b\n",
                encoding="utf-8",
            )
            client = self._client([path], writable_path=path)

            response = client.get("/api/graph?include_temporal=true").json()

            self.assertNotIn("kind", response["edges"][0])


class LifeTxtMcpTests(unittest.TestCase):
    def test_mcp_jsonrpc_lists_tools_and_resources(self):
        from lifetxt.mcp import McpContext, handle_request

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("[ ] T Root id:task_root\n", encoding="utf-8")
            context = McpContext(paths=[path], writable_path=path)

            initialized = handle_request(
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                context,
            )
            tools = handle_request(
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                context,
            )
            resources = handle_request(
                {"jsonrpc": "2.0", "id": 3, "method": "resources/list", "params": {}},
                context,
            )
            read = handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "resources/read",
                    "params": {"uri": "lifetxt://source/0"},
                },
                context,
            )

            self.assertEqual("lifetxt-mcp", initialized["result"]["serverInfo"]["name"])
            tool_names = {tool["name"] for tool in tools["result"]["tools"]}
            self.assertIn("list_items", tool_names)
            self.assertIn("get_agenda", tool_names)
            self.assertIn("get_review", tool_names)
            self.assertIn("get_graph", tool_names)
            self.assertEqual(
                "lifetxt://source/0", resources["result"]["resources"][0]["uri"]
            )
            self.assertIn("task_root", read["result"]["contents"][0]["text"])

    def test_mcp_read_tools_match_api_shapes(self):
        from lifetxt.mcp import McpContext, call_tool

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Root id:task_root due:2026-06-10\n"
                "[ ] T Child id:task_child depends_on:task_root due:2026-06-11\n"
                "[/] S Focus from:2026-06-10T09:00 state:focus person:self\n"
                "[ ] M Ping id:msg_001 sender:alice recipient:self notify_at:2026-06-10T09:00\n",
                encoding="utf-8",
            )
            context = McpContext(paths=[path], writable_path=path)

            items = call_tool("list_items", {"type": "T", "open_only": True}, context)
            graph = call_tool("get_graph", {"root": "task_child"}, context)
            blockers = call_tool("get_blockers", {"id": "task_child"}, context)
            status = call_tool("list_status", {"active": True}, context)
            parsed = call_tool(
                "check_line", {"line": "[ ] T Valid id:task_valid"}, context
            )

            self.assertEqual(2, items["count"])
            self.assertEqual(
                {"task_child", "task_root"}, {node["id"] for node in graph["nodes"]}
            )
            self.assertTrue(blockers["blocked"])
            self.assertEqual(
                ["task_root"], [entry["blocker_id"] for entry in blockers["chain"]]
            )
            self.assertEqual("self", status["records"][0]["person"])
            self.assertTrue(parsed["ok"])

    def test_mcp_get_graph_relations_filter_matches_the_web_api(self):
        from lifetxt.mcp import McpContext, call_tool

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Alpha id:task_a depends_on:task_b related:task_c\n"
                "[ ] T Beta id:task_b\n"
                "[ ] T Gamma id:task_c\n",
                encoding="utf-8",
            )
            context = McpContext(paths=[path], writable_path=path)

            unfiltered = call_tool("get_graph", {}, context)
            filtered = call_tool("get_graph", {"relations": "depends_on"}, context)

            self.assertEqual(
                {"depends_on", "related"},
                {e["relation"] for e in unfiltered["edges"]},
            )
            self.assertEqual({"depends_on"}, {e["relation"] for e in filtered["edges"]})

    def test_mcp_get_graph_include_temporal_overlays_edges_tagged_by_kind(self):
        from lifetxt.mcp import McpContext, call_tool

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Alpha id:task_a depends_on:task_b due:2026-06-10\n"
                "[ ] T Beta id:task_b\n"
                "[ ] T Nearby id:task_near due:2026-06-11\n",
                encoding="utf-8",
            )
            context = McpContext(paths=[path], writable_path=path)

            plain = call_tool("get_graph", {"root": "task_a"}, context)
            overlaid = call_tool(
                "get_graph", {"root": "task_a", "include_temporal": True}, context
            )

            self.assertNotIn("kind", plain["edges"][0])
            self.assertEqual(
                {"structural", "temporal"}, {e["kind"] for e in overlaid["edges"]}
            )
            self.assertIn("task_near", {n["id"] for n in overlaid["nodes"]})

    def test_mcp_get_review_matches_api_report_shape(self):
        from lifetxt.mcp import McpContext, call_tool

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[x] T Done_task done:2026-01-15 id:T001 project:demo elapsed:45m\n"
                "[ ] T Open_task id:T002\n"
                "[x] H Exercise done:2026-01-15\n",
                encoding="utf-8",
            )
            context = McpContext(paths=[path], writable_path=path)

            report = call_tool("get_review", {"month": "2026-01"}, context)

            self.assertEqual("2026-01-01", report["from"])
            self.assertEqual("2026-01-31", report["to"])
            self.assertEqual(1, report["completed_tasks"])
            self.assertEqual("T001", report["completed"][0]["id"])
            self.assertEqual({"demo": "45m"}, report["elapsed_by_project"])
            self.assertEqual([], report["diagnostics"])
            with self.assertRaises(ValueError):
                call_tool("get_review", {"month": "nope"}, context)

    def test_mcp_write_tools_create_update_done_and_delete(self):
        from lifetxt.mcp import McpContext, call_tool

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("", encoding="utf-8")
            context = McpContext(paths=[path], writable_path=path)

            # The server generates the id; a client-supplied one is refused so
            # a model cannot reuse an id and silently merge two records.
            with self.assertRaises(ValueError):
                call_tool(
                    "create_item",
                    {"type": "T", "title": "Draft", "details": {"id": "task_draft"}},
                    context,
                )

            created = call_tool(
                "create_item",
                {
                    "status": "[ ]",
                    "type": "T",
                    "title": "Draft",
                    "details": {"project": "api"},
                },
                context,
            )
            item_id = created["item"]["details"]["id"][0]
            updated = call_tool(
                "update_item",
                {
                    "id": item_id,
                    "title": "Draft updated",
                    "set_details": {"tag": ["mcp", "api"]},
                },
                context,
            )
            done = call_tool(
                "mark_done", {"id": item_id, "done": "2026-06-12"}, context
            )
            deleted = call_tool("delete_item", {"id": item_id}, context)

            self.assertTrue(item_id)
            self.assertEqual(1, created["line"])
            self.assertEqual("Draft updated", updated["item"]["title"])
            self.assertEqual(["mcp", "api"], updated["item"]["details"]["tag"])
            self.assertEqual("[x]", done["item"]["status"])
            self.assertEqual(["2026-06-12"], done["item"]["details"]["done"])
            self.assertIn("Draft updated", deleted["deleted"])
            # Deleting the item removes its own record, but the append-only
            # native-history event `mark_done` captured (#780) is audit
            # evidence and is not deleted along with the item it describes.
            content = Path(path).read_text(encoding="utf-8")
            lines = [line for line in content.splitlines() if line.strip()]
            self.assertEqual(1, len(lines))
            self.assertIn("record:item_event", lines[0])
            self.assertIn("parent:%s" % item_id, lines[0])
            self.assertIn("event:completed", lines[0])

    def test_mcp_complete_item_materializes_next_repeat_occurrence(self):
        from lifetxt.mcp import McpContext, call_tool

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] T Water_plants repeat:daily due:2026-07-01 id:t1\n",
                encoding="utf-8",
            )
            context = McpContext(
                paths=[path], writable_path=path, config={"ids": {"auto": True}}
            )

            result = call_tool(
                "complete_item", {"id": "t1", "date": "2026-07-08"}, context
            )

            self.assertEqual("[x]", result["item"]["status"])
            self.assertEqual(["2026-07-08"], result["item"]["details"]["done"])
            self.assertIsNotNone(result["next"])
            self.assertEqual("[ ]", result["next"]["status"])
            self.assertEqual(["2026-07-02"], result["next"]["details"]["due"])
            self.assertNotEqual("t1", result["next"]["id"])

            content = Path(path).read_text(encoding="utf-8")
            lines = [
                line
                for line in content.splitlines()
                if line.strip() and "record:item_event" not in line
            ]
            self.assertEqual(2, len(lines))

    def test_mcp_complete_item_no_repeat_behaves_like_mark_done(self):
        from lifetxt.mcp import McpContext, call_tool

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text("[ ] T Plain id:p1\n", encoding="utf-8")
            context = McpContext(paths=[path], writable_path=path)

            result = call_tool("complete_item", {"id": "p1"}, context)

            self.assertEqual("[x]", result["item"]["status"])
            self.assertIsNone(result["next"])

    def test_mcp_message_tools_create_reply_ack_and_snooze(self):
        from lifetxt.mcp import McpContext, call_tool

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            Path(path).write_text(
                "[ ] M Ping id:msg_001 sender:alice recipient:self notify_at:2026-06-10T09:00\n",
                encoding="utf-8",
            )
            context = McpContext(
                paths=[path],
                writable_path=path,
                config={"ids": {"auto": True}, "user": {"name": "self"}},
            )

            listed = call_tool("list_messages", {"recipient": "self"}, context)
            reply = call_tool(
                "reply_message", {"id": "msg_001", "title": "Reply"}, context
            )
            acked = call_tool(
                "ack_message", {"id": "msg_001", "ack": "2026-06-10T09:05"}, context
            )
            snoozed = call_tool(
                "snooze_message", {"id": "msg_001", "duration": "10m"}, context
            )

            self.assertEqual(1, listed["count"])
            self.assertEqual(["msg_001"], reply["item"]["details"]["parent"])
            self.assertEqual(["2026-06-10T09:05"], acked["item"]["details"]["ack"])
            self.assertIn("snooze_until", snoozed["item"]["details"])


class LifeTxtHeatmapTests(unittest.TestCase):
    def test_habit_completion_dates_returns_date_set(self):
        from lifetxt.stats import item_completion_dates
        from lifetxt.parser import parse_text

        items, _ = parse_text("[x] H Exercise done:2026-06-20 done:2026-06-21\n")
        if items:
            dates = item_completion_dates(items[0])
            self.assertIsInstance(dates, set)

    def test_streak_days_zero_for_empty(self):
        from lifetxt.stats import streak_days
        import datetime

        result = streak_days(set(), datetime.date.today())
        self.assertEqual(0, result)


class LifeTxtStatsSummaryTests(unittest.TestCase):
    def _make_items(self, text):
        from lifetxt.parser import parse_text

        items, _ = parse_text(text)
        return items

    def test_project_stats_returns_by_project(self):
        from lifetxt.stats import project_stats

        items = self._make_items(
            "[ ] T Task1 project:alpha\n"
            "[x] T Task2 project:alpha\n"
            "[ ] T Task3 project:beta\n"
        )
        result = project_stats(items)
        self.assertIn("alpha", result)
        self.assertEqual(2, result["alpha"]["total"])
        self.assertEqual(1, result["alpha"]["done"])

    def test_project_stats_rate_calculation(self):
        from lifetxt.stats import project_stats

        items = self._make_items(
            "[x] T Done project:work\n"
            "[x] T Done2 project:work\n"
            "[ ] T Open project:work\n"
        )
        result = project_stats(items)
        self.assertGreater(result["work"]["rate"], 50)  # rate is percentage (0-100)

    def test_habit_chart_data_is_numeric(self):
        from lifetxt.stats import make_buckets, item_completion_dates, streak_days
        import datetime

        items = self._make_items("[ ] H Exercise done:2026-06-01 done:2026-06-02\n")
        if not items:
            return
        s = datetime.date(2026, 5, 1)
        e = datetime.date(2026, 6, 30)
        buckets = make_buckets(s, e, "weekly")
        habit = items[0]
        dates = item_completion_dates(habit)
        counts = []
        for bucket_start, bucket_end in buckets:
            count = 0
            d = bucket_start
            while d <= bucket_end:
                if d in dates:
                    count += 1
                d += datetime.timedelta(days=1)
            counts.append(count)
        for val in counts:
            self.assertIsInstance(val, int)

    def test_make_buckets_weekly_produces_7day_buckets(self):
        from lifetxt.stats import make_buckets
        import datetime

        s = datetime.date(2026, 6, 1)
        e = datetime.date(2026, 6, 21)
        buckets = make_buckets(s, e, "weekly")
        self.assertTrue(len(buckets) >= 3)
        span = (buckets[0][1] - buckets[0][0]).days + 1
        self.assertEqual(7, span)

    def test_make_buckets_monthly_covers_full_month(self):
        from lifetxt.stats import make_buckets
        import datetime

        s = datetime.date(2026, 1, 1)
        e = datetime.date(2026, 3, 31)
        buckets = make_buckets(s, e, "monthly")
        self.assertEqual(3, len(buckets))

    def test_mood_chart_data_is_numeric_or_none(self):
        from lifetxt.stats import make_buckets, mood_stats
        import datetime

        items = self._make_items("[ ] J Journal mood:good\n")
        s = datetime.date(2026, 6, 1)
        e = datetime.date(2026, 6, 30)
        buckets = make_buckets(s, e, "daily")
        result = mood_stats(items, buckets)
        self.assertIn("counts", result)


class LifeTxtWebappHelperTests(unittest.TestCase):
    def test_subgraph_returns_reachable_nodes_only(self):
        from lifetxt.webapp import _subgraph

        nodes = [{"id": "a"}, {"id": "b"}, {"id": "c"}, {"id": "d"}]
        edges = [
            {"source": "a", "target": "b", "relation": "depends_on"},
            {"source": "b", "target": "c", "relation": "depends_on"},
        ]
        fn, fe = _subgraph(nodes, edges, "a", depth=None)
        ids = {n["id"] for n in fn}
        self.assertIn("a", ids)
        self.assertIn("b", ids)
        self.assertIn("c", ids)
        self.assertNotIn("d", ids)

    def test_subgraph_depth_limit(self):
        from lifetxt.webapp import _subgraph

        nodes = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
        edges = [
            {"source": "a", "target": "b", "relation": "depends_on"},
            {"source": "b", "target": "c", "relation": "depends_on"},
        ]
        fn, fe = _subgraph(nodes, edges, "a", depth=1)
        ids = {n["id"] for n in fn}
        self.assertIn("a", ids)
        self.assertIn("b", ids)
        self.assertNotIn("c", ids)

    def test_subgraph_unknown_root_returns_empty(self):
        from lifetxt.webapp import _subgraph

        nodes = [{"id": "a"}]
        edges = []
        fn, fe = _subgraph(nodes, edges, "zzz", depth=None)
        self.assertEqual([], fn)
        self.assertEqual([], fe)

    def test_elapsed_to_minutes_compact_form(self):
        from lifetxt.webapp import _elapsed_to_minutes

        self.assertEqual(90, _elapsed_to_minutes("1h30m"))
        self.assertEqual(30, _elapsed_to_minutes("30m"))
        self.assertEqual(60, _elapsed_to_minutes("1h"))

    def test_elapsed_to_minutes_bare_integer(self):
        from lifetxt.webapp import _elapsed_to_minutes

        self.assertEqual(90, _elapsed_to_minutes("90"))

    def test_elapsed_to_minutes_invalid_returns_none(self):
        from lifetxt.webapp import _elapsed_to_minutes

        self.assertIsNone(_elapsed_to_minutes("abc"))

    def test_chart_tasks_stats_via_library(self):
        from lifetxt.stats import stats_range, make_buckets, task_bucket_stats

        items_text = "[x] T Done done:2026-06-01\n[ ] T Open due:2026-06-01\n"
        items, _ = parse_text(items_text)
        s, e = stats_range("2026-06-01", "2026-06-30")
        buckets = make_buckets(s, e, "daily")
        stats = task_bucket_stats(items, buckets)
        self.assertIsInstance(stats, list)
        self.assertIn("done", stats[0])
        self.assertIn("total", stats[0])

    def test_chart_mood_via_library(self):
        from lifetxt.stats import stats_range, make_buckets, mood_stats

        items_text = "[x] J Morning mood:happy done:2026-06-01\n[x] J Evening mood:sad done:2026-06-02\n"
        items, _ = parse_text(items_text)
        s, e = stats_range("2026-06-01", "2026-06-30")
        buckets = make_buckets(s, e, "daily")
        result = mood_stats(items, buckets)
        self.assertIn("counts", result)
        self.assertIn("happy", result["counts"])


class LifeTxtWebAppTests(unittest.TestCase):
    def test_webapp_file_helpers_append_update_and_delete_item(self):
        from lifetxt import webapp

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("# life\n[ ] T First\n")

            item = webapp.item_from_payload(
                {
                    "status": "[ ]",
                    "type": "T",
                    "title": "Second",
                    "details": {"due": ["2026-06-12"]},
                }
            )
            line = webapp.append_item_to_file(path, item)
            self.assertEqual(3, line)

            updated = webapp.update_item_in_file(
                path,
                2,
                {
                    "title": "First Updated",
                    "details": {"project": ["life"]},
                },
            )
            self.assertEqual("First Updated", updated.title)

            deleted = webapp.delete_item_from_file(path, 3)
            self.assertEqual("[ ] T Second due:2026-06-12", deleted)

            with open(path, "r", encoding="utf-8") as handle:
                self.assertEqual(
                    '# life\n[ ] T "First Updated" project:life\n',
                    handle.read(),
                )

    def test_webapp_file_helpers_update_and_delete_multiline_item(self):
        from lifetxt import webapp

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(
                    '# life\n[N] J "Day one" on:2026-06-23\n| Old body\n[ ] T Next\n'
                )

            updated = webapp.update_item_in_file(
                path,
                2,
                {
                    "title": "Day one updated",
                    "details": {"on": ["2026-06-23"], "body": ["New body\nMore"]},
                },
            )

            self.assertEqual("Day one updated", updated.title)
            with open(path, "r", encoding="utf-8") as handle:
                self.assertEqual(
                    '# life\n[N] J "Day one updated" on:2026-06-23\n'
                    "| New body\n"
                    "| More\n"
                    "[ ] T Next\n",
                    handle.read(),
                )

            deleted = webapp.delete_item_from_file(path, 2)

            self.assertIn("| New body", deleted)
            with open(path, "r", encoding="utf-8") as handle:
                self.assertEqual("# life\n[ ] T Next\n", handle.read())

    def test_webapp_items_response_marks_writable_source_editable(self):
        from lifetxt import webapp

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First\n")

            items, diagnostics = webapp.read_life_inputs([path])
            response = webapp.items_response(items, diagnostics, path)

            self.assertEqual(1, response["count"])
            self.assertTrue(response["items"][0]["editable"])
            self.assertEqual("[ ] T First", response["items"][0]["text"])

    def test_webapp_generated_path_is_read_only(self):
        from lifetxt import webapp

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "generated.life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] E Synced id:event_001 from:2026-06-08T10:00\n")

            items, diagnostics = webapp.read_life_inputs(
                [path],
                {"sync_ics": {"generated_paths": [path]}},
            )
            response = webapp.items_response(items, diagnostics, path)

            self.assertEqual(1, response["count"])
            self.assertTrue(response["items"][0]["generated"])
            self.assertFalse(response["items"][0]["editable"])

    def test_webapp_read_life_inputs_expands_globs(self):
        from lifetxt import webapp

        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "first.life.txt")
            second_path = os.path.join(temp_dir, "second_life.txt")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First\n")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Second\n")

            items, diagnostics = webapp.read_life_inputs(
                [os.path.join(temp_dir, "*life.txt")]
            )

            self.assertFalse(any(d.severity == "error" for d in diagnostics))
            self.assertEqual(["First", "Second"], sorted(item.title for item in items))

    def test_webapp_links_response_uses_all_loaded_files(self):
        from lifetxt import webapp

        with tempfile.TemporaryDirectory() as temp_dir:
            first_path = os.path.join(temp_dir, "first.life.txt")
            second_path = os.path.join(temp_dir, "second.life.txt")
            with open(first_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Root id:task_root\n")
            with open(second_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Child id:task_child parent:task_root\n")

            items, diagnostics = webapp.read_life_inputs([first_path, second_path])
            records = link_records(items, focus_id="task_root", direction="incoming")
            response = webapp.links_response(records, diagnostics)

            self.assertFalse(any(d["code"] == "W215" for d in response["diagnostics"]))
            self.assertEqual(1, response["count"])
            self.assertEqual("task_child", response["records"][0]["source_id"])
            self.assertEqual("task_root", response["records"][0]["target_id"])

    def test_webapp_message_payload_helper(self):
        from lifetxt import webapp

        item = webapp.message_item_from_payload(
            {
                "body": "Review slides",
                "sender": "self",
                "recipients": ["alice", "bob"],
                "notify_at": "2026-06-06T09:00",
                "channel": "teams",
            }
        )

        self.assertEqual("M", item.kind)
        self.assertEqual("Review slides", item.title)
        self.assertEqual(["self"], item.details["sender"])
        self.assertEqual(["alice", "bob"], item.details["recipient"])
        self.assertEqual(["Review slides"], item.details["body"])

    def test_webapp_message_payload_uses_config_user_name(self):
        from lifetxt import webapp

        item = webapp.message_item_from_payload(
            {
                "title": "Ping",
                "recipient": "alice",
            },
            config={"user": {"name": "me"}},
        )

        self.assertEqual(["me"], item.details["sender"])

    def test_webapp_auto_id_uses_all_loaded_items(self):
        from lifetxt import webapp

        file_a_items, diagnostics_a = parse_text(
            "[ ] M First id:msg_20260621120000 sender:alice recipient:self\n"
        )
        file_b_items, diagnostics_b = parse_text(
            "[ ] T Other id:msg_20260621120000_2\n"
        )
        self.assertFalse(
            any(d.severity == "error" for d in diagnostics_a + diagnostics_b)
        )

        item = webapp.message_item_from_payload(
            {
                "title": "Reply",
                "sender": "self",
                "recipient": "alice",
            }
        )
        assigned = webapp.assign_auto_id(
            item,
            config={"ids": {"auto": True, "key": "id"}},
            existing_items=file_a_items + file_b_items,
            now=datetime(2026, 6, 21, 12, 0),
        )

        self.assertEqual("msg_20260621120000_3", assigned)
        self.assertEqual(["msg_20260621120000_3"], item.details["id"])

    def test_webapp_auto_id_paths_include_writable_file(self):
        from lifetxt import webapp

        with tempfile.TemporaryDirectory() as temp_dir:
            read_path = os.path.join(temp_dir, "read.life.txt")
            write_path = os.path.join(temp_dir, "write.life.txt")
            with open(read_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(
                    "[ ] M First id:msg_20260621120000 sender:alice recipient:self\n"
                )
            with open(write_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Existing id:msg_20260621120000_2\n")

            item = webapp.message_item_from_payload(
                {"title": "New", "sender": "self", "recipient": "alice"}
            )
            assigned = webapp.assign_auto_id_from_paths(
                item,
                config={"ids": {"auto": True, "key": "id"}},
                paths=webapp.auto_id_paths([read_path], write_path),
                now=datetime(2026, 6, 21, 12, 0),
            )

            self.assertEqual("msg_20260621120000_3", assigned)

    def test_webapp_update_and_delete_by_id(self):
        from lifetxt import webapp

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First id:task_001\n")
                handle.write("[ ] T Second id:task_002\n")

            updated = webapp.update_item_by_id_in_file(
                path,
                "task_001",
                {"status": "[x]", "details": {"done": ["2026-06-06"]}},
            )
            self.assertEqual("[x]", updated.status)

            deleted = webapp.delete_item_by_id_from_file(path, "task_002")
            self.assertEqual("[ ] T Second id:task_002", deleted)

            with open(path, "r", encoding="utf-8") as handle:
                self.assertEqual("[x] T First done:2026-06-06\n", handle.read())

    def test_webapp_custom_id_key_helpers(self):
        from lifetxt import webapp

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First uid:task_001\n")

            items, diagnostics = webapp.read_life_inputs(
                [path], {"ids": {"key": "uid"}}
            )
            self.assertFalse(any(d.severity == "error" for d in diagnostics))
            found = webapp.find_item_by_id(items, "task_001", key="uid")
            self.assertEqual("First", found.title)
            self.assertEqual(
                "task_001", webapp.api_item(found, path, id_key="uid")["id"]
            )

            updated = webapp.update_item_by_id_in_file(
                path,
                "task_001",
                {"title": "Updated", "details": {"uid": ["task_001"], "tag": ["done"]}},
                key="uid",
            )

            self.assertEqual("Updated", updated.title)
            with open(path, "r", encoding="utf-8") as handle:
                self.assertEqual("[ ] T Updated uid:task_001 tag:done\n", handle.read())

    def test_webapp_api_item_includes_safe_markdown_payload(self):
        from lifetxt import webapp

        items, diagnostics = parse_text(
            '[N] J "Research **day**"\n| **Done**\n| [bad](javascript:alert(1))\n'
        )

        self.assertFalse(any(d.severity == "error" for d in diagnostics))
        data = webapp.api_item(items[0])

        self.assertIn("<strong>day</strong>", data["markdown"]["title"])
        self.assertIn("<strong>Done</strong>", data["markdown"]["details"]["body"][0])
        self.assertNotIn("javascript:", data["markdown"]["details"]["body"][0])

    def test_webapp_ack_and_snooze_message_helpers(self):
        from lifetxt import webapp

        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(
                    "[ ] M Ping id:msg_001 sender:bob recipient:self "
                    "notify_at:2026-06-06T09:00\n"
                )

            acked = webapp.ack_message_in_file(
                path,
                "msg_001",
                {"ack": "2026-06-06T09:01"},
            )
            self.assertEqual(["2026-06-06T09:01"], acked.details["ack"])
            self.assertNotIn("snooze_until", acked.details)

            snoozed = webapp.snooze_message_in_file(
                path,
                "msg_001",
                {"duration": "15m"},
                now=datetime(2026, 6, 6, 9, 5),
            )
            self.assertNotIn("ack", snoozed.details)
            self.assertEqual(["2026-06-06T09:20"], snoozed.details["snooze_until"])

            with open(path, "r", encoding="utf-8") as handle:
                self.assertEqual(
                    "[ ] M Ping id:msg_001 sender:bob recipient:self "
                    "notify_at:2026-06-06T09:00 updated:2026-06-06T09:05 "
                    "snooze_until:2026-06-06T09:20\n",
                    handle.read(),
                )

    def test_webapp_message_reply_payload(self):
        from lifetxt import webapp

        original = webapp.message_item_from_payload(
            {
                "title": "Original",
                "id": "msg_001",
                "sender": "alice",
                "recipient": "self",
            }
        )
        reply = webapp.message_reply_from_payload(
            original,
            "msg_001",
            {"title": "Reply"},
            {"user": {"name": "self"}},
        )

        self.assertEqual(["msg_001"], reply.details["parent"])
        self.assertEqual(["self"], reply.details["sender"])
        self.assertEqual(["alice"], reply.details["recipient"])

    def test_webapp_sort_items_by_title_and_time(self):
        from lifetxt import webapp

        text = "[ ] T Zebra due:2026-06-12\n[ ] T Alpha due:2026-06-10\n[ ] T Middle\n"
        items, diagnostics = parse_text(text)
        self.assertFalse(any(d.severity == "error" for d in diagnostics))

        by_title = webapp.sort_items(items, "title", "asc")
        self.assertEqual(
            ["Alpha", "Middle", "Zebra"], [item.title for item in by_title]
        )

        by_time = webapp.sort_items(items, "time", "asc")
        self.assertEqual(["Alpha", "Zebra", "Middle"], [item.title for item in by_time])

        by_time_desc = webapp.sort_items(items, "time", "desc")
        self.assertEqual(
            ["Zebra", "Alpha", "Middle"],
            [item.title for item in by_time_desc],
        )

    def test_webapp_sort_items_by_progress_missing_sorts_last(self):
        from lifetxt import webapp

        # #652: progress: accepts either representation, normalized to a
        # ratio for sorting; missing/invalid progress: is never treated as
        # 0% and always sorts after every item that has a valid value,
        # regardless of asc/desc.
        text = (
            "[ ] T Low progress:10%\n"
            "[ ] T High progress:3/4\n"
            "[ ] T NoProgress\n"
            "[ ] T Bad progress:not-a-number\n"
            "[ ] T Mid progress:50%\n"
        )
        items, diagnostics = parse_text(text)
        self.assertFalse(any(d.severity == "error" for d in diagnostics))

        ascending = webapp.sort_items(items, "progress", "asc")
        self.assertEqual(
            ["Low", "Mid", "High", "NoProgress", "Bad"],
            [item.title for item in ascending],
        )

        descending = webapp.sort_items(items, "progress", "desc")
        self.assertEqual(
            ["High", "Mid", "Low", "NoProgress", "Bad"],
            [item.title for item in descending],
        )

    def test_webapp_limit_items(self):
        from lifetxt import webapp

        items, diagnostics = parse_text("[ ] T One\n[ ] T Two\n[ ] T Three\n")
        self.assertFalse(any(d.severity == "error" for d in diagnostics))

        self.assertEqual(
            ["One", "Two"], [item.title for item in webapp.limit_items(items, 2)]
        )
        self.assertEqual(
            ["One", "Two", "Three"],
            [item.title for item in webapp.limit_items(items, "")],
        )
        self.assertEqual(
            ["One", "Two", "Three"],
            [item.title for item in webapp.limit_items(items, "bad")],
        )

    def test_version_flag_prints_version_and_exits_zero(self):
        from lifetxt import __version__

        stdout, stderr, code = run_cli("--version")
        self.assertEqual(0, code)
        self.assertIn(__version__, stdout)
        self.assertEqual("", stderr)

        stdout, stderr, code = run_cli("-V")
        self.assertEqual(0, code)
        self.assertIn(__version__, stdout)

    def test_serve_help_does_not_require_web_dependencies(self):
        stdout, stderr, code = run_cli("serve", "--help")

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Run the optional FastAPI REST API", stdout)
        self.assertIn("--read-only", stdout)
        self.assertIn("--token-env", stdout)
        self.assertIn("--insecure-public", stdout)

    def test_serve_public_safety_helpers(self):
        from lifetxt.cli import (
            _config_with_api_token,
            _is_public_bind_host,
            _truthy_config,
        )

        self.assertTrue(_is_public_bind_host("0.0.0.0"))
        self.assertFalse(_is_public_bind_host("127.0.0.1"))
        self.assertTrue(_truthy_config("true"))
        self.assertFalse(_truthy_config("false"))
        config = _config_with_api_token({}, "secret-token")
        self.assertEqual("secret-token", config["api"]["token"])

    def test_notify_watch_once_persists_seen_state_and_exits(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            state_path = os.path.join(temp_dir, "notifications.json")
            notify_at = (
                datetime.now()
                .replace(second=0, microsecond=0)
                .strftime("%Y-%m-%dT%H:%M")
            )
            Path(path).write_text(
                "[ ] M Ping id:msg_001 sender:alice recipient:self notify_at:%s\n"
                % notify_at,
                encoding="utf-8",
            )

            stdout, stderr, code = run_cli(
                "notify",
                path,
                "--recipient",
                "self",
                "--lookahead",
                "1h",
                "--grace",
                "1h",
                "--watch",
                "--once",
                "--state-file",
                state_path,
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("Ping", stdout)
            data = json.loads(Path(state_path).read_text(encoding="utf-8"))
            self.assertIn("seen", data)
            self.assertTrue(data["seen"])

    def test_notify_watch_default_state_file_is_workspace_scoped(self):
        # Without an explicit --state-file or notifications.state_file, two
        # named workspaces sharing one configuration file must not silently
        # share one notification-state file -- switching --workspace has to
        # actually separate their seen/dismissed state.
        with tempfile.TemporaryDirectory() as temp_dir:
            life_path = os.path.join(temp_dir, "work.txt")
            notify_at = (
                datetime.now()
                .replace(second=0, microsecond=0)
                .strftime("%Y-%m-%dT%H:%M")
            )
            Path(life_path).write_text(
                "[ ] M Ping id:msg_001 sender:alice recipient:self notify_at:%s\n"
                % notify_at,
                encoding="utf-8",
            )
            config_path = os.path.join(temp_dir, "lifetxt.json")
            with open(config_path, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(
                    {
                        "default_workspace": "work",
                        "workspaces": {"work": {"sources": ["work.txt"]}},
                    },
                    handle,
                )

            stdout, stderr, code = run_cli(
                "--config",
                config_path,
                "notify",
                "--recipient",
                "self",
                "--lookahead",
                "1h",
                "--grace",
                "1h",
                "--watch",
                "--once",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("Ping", stdout)
            expected_state_path = os.path.join(
                temp_dir, ".cache", "lifetxt", "notifications-work.json"
            )
            self.assertTrue(
                os.path.exists(expected_state_path),
                "expected workspace-scoped default state file at %s"
                % expected_state_path,
            )
            data = json.loads(Path(expected_state_path).read_text(encoding="utf-8"))
            self.assertTrue(data.get("seen"))
            # The plain, non-workspace-scoped default must not be created.
            self.assertFalse(
                os.path.exists(
                    os.path.join(temp_dir, ".cache", "lifetxt", "notifications.json")
                )
            )

    def test_notify_watch_without_state_file_or_workspace_does_not_persist(self):
        # Legacy (non-workspace) configurations must be byte-for-byte
        # unaffected: no default is introduced for them by this change.
        with tempfile.TemporaryDirectory() as temp_dir:
            life_path = os.path.join(temp_dir, "life.txt")
            notify_at = (
                datetime.now()
                .replace(second=0, microsecond=0)
                .strftime("%Y-%m-%dT%H:%M")
            )
            Path(life_path).write_text(
                "[ ] M Ping id:msg_001 sender:alice recipient:self notify_at:%s\n"
                % notify_at,
                encoding="utf-8",
            )

            stdout, stderr, code = run_cli(
                "notify",
                life_path,
                "--recipient",
                "self",
                "--lookahead",
                "1h",
                "--grace",
                "1h",
                "--watch",
                "--once",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("Ping", stdout)
            self.assertFalse(os.path.exists(os.path.join(temp_dir, ".cache")))


class LifeTxtAssistCliTests(unittest.TestCase):
    def test_assist_output_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("# existing\n")

            stdout, stderr, code = run_cli(
                "assist",
                "--type",
                "task",
                "--title",
                "Write Report",
                "--id",
                "task_001",
                "--due",
                "2026-06-12",
                "--output",
                path,
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            expected = '[ ] T "Write Report" id:task_001 due:2026-06-12\n'
            self.assertEqual(
                '[ ] T "Write Report" id:task_001 due:2026-06-12\n',
                normalize_newlines(stdout),
            )
            with open(path, "r", encoding="utf-8") as handle:
                self.assertEqual("# existing\n" + expected, handle.read())

    def test_assist_status_item_non_interactive(self):
        stdout, stderr, code = run_cli(
            "assist",
            "--type",
            "status",
            "--title",
            "Working",
            "--from",
            "2026-06-06T14:00",
            "--state",
            "busy",
            "--person",
            "self",
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            "[/] S Working from:2026-06-06T14:00 state:busy person:self\n",
            normalize_newlines(stdout),
        )

    def test_assist_status_item_with_to_defaults_done(self):
        stdout, stderr, code = run_cli(
            "assist",
            "--type",
            "S",
            "--title",
            "Sleeping",
            "--from",
            "2026-06-05T01:00",
            "--to",
            "2026-06-05T08:30",
            "--state",
            "sleeping",
            "--person",
            "self",
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            "[x] S Sleeping from:2026-06-05T01:00 "
            "to:2026-06-05T08:30 state:sleeping person:self\n",
            normalize_newlines(stdout),
        )

    def test_assist_message_item_non_interactive(self):
        stdout, stderr, code = run_cli(
            "assist",
            "--type",
            "message",
            "--title",
            "Review Slides",
            "--sender",
            "self",
            "--recipient",
            "alice",
            "--notify_at",
            "2026-06-06T09:00",
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            '[ ] M "Review Slides" sender:self recipient:alice '
            "notify_at:2026-06-06T09:00\n",
            normalize_newlines(stdout),
        )

    def test_assist_message_uses_config_default_sender(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = os.path.join(temp_dir, "lifetxt.json")
            with open(config_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write('{"message":{"default_sender":"bot"}}')

            stdout, stderr, code = run_cli(
                "assist",
                "--config",
                config_path,
                "--type",
                "message",
                "--title",
                "Ping",
                "--recipient",
                "alice",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertEqual(
                "[ ] M Ping recipient:alice sender:bot\n",
                normalize_newlines(stdout),
            )

    def test_assist_auto_id_with_config(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            extra_path = os.path.join(temp_dir, "archive.life.txt")
            config_path = os.path.join(temp_dir, "lifetxt.json")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("# life\n")
            with open(extra_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Existing id:task_existing\n")
            with open(config_path, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(
                    {
                        "paths": [path, extra_path],
                        "write_file": path,
                        "ids": {"auto": True, "key": "id"},
                    },
                    handle,
                )

            stdout, stderr, code = run_cli(
                "--config",
                config_path,
                "assist",
                "--type",
                "task",
                "--title",
                "New Task",
                "--output",
                path,
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            normalized = normalize_newlines(stdout)
            self.assertRegex(normalized, r'^\[ \] T "New Task" id:task_\d{14}\n$')
            with open(path, "r", encoding="utf-8") as handle:
                self.assertEqual("# life\n" + normalized, handle.read())

    def test_assist_people_detail_flags(self):
        stdout, stderr, code = run_cli(
            "assist",
            "--type",
            "task",
            "--title",
            "Review PR",
            "--assignee",
            "alice",
            "--owner",
            "team_a",
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertEqual(
            '[ ] T "Review PR" owner:team_a assignee:alice\n',
            normalize_newlines(stdout),
        )

    def test_assist_complex_detail_flags(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            body_path = os.path.join(temp_dir, "body.md")
            Path(body_path).write_text("First line\nSecond line\n", encoding="utf-8")

            stdout, stderr, code = run_cli(
                "assist",
                "--type",
                "journal",
                "--title",
                "Research day",
                "--on",
                "2026-06-23",
                "--body-file",
                body_path,
                "--elapsed",
                "1h30m",
                "--rrule",
                "FREQ=WEEKLY;COUNT=2",
            )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        normalized = normalize_newlines(stdout)
        self.assertIn('[N] J "Research day"', normalized)
        self.assertIn("on:2026-06-23", normalized)
        self.assertIn("elapsed:1h30m", normalized)
        self.assertIn("repeat:RRULE:FREQ=WEEKLY;COUNT=2", normalized)
        self.assertIn("| First line", normalized)
        self.assertIn("| Second line", normalized)

    def test_assist_hyphenated_detail_aliases_and_body_stdin(self):
        stdout, stderr, code = run_cli(
            "assist",
            "--type",
            "message",
            "--title",
            "Ping",
            "--sender",
            "self",
            "--recipient",
            "alice",
            "--notify-at",
            "2026-06-06T09:00",
            "--body-stdin",
            input_text="Line one\nLine two\n",
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        normalized = normalize_newlines(stdout)
        self.assertIn("notify_at:2026-06-06T09:00", normalized)
        self.assertIn("| Line one", normalized)
        self.assertIn("| Line two", normalized)

    def test_assist_update_by_id(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("# life\n")
                handle.write("[ ] T Old_Title id:task_001 tag:old\n")
                handle.write("[ ] T Other id:task_002\n")

            stdout, stderr, code = run_cli(
                "assist",
                "--update",
                path,
                "--match-id",
                "task_001",
                "--status",
                "done",
                "--title",
                "New Title",
                "--done",
                "2026-06-06",
                "--tag",
                "new",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertEqual(
                '[x] T "New Title" id:task_001 tag:new done:2026-06-06\n',
                normalize_newlines(stdout),
            )
            with open(path, "r", encoding="utf-8") as handle:
                self.assertEqual(
                    "# life\n"
                    '[x] T "New Title" id:task_001 tag:new done:2026-06-06\n'
                    "[ ] T Other id:task_002\n",
                    handle.read(),
                )

    def test_assist_update_by_unique_id_prefix(self):
        # #653: --match-id now resolves a unique id: prefix through the
        # shared resolve_item_by_id() resolver, same as done/start/complete.
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Old_Title id:task_001abc\n")
                handle.write("[ ] T Other id:task_999xyz\n")

            stdout, stderr, code = run_cli(
                "assist",
                "--update",
                path,
                "--match-id",
                "task_001",
                "--status",
                "done",
                "--done",
                "2026-06-06",
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            with open(path, "r", encoding="utf-8") as handle:
                content = handle.read()
            self.assertIn("[x] T Old_Title id:task_001abc", content)
            self.assertIn("[ ] T Other id:task_999xyz", content)

    def test_assist_update_by_ambiguous_id_prefix_fails(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "life.txt")
            with open(path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T First id:task_a111\n")
                handle.write("[ ] T Second id:task_a222\n")

            stdout, stderr, code = run_cli(
                "assist", "--update", path, "--match-id", "task_a", "--status", "done"
            )

            self.assertNotEqual(0, code)
            self.assertIn("Ambiguous ID prefix", stderr)
            self.assertIn("task_a111", stderr)
            self.assertIn("task_a222", stderr)

    def test_assist_interactive_help_commands(self):
        stdout, stderr, code = run_cli(
            "assist",
            "--interactive",
            "--no-completion",
            input_text=(
                "?\nT\n?status\n[ ]\nWrite_Report\n?detail\nproject:research\n\n"
            ),
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Type values:", normalized)
        self.assertIn("Status values:", normalized)
        self.assertIn("Recommended detail keys for type T:", normalized)
        self.assertIn("| Key | Meaning | Example |", normalized)
        self.assertIn(
            "| due | Deadline date or datetime. | `due:2026-06-12` |", normalized
        )
        self.assertIn("-" * 56, normalized)
        self.assertIn("-" * 32, normalized)
        self.assertTrue(
            normalized.rstrip().endswith("[ ] T Write_Report project:research")
        )

    def test_assist_interactive_title_help_is_title_specific(self):
        stdout, stderr, code = run_cli(
            "assist",
            "--interactive",
            "--no-completion",
            input_text=("T\n[ ]\n?\nWrite_Report\n\n"),
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        title_help_index = normalized.index("Title: main item text.")
        details_index = normalized.index("Details:")
        self.assertLess(title_help_index, details_index)
        self.assertTrue(normalized.rstrip().endswith("[ ] T Write_Report"))

    def test_assist_interactive_note_status_accepts_n(self):
        stdout, stderr, code = run_cli(
            "assist",
            "--interactive",
            "--no-completion",
            input_text=("N\nN\nMemo\n\n"),
        )

        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertTrue(normalize_newlines(stdout).rstrip().endswith("[N] N Memo"))

    def test_assist_interactive_multiline_body_command(self):
        stdout, stderr, code = run_cli(
            "assist",
            "--interactive",
            "--no-completion",
            input_text=("J\nN\nResearch_day\nbody<<\nFirst line\nSecond line\n.\n\n"),
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Enter body lines. Finish with a single '.' line.", normalized)
        self.assertTrue(
            normalized.rstrip().endswith(
                "[N] J Research_day\n| First line\n| Second line"
            )
        )

    def test_assist_interactive_detail_key_help(self):
        stdout, stderr, code = run_cli(
            "assist",
            "--interactive",
            "--no-completion",
            input_text=("T\n[ ]\nWrite_Report\n?due\ndue:2026-06-12\n\n"),
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("due: Deadline date or datetime.", normalized)
        self.assertIn("Example: due:2026-06-12", normalized)
        self.assertIn("-" * 32, normalized)
        self.assertTrue(
            normalized.rstrip().endswith("[ ] T Write_Report due:2026-06-12")
        )

    def test_assist_interactive_all_key_help_and_status_key_suggestions(self):
        stdout, stderr, code = run_cli(
            "assist",
            "--interactive",
            "--no-completion",
            input_text=("T\n?\n[ ]\nWrite_Report\n?all\n\n"),
        )

        normalized = normalize_newlines(stdout)
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        self.assertIn("Suggested detail keys by status:", normalized)
        self.assertIn("[ ] do, due, priority, project, tag, note", normalized)
        self.assertIn("Known detail keys by category:", normalized)
        self.assertIn("Common keys:", normalized)
        self.assertIn("Type-specific keys:", normalized)
        self.assertIn("| state | Status / presence state", normalized)
        self.assertTrue(normalized.rstrip().endswith("[ ] T Write_Report"))

    def test_field_completer_common_prefix(self):
        from lifetxt.interactive import FieldCompleter

        completer = FieldCompleter(["project:", "priority:", "tag:"])

        completed, matches = completer.complete_value("pr")

        self.assertEqual("pr", completed)
        self.assertEqual(["project:", "priority:"], matches)

        completed, matches = completer.complete_value("proj")

        self.assertEqual("project:", completed)
        self.assertEqual(["project:"], matches)


class LifeTxtDirectiveWiringTests(unittest.TestCase):
    def test_quick_applies_project_directive_to_new_item(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("#! project: myproj\n\n")
            stdout, stderr, code = run_cli("quick", "Buy_milk", "--append", life_file)
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("project:myproj", content)
            self.assertIn("Buy_milk", content)

    def test_quick_applies_self_directive_as_person_for_S_item(self):
        import datetime

        now = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M")
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("#! self: alice\n\n")
            stdout, stderr, code = run_cli(
                "quick",
                "At_office",
                "--type",
                "S",
                "--from",
                now,
                "--state",
                "working",
                "--append",
                life_file,
            )
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("person:alice", content)

    def test_quick_explicit_project_overrides_directive(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("#! project: defaultproj\n\n")
            stdout, stderr, code = run_cli(
                "quick", "Task_A", "--project", "explicit", "--append", life_file
            )
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("project:explicit", content)
            self.assertNotIn("project:defaultproj", content)


class LifeTxtInitCliTests(unittest.TestCase):
    def test_init_creates_life_txt_with_directives(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            cfg_file = os.path.join(tmp, ".lifetxt.json")
            stdout, stderr, code = run_cli(
                "init",
                "--file",
                life_file,
                "--config-output",
                cfg_file,
                "--name",
                "alice",
                "--timezone",
                "Asia/Tokyo",
                "--project",
                "work",
            )
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("#! self: alice", content)
            self.assertIn("#! timezone: Asia/Tokyo", content)
            self.assertIn("#! project: work", content)
            self.assertIn("First_Task", content)
            self.assertIn("project:work", content)

    def test_init_creates_config_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            cfg_file = os.path.join(tmp, ".lifetxt.json")
            run_cli(
                "init",
                "--file",
                life_file,
                "--config-output",
                cfg_file,
                "--name",
                "bob",
                "--timezone",
                "UTC",
            )
            data = json.loads(open(cfg_file, encoding="utf-8").read())
            self.assertEqual("bob", data["defaults"]["person"])
            self.assertEqual("UTC", data["defaults"]["timezone"])

    def test_init_interactive_prompts(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            cfg_file = os.path.join(tmp, ".lifetxt.json")
            stdin = "carol\nEurope/London\nresearch\n"
            stdout, stderr, code = run_cli(
                "init",
                "--file",
                life_file,
                "--config-output",
                cfg_file,
                input_text=stdin,
            )
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("#! self: carol", content)
            self.assertIn("#! timezone: Europe/London", content)
            self.assertIn("#! project: research", content)

    def test_init_prompts_before_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            cfg_file = os.path.join(tmp, ".lifetxt.json")
            open(life_file, "w").close()
            stdout, stderr, code = run_cli(
                "init",
                "--file",
                life_file,
                "--config-output",
                cfg_file,
                "--name",
                "alice",
                "--timezone",
                "UTC",
                input_text="n\n",
            )
            self.assertEqual(0, code, stderr)
            self.assertIn("Aborted", stdout)


class LifeTxtTourCliTests(unittest.TestCase):
    """`lifetxt tour` (#590): a zero-config, dependency-free first-run tour.
    Every case runs from a genuinely clean directory (no life.txt,
    .lifetxt.json, or prior state) to match the command's own no-setup
    contract."""

    def test_tour_succeeds_in_a_clean_directory_with_no_existing_data(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            stdout, stderr, code = run_cli("tour", cwd=temp_dir)
            self.assertEqual(0, code, stderr)
            self.assertIn("lifetxt in 30 seconds", stdout)

    def test_tour_sample_covers_task_event_and_note(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            stdout, stderr, code = run_cli("tour", cwd=temp_dir)
            self.assertEqual(0, code, stderr)
            self.assertIn('T "Buy milk"', stdout)
            self.assertIn('E "Team meeting"', stdout)
            self.assertIn('N "Idea"', stdout)

    def test_tour_names_concrete_next_steps(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            stdout, stderr, code = run_cli("tour", cwd=temp_dir)
            self.assertEqual(0, code, stderr)
            self.assertIn("lifetxt init", stdout)
            self.assertIn("lifetxt today", stdout)
            self.assertIn("add", stdout)

    def test_tour_makes_no_persistent_writes(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            before = sorted(os.listdir(temp_dir))
            stdout, stderr, code = run_cli("tour", cwd=temp_dir)
            self.assertEqual(0, code, stderr)
            after = sorted(os.listdir(temp_dir))
            self.assertEqual(before, after)

    def test_tour_json_format_is_valid_and_matches_the_sample(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            stdout, stderr, code = run_cli("tour", "--format", "json", cwd=temp_dir)
            self.assertEqual(0, code, stderr)
            payload = json.loads(stdout)
            self.assertIn("reference_date", payload)
            self.assertIn("Buy milk", payload["sample"])
            self.assertIn("due_today", payload["today"])

    def test_tour_help_succeeds(self):
        stdout, stderr, code = run_cli("tour", "--help")
        self.assertEqual(0, code, stderr)

    def test_tour_output_fits_a_short_terminal_scroll(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            stdout, stderr, code = run_cli("tour", cwd=temp_dir)
            self.assertEqual(0, code, stderr)
            self.assertLess(len(stdout.splitlines()), 30)


class LifeTxtDoctorCliTests(unittest.TestCase):
    def test_doctor_ok_with_valid_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug\n")
            stdout, stderr, code = run_cli("doctor", life_file)
            normalized = normalize_newlines(stdout)
            self.assertIn("[OK]", normalized)
            self.assertIn("life.txt", normalized)

    def test_doctor_fail_on_missing_file(self):
        stdout, stderr, code = run_cli("doctor", "/nonexistent/no_such_file.life.txt")
        normalized = normalize_newlines(stdout)
        self.assertEqual(1, code)
        self.assertIn("[XX]", normalized)

    def test_doctor_json_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_one\n")
            stdout, stderr, code = run_cli("doctor", life_file, "--format", "json")
            records = json.loads(stdout)
            self.assertIsInstance(records, list)
            self.assertTrue(len(records) > 0)
            self.assertIn("status", records[0])
            self.assertIn("check", records[0])
            self.assertIn("message", records[0])

    def test_doctor_reports_version_os_and_disk_space(self):
        from lifetxt import __version__

        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug\n")
            stdout, stderr, code = run_cli("doctor", life_file)
            normalized = normalize_newlines(stdout)
            self.assertIn(__version__, normalized)
            self.assertIn("system", normalized)
            self.assertIn("disk", normalized)

    def test_doctor_and_workspace_safety_share_the_same_dependency_set(self):
        from lifetxt.doctor import OPTIONAL_DEPENDENCY_NAMES, optional_dependency_report

        self.assertEqual(
            set(OPTIONAL_DEPENDENCY_NAMES), set(optional_dependency_report())
        )
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug\n")
            stdout, stderr, code = run_cli("doctor", life_file, "--format", "json")
            records = json.loads(stdout)
            checked = {row["check"] for row in records}
            for name in OPTIONAL_DEPENDENCY_NAMES:
                self.assertIn(name, checked)

    def test_doctor_fail_on_syntax_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("not a valid life.txt line\n")
            stdout, stderr, code = run_cli("doctor", life_file)
            normalized = normalize_newlines(stdout)
            self.assertEqual(1, code)
            self.assertIn("[XX]", normalized)

    def test_doctor_omits_update_row_without_the_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug\n")
            stdout, stderr, code = run_cli("doctor", life_file, "--format", "json")
            records = json.loads(stdout)
            self.assertNotIn("update", {row["check"] for row in records})

    def _run_doctor_with_update(self, life_file, **extra_args):
        from lifetxt import cli

        args = argparse.Namespace(
            paths=[life_file],
            format="json",
            pretty=False,
            check_update=True,
            repo=None,
            update_timeout=5,
            config_data={},
        )
        for key, value in extra_args.items():
            setattr(args, key, value)
        buffer = io.StringIO()
        with mock.patch("sys.stdout", buffer):
            code = cli.command_doctor(args)
        rows = {row["check"]: row for row in json.loads(buffer.getvalue())}
        return rows, code

    def test_doctor_check_update_reports_up_to_date(self):
        from lifetxt import __version__

        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug\n")
            with mock.patch("lifetxt.cli.urlopen") as opener:
                opener.return_value = _FakeGithubResponse({"tag_name": __version__})
                rows, code = self._run_doctor_with_update(life_file)
        self.assertEqual("OK", rows["update"]["status"])
        self.assertIn("Up to date", rows["update"]["message"])

    def test_doctor_check_update_warns_when_update_available(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug\n")
            with mock.patch("lifetxt.cli.urlopen") as opener:
                opener.return_value = _FakeGithubResponse({"tag_name": "v99.0.0"})
                rows, code = self._run_doctor_with_update(life_file)
        self.assertEqual("WARN", rows["update"]["status"])
        self.assertIn("v99.0.0", rows["update"]["message"])
        # Missing optional dependencies also produce WARN; an update being
        # available must not itself flip doctor's overall exit code to fail.
        self.assertEqual(0, code)

    def test_doctor_check_update_network_failure_warns_not_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug\n")
            with mock.patch("lifetxt.cli.urlopen") as opener:
                opener.side_effect = URLError("no network")
                rows, code = self._run_doctor_with_update(life_file)
        self.assertEqual("WARN", rows["update"]["status"])
        self.assertIn("Could not check for updates", rows["update"]["message"])
        self.assertEqual(0, code)

    def test_doctor_check_update_reports_no_release_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug\n")
            with mock.patch("lifetxt.cli.urlopen") as opener:
                opener.side_effect = [
                    HTTPError("url", 404, "Not Found", {}, None),
                    _FakeGithubResponse([]),
                ]
                rows, code = self._run_doctor_with_update(life_file)
        self.assertEqual("OK", rows["update"]["status"])
        self.assertIn("No published releases", rows["update"]["message"])


class _FakeGithubResponse(object):
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps(self._payload).encode("utf-8")


def _run_update_check(format_="text", timeout=10):
    from lifetxt import cli

    args = argparse.Namespace(format=format_, timeout=timeout)
    buffer = io.StringIO()
    with mock.patch("sys.stdout", buffer):
        code = cli.command_update_check(args)
    return buffer.getvalue(), code


class LifeTxtUpdateCheckCliTests(unittest.TestCase):
    def test_version_parser_handles_v_prefix_and_suffix(self):
        from lifetxt.cli import _parse_simple_version

        self.assertEqual((1, 2, 3), _parse_simple_version("v1.2.3"))
        self.assertEqual((1, 2, 3), _parse_simple_version("1.2.3-rc1"))
        self.assertEqual((0, 1, 0), _parse_simple_version("0.1.0"))
        self.assertIsNone(_parse_simple_version("not-a-version"))
        self.assertIsNone(_parse_simple_version(""))

    def test_zero_subversion_is_equivalent_and_subversions_sort_numerically(self):
        from lifetxt.cli import _parse_simple_version

        self.assertEqual(
            _parse_simple_version("v1.0.4"), _parse_simple_version("v1.0.4.0")
        )
        versions = ["1.0.4", "1.0.4.1", "1.0.4.2", "1.0.4.10", "1.0.5"]
        parsed = [_parse_simple_version(version) for version in versions]
        self.assertEqual(parsed, sorted(parsed))
        self.assertEqual(len(set(parsed)), len(parsed))

    def test_reports_no_release_found_when_repository_has_neither(self):
        from lifetxt import cli

        with mock.patch("lifetxt.cli.urlopen") as opener:
            opener.side_effect = [
                HTTPError("url", 404, "Not Found", {}, None),
                _FakeGithubResponse([]),
            ]
            stdout, code = _run_update_check()
        self.assertEqual(0, code)
        self.assertIn("No published releases or tags found", stdout)

    def test_reports_update_available_from_a_release(self):
        from lifetxt import __version__, cli

        with mock.patch("lifetxt.cli.urlopen") as opener:
            opener.return_value = _FakeGithubResponse(
                {
                    "tag_name": "v99.0.0",
                    "html_url": "https://example.test/releases/v99.0.0",
                }
            )
            stdout, code = _run_update_check(format_="json")
        self.assertEqual(0, code)
        payload = json.loads(stdout)
        self.assertEqual(__version__, payload["current_version"])
        self.assertEqual("v99.0.0", payload["latest_version"])
        self.assertEqual("release", payload["kind"])
        self.assertEqual("update_available", payload["status"])
        opener.assert_called_once()

    def test_falls_back_to_latest_tag_when_no_release_is_published(self):
        with mock.patch("lifetxt.cli.urlopen") as opener:
            opener.side_effect = [
                HTTPError("url", 404, "Not Found", {}, None),
                _FakeGithubResponse([{"name": "v0.0.1"}]),
            ]
            stdout, code = _run_update_check(format_="json")
        self.assertEqual(0, code)
        payload = json.loads(stdout)
        self.assertEqual("v0.0.1", payload["latest_version"])
        self.assertEqual("tag", payload["kind"])
        # 0.0.1 is older than any realistic running version.
        self.assertEqual("ahead_of_latest", payload["status"])

    def test_update_check_treats_zero_as_equal_and_detects_subversion(self):
        for latest, expected in (
            ("v1.0.4.0", "up_to_date"),
            ("v1.0.4.1", "update_available"),
        ):
            with (
                self.subTest(latest=latest),
                mock.patch("lifetxt.__version__", "1.0.4"),
                mock.patch("lifetxt.cli.urlopen") as opener,
            ):
                opener.return_value = _FakeGithubResponse({"tag_name": latest})
                stdout, code = _run_update_check(format_="json")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(stdout)["status"], expected)

    def test_reports_up_to_date_when_versions_match(self):
        from lifetxt import __version__

        with mock.patch("lifetxt.cli.urlopen") as opener:
            opener.return_value = _FakeGithubResponse({"tag_name": __version__})
            stdout, code = _run_update_check(format_="json")
        payload = json.loads(stdout)
        self.assertEqual("up_to_date", payload["status"])

    def test_non_404_http_error_fails_loudly(self):
        from lifetxt import cli

        args = argparse.Namespace(format="text", timeout=10)
        with mock.patch("lifetxt.cli.urlopen") as opener:
            opener.side_effect = HTTPError("url", 500, "Server Error", {}, None)
            with self.assertRaises(ValueError):
                cli.command_update_check(args)

    def test_network_error_fails_loudly(self):
        from lifetxt import cli

        args = argparse.Namespace(format="text", timeout=10)
        with mock.patch("lifetxt.cli.urlopen") as opener:
            opener.side_effect = URLError("no network")
            with self.assertRaises(ValueError):
                cli.command_update_check(args)

    def test_update_check_is_wired_into_the_real_cli(self):
        from lifetxt import cli

        parser = cli.build_parser()
        args = parser.parse_args(["update-check", "--format", "json"])
        self.assertIs(cli.command_update_check, args.func)

    def test_repo_flag_overrides_the_built_in_default(self):
        from lifetxt import cli

        args = argparse.Namespace(format="json", timeout=10, repo="someone/their-fork")
        with mock.patch("lifetxt.cli.urlopen") as opener:
            opener.side_effect = [
                HTTPError("url", 404, "Not Found", {}, None),
                _FakeGithubResponse([]),
            ]
            buffer = io.StringIO()
            with mock.patch("sys.stdout", buffer):
                cli.command_update_check(args)
        payload = json.loads(buffer.getvalue())
        self.assertEqual("someone/their-fork", payload["repository"])
        called_url = opener.call_args_list[0][0][0].full_url
        self.assertIn("someone/their-fork", called_url)

    def test_configured_repository_is_used_when_no_flag_is_given(self):
        from lifetxt import cli

        args = argparse.Namespace(
            format="json",
            timeout=10,
            repo=None,
            config_data={"update": {"repository": "forked-owner/lifetxt"}},
        )
        with mock.patch("lifetxt.cli.urlopen") as opener:
            opener.side_effect = [
                HTTPError("url", 404, "Not Found", {}, None),
                _FakeGithubResponse([]),
            ]
            buffer = io.StringIO()
            with mock.patch("sys.stdout", buffer):
                cli.command_update_check(args)
        payload = json.loads(buffer.getvalue())
        self.assertEqual("forked-owner/lifetxt", payload["repository"])

    def test_repo_flag_takes_precedence_over_configured_repository(self):
        from lifetxt import cli

        args = argparse.Namespace(
            format="json",
            timeout=10,
            repo="cli-owner/repo",
            config_data={"update": {"repository": "configured-owner/repo"}},
        )
        with mock.patch("lifetxt.cli.urlopen") as opener:
            opener.side_effect = [
                HTTPError("url", 404, "Not Found", {}, None),
                _FakeGithubResponse([]),
            ]
            buffer = io.StringIO()
            with mock.patch("sys.stdout", buffer):
                cli.command_update_check(args)
        payload = json.loads(buffer.getvalue())
        self.assertEqual("cli-owner/repo", payload["repository"])

    def test_no_flag_or_config_falls_back_to_the_built_in_default(self):
        from lifetxt import cli

        args = argparse.Namespace(repo=None, config_data={})
        self.assertEqual("Eruhitsuji/lifetxt", cli._resolve_update_check_repo(args, {}))

    def test_invalid_repo_format_fails_loudly(self):
        from lifetxt import cli

        args = argparse.Namespace(repo="not-a-valid-repo-format")
        with self.assertRaises(ValueError):
            cli._resolve_update_check_repo(args, {})


class LifeTxtAiSetupGenericCliTests(unittest.TestCase):
    """`lifetxt ai setup generic`: printed command/config, profile
    defaulting, and the no-write guarantee (#505)."""

    def _fixture(self, temp_dir):
        path = os.path.join(temp_dir, "life.txt")
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("[ ] T Write_Report id:t1 project:work\n")
        return path

    def test_default_profile_is_read(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            stdout, stderr, code = run_cli("ai", "setup", "generic", path)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("--profile read", stdout)
            self.assertIn('"lifetxt"', stdout)
            self.assertIn(path, stdout)

    def test_explicit_profile_overrides_the_default(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            for profile in ("assist", "full"):
                stdout, stderr, code = run_cli(
                    "ai", "setup", "generic", path, "--profile", profile
                )
                self.assertEqual("", stderr, profile)
                self.assertEqual(0, code, profile)
                self.assertIn("--profile %s" % profile, stdout, profile)
                self.assertNotIn("--profile read", stdout, profile)

    def test_invalid_profile_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            _stdout, stderr, code = run_cli(
                "ai", "setup", "generic", path, "--profile", "bogus"
            )

            self.assertNotEqual(0, code)
            self.assertIn("invalid choice", stderr)

    def test_json_format_returns_the_expected_shape(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            stdout, stderr, code = run_cli(
                "ai", "setup", "generic", path, "--format", "json"
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            payload = json.loads(stdout)
            self.assertEqual(
                ["python", "-m", "lifetxt", "mcp", path, "--profile", "read"],
                payload["command"],
            )
            server = payload["mcp_client_config"]["mcpServers"]["lifetxt"]
            self.assertEqual("python", server["command"])
            self.assertEqual(
                ["-m", "lifetxt", "mcp", path, "--profile", "read"], server["args"]
            )

    def test_write_file_flag_is_reflected_when_it_differs_from_the_input(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)
            write_target = os.path.join(temp_dir, "ai-inbox.life.txt")
            with open(write_target, "w", encoding="utf-8") as handle:
                handle.write("")

            stdout, stderr, code = run_cli(
                "ai", "setup", "generic", path, "--write-file", write_target
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("--write-file %s" % write_target, stdout)

    def test_generated_config_replays_write_target_among_multiple_inputs(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)
            write_target = os.path.join(temp_dir, "AI inbox.life.txt")
            with open(write_target, "w", encoding="utf-8"):
                pass
            config = os.path.join(temp_dir, "setup.json")
            with open(config, "w", encoding="utf-8") as handle:
                json.dump(
                    {"paths": [path, write_target], "write_file": write_target}, handle
                )
            request = json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "get_file_state"},
                }
            ) + "\n"

            for provider in ("generic", "claude", "gemini"):
                for profile, target_args in (
                    ("assist", (path, write_target, "--write-file", write_target)),
                    ("read", ("--config", config)),
                ):
                    with self.subTest(provider=provider, profile=profile):
                        stdout, stderr, code = run_cli(
                            "ai",
                            "setup",
                            provider,
                            "--format",
                            "json",
                            "--profile",
                            profile,
                            *target_args,
                        )
                        self.assertEqual((0, ""), (code, stderr))
                        payload = json.loads(stdout)
                        server = payload["mcp_client_config"]["mcpServers"]["lifetxt"]
                        self.assertEqual(
                            payload["command"], [server["command"], *server["args"]]
                        )
                        stdout, stderr, code = run_cli(
                            *server["args"][2:], input_text=request
                        )
                        self.assertEqual((0, ""), (code, stderr))
                        state = json.loads(stdout)["result"]["structuredContent"]
                        self.assertEqual(state["writable_path"], write_target)
                        self.assertEqual(state["read_only"], profile == "read")

    def test_command_never_writes_any_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)
            before = sorted(os.listdir(temp_dir))
            before_content = self._fixture_content(path)

            for profile in ("read", "assist", "full"):
                run_cli("ai", "setup", "generic", path, "--profile", profile)
                run_cli(
                    "ai",
                    "setup",
                    "generic",
                    path,
                    "--profile",
                    profile,
                    "--format",
                    "json",
                )

            self.assertEqual(before, sorted(os.listdir(temp_dir)))
            self.assertEqual(before_content, self._fixture_content(path))

    def _fixture_content(self, path):
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()


class LifeTxtAiSetupClaudeCliTests(unittest.TestCase):
    """`lifetxt ai setup claude`: Claude Desktop/Claude Code setup
    information, profile defaulting, and the no-write guarantee (#537)."""

    def _fixture(self, temp_dir):
        path = os.path.join(temp_dir, "life.txt")
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("[ ] T Write_Report id:t1 project:work\n")
        return path

    def test_default_profile_is_read(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            stdout, stderr, code = run_cli("ai", "setup", "claude", path)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("--profile read", stdout)
            self.assertIn("claude_desktop_config.json", stdout)
            self.assertIn(".mcp.json", stdout)
            self.assertIn("claude mcp add", stdout)
            self.assertIn(path, stdout)

    def test_explicit_profile_overrides_the_default(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            for profile in ("assist", "full"):
                stdout, stderr, code = run_cli(
                    "ai", "setup", "claude", path, "--profile", profile
                )
                self.assertEqual("", stderr, profile)
                self.assertEqual(0, code, profile)
                self.assertIn("--profile %s" % profile, stdout, profile)
                self.assertNotIn("--profile read", stdout, profile)

    def test_invalid_profile_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            _stdout, stderr, code = run_cli(
                "ai", "setup", "claude", path, "--profile", "bogus"
            )

            self.assertNotEqual(0, code)
            self.assertIn("invalid choice", stderr)

    def test_json_format_returns_the_expected_shape(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            stdout, stderr, code = run_cli(
                "ai", "setup", "claude", path, "--format", "json"
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            payload = json.loads(stdout)
            self.assertEqual(
                ["python", "-m", "lifetxt", "mcp", path, "--profile", "read"],
                payload["command"],
            )
            server = payload["mcp_client_config"]["mcpServers"]["lifetxt"]
            self.assertEqual("python", server["command"])
            self.assertEqual(
                ["-m", "lifetxt", "mcp", path, "--profile", "read"], server["args"]
            )
            self.assertIn("macos", payload["claude_desktop_config_paths"])
            self.assertIn("windows", payload["claude_desktop_config_paths"])
            self.assertIn("linux", payload["claude_desktop_config_paths"])
            self.assertEqual(".mcp.json", payload["claude_code_project_config_path"])
            self.assertEqual(
                [
                    "claude",
                    "mcp",
                    "add",
                    "--transport",
                    "stdio",
                    "lifetxt",
                    "--",
                    "python",
                    "-m",
                    "lifetxt",
                    "mcp",
                    path,
                    "--profile",
                    "read",
                ],
                payload["claude_code_add_command"],
            )

    def test_write_file_flag_is_reflected_when_it_differs_from_the_input(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)
            write_target = os.path.join(temp_dir, "ai-inbox.life.txt")
            with open(write_target, "w", encoding="utf-8") as handle:
                handle.write("")

            stdout, stderr, code = run_cli(
                "ai", "setup", "claude", path, "--write-file", write_target
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("--write-file %s" % write_target, stdout)

    def test_command_never_writes_any_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)
            before = sorted(os.listdir(temp_dir))
            before_content = self._fixture_content(path)

            for profile in ("read", "assist", "full"):
                run_cli("ai", "setup", "claude", path, "--profile", profile)
                run_cli(
                    "ai",
                    "setup",
                    "claude",
                    path,
                    "--profile",
                    profile,
                    "--format",
                    "json",
                )

            self.assertEqual(before, sorted(os.listdir(temp_dir)))
            self.assertEqual(before_content, self._fixture_content(path))

    def _fixture_content(self, path):
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()


class LifeTxtAiSetupGeminiCliTests(unittest.TestCase):
    """`lifetxt ai setup gemini`: Gemini CLI setup information, profile
    defaulting, and the no-write guarantee (#538)."""

    def _fixture(self, temp_dir):
        path = os.path.join(temp_dir, "life.txt")
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("[ ] T Write_Report id:t1 project:work\n")
        return path

    def test_default_profile_is_read(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            stdout, stderr, code = run_cli("ai", "setup", "gemini", path)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("--profile read", stdout)
            self.assertIn("settings.json", stdout)
            self.assertIn("gemini mcp add", stdout)
            self.assertIn(path, stdout)

    def test_explicit_profile_overrides_the_default(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            for profile in ("assist", "full"):
                stdout, stderr, code = run_cli(
                    "ai", "setup", "gemini", path, "--profile", profile
                )
                self.assertEqual("", stderr, profile)
                self.assertEqual(0, code, profile)
                self.assertIn("--profile %s" % profile, stdout, profile)
                self.assertNotIn("--profile read", stdout, profile)

    def test_invalid_profile_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            _stdout, stderr, code = run_cli(
                "ai", "setup", "gemini", path, "--profile", "bogus"
            )

            self.assertNotEqual(0, code)
            self.assertIn("invalid choice", stderr)

    def test_json_format_returns_the_expected_shape(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            stdout, stderr, code = run_cli(
                "ai", "setup", "gemini", path, "--format", "json"
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            payload = json.loads(stdout)
            self.assertEqual(
                ["python", "-m", "lifetxt", "mcp", path, "--profile", "read"],
                payload["command"],
            )
            server = payload["mcp_client_config"]["mcpServers"]["lifetxt"]
            self.assertEqual("python", server["command"])
            self.assertEqual(
                ["-m", "lifetxt", "mcp", path, "--profile", "read"], server["args"]
            )
            self.assertIn("user", payload["gemini_settings_paths"])
            self.assertIn("project", payload["gemini_settings_paths"])
            self.assertEqual(
                [
                    "gemini",
                    "mcp",
                    "add",
                    "lifetxt",
                    "python",
                    "-m",
                    "lifetxt",
                    "mcp",
                    path,
                    "--profile",
                    "read",
                ],
                payload["gemini_mcp_add_command"],
            )

    def test_write_file_flag_is_reflected_when_it_differs_from_the_input(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)
            write_target = os.path.join(temp_dir, "ai-inbox.life.txt")
            with open(write_target, "w", encoding="utf-8") as handle:
                handle.write("")

            stdout, stderr, code = run_cli(
                "ai", "setup", "gemini", path, "--write-file", write_target
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("--write-file %s" % write_target, stdout)

    def test_command_never_writes_any_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)
            before = sorted(os.listdir(temp_dir))
            before_content = self._fixture_content(path)

            for profile in ("read", "assist", "full"):
                run_cli("ai", "setup", "gemini", path, "--profile", profile)
                run_cli(
                    "ai",
                    "setup",
                    "gemini",
                    path,
                    "--profile",
                    profile,
                    "--format",
                    "json",
                )

            self.assertEqual(before, sorted(os.listdir(temp_dir)))
            self.assertEqual(before_content, self._fixture_content(path))

    def _fixture_content(self, path):
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()


class LifeTxtAiDoctorCliTests(unittest.TestCase):
    """`lifetxt ai doctor`: workspace/write-target health checks for a
    direct MCP setup (#507)."""

    def _fixture(self, temp_dir, name="life.txt", text="[ ] T Write_Report id:t1\n"):
        path = os.path.join(temp_dir, name)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        return path

    def test_clean_workspace_reports_all_ok(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            stdout, stderr, code = run_cli("ai", "doctor", path)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertNotIn("[XX]", stdout)
            self.assertIn("life.txt", stdout)
            self.assertIn("parse", stdout)
            self.assertIn("write-target", stdout)
            self.assertIn("--profile read", stdout)

    def test_missing_file_is_reported_not_raised(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            missing = os.path.join(temp_dir, "nope.txt")

            stdout, stderr, code = run_cli("ai", "doctor", missing)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("[XX]", stdout)
            self.assertIn("Not found", stdout)
            self.assertIn(missing, stdout)

    def test_parse_error_is_reported_not_raised(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir, text="not a valid life.txt line\n")

            stdout, stderr, code = run_cli("ai", "doctor", path)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("[XX]", stdout)

    def test_ambiguous_write_target_is_reported_not_raised(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first = self._fixture(temp_dir, name="first.txt")
            second = self._fixture(
                temp_dir, name="second.txt", text="[ ] T Two id:t2\n"
            )

            stdout, stderr, code = run_cli("ai", "doctor", first, second)

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertIn("write-target", stdout)
            self.assertIn("explicit write target", stdout)

    def test_explicit_write_file_resolves_the_ambiguity(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            first = self._fixture(temp_dir, name="first.txt")
            second = self._fixture(
                temp_dir, name="second.txt", text="[ ] T Two id:t2\n"
            )

            stdout, stderr, code = run_cli(
                "ai", "doctor", first, second, "--write-file", first
            )

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            self.assertNotIn("[XX]", stdout)
            self.assertIn("Resolved: %s" % first, stdout)

    def test_json_format_returns_the_expected_shape(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)

            stdout, stderr, code = run_cli("ai", "doctor", path, "--format", "json")

            self.assertEqual("", stderr)
            self.assertEqual(0, code)
            records = json.loads(stdout)
            checks = {r["check"] for r in records}
            self.assertIn("life.txt", checks)
            self.assertIn("parse", checks)
            self.assertIn("write-target", checks)
            self.assertIn("profile", checks)
            self.assertTrue(all(r["status"] == "OK" for r in records))

    def test_command_never_writes_any_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._fixture(temp_dir)
            before = sorted(os.listdir(temp_dir))
            before_content = self._fixture_content(path)

            run_cli("ai", "doctor", path)
            run_cli("ai", "doctor", path, "--format", "json")

            self.assertEqual(before, sorted(os.listdir(temp_dir)))
            self.assertEqual(before_content, self._fixture_content(path))

    def _fixture_content(self, path):
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()


class LifeTxtMcpWorkspaceTests(unittest.TestCase):
    """`lifetxt --workspace NAME mcp`: the AI-safe workspace pattern from
    #500 (broad read, write confined to a dedicated target). No
    production code change; this locks in behavior that
    ``_maybe_apply_workspace`` already provides (#509)."""

    def _workspace(self, temp_dir):
        primary = os.path.join(temp_dir, "life.txt")
        inbox = os.path.join(temp_dir, "ai-inbox.life.txt")
        with open(primary, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("[ ] T Real_Task id:t1 project:work\n")
        with open(inbox, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("")
        config_path = os.path.join(temp_dir, ".lifetxt.json")
        with open(config_path, "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "workspaces": {
                        "default": {
                            "sources": [{"path": "life.txt", "role": "primary"}],
                            "write_file": "life.txt",
                        },
                        "ai": {
                            "sources": [
                                {
                                    "path": "life.txt",
                                    "role": "readonly",
                                    "writable": False,
                                },
                                {
                                    "path": "ai-inbox.life.txt",
                                    "role": "primary",
                                    "writable": True,
                                },
                            ],
                            "write_file": "ai-inbox.life.txt",
                        },
                    }
                },
                handle,
            )
        return primary, inbox, config_path

    def _mcp_responses(self, config_path, requests, profile="full"):
        input_text = "".join(json.dumps(r) + "\n" for r in requests)
        stdout, stderr, code = run_cli(
            "--workspace",
            "ai",
            "--config",
            config_path,
            "mcp",
            "--profile",
            profile,
            input_text=input_text,
        )
        self.assertEqual("", stderr)
        self.assertEqual(0, code)
        return [json.loads(line) for line in stdout.splitlines() if line.strip()]

    def test_write_target_is_confined_to_the_workspace_inbox(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            primary, inbox, config_path = self._workspace(temp_dir)

            [response] = self._mcp_responses(
                config_path,
                [
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {"name": "get_file_state", "arguments": {}},
                    }
                ],
            )

            state = json.loads(response["result"]["content"][0]["text"])
            self.assertEqual(inbox, state["writable_path"])
            self.assertIn(primary, state["paths"])
            self.assertIn(inbox, state["paths"])

    def test_a_write_attempt_targets_only_the_inbox_never_the_readonly_source(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            primary, inbox, config_path = self._workspace(temp_dir)
            before_primary = self._read(primary)
            before_inbox = self._read(inbox)

            [response] = self._mcp_responses(
                config_path,
                [
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {
                            "name": "create_item",
                            "arguments": {"type": "T", "title": "From AI"},
                        },
                    }
                ],
            )

            payload = json.loads(response["result"]["content"][0]["text"])
            self.assertEqual("PRECONDITION_REQUIRED", payload["error"])
            self.assertEqual(inbox, payload["attempted_change"]["path"])
            self.assertEqual(before_primary, self._read(primary))
            self.assertEqual(before_inbox, self._read(inbox))

    def test_reads_see_both_the_readonly_source_and_the_inbox(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            primary, inbox, config_path = self._workspace(temp_dir)
            with open(inbox, "w", encoding="utf-8", newline="\n") as handle:
                handle.write("[ ] T Staged_By_AI id:t2\n")

            [response] = self._mcp_responses(
                config_path,
                [
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {"name": "list_items", "arguments": {}},
                    }
                ],
            )

            payload = json.loads(response["result"]["content"][0]["text"])
            titles = {item["title"] for item in payload["items"]}
            self.assertIn("Real_Task", titles)
            self.assertIn("Staged_By_AI", titles)

    def _read(self, path):
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()


class _FakeGitResult(object):
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


class LifeTxtUpdateCommandCliTests(unittest.TestCase):
    """command_update, exercised with subprocess.run mocked.

    Live, unmocked end-to-end verification (dry run, real --yes fast-forward,
    dirty-tree refusal, detached-HEAD refusal, and the argument-injection
    guard) was performed separately against a real disposable clone of this
    repository; see the PR description / traceability record. These tests
    cover branch logic and failure modes that would be slow or destructive
    to reproduce against a real checkout on every run.
    """

    def _run(self, responses_overrides=None, **arg_overrides):
        from lifetxt import cli

        calls = []
        # rev-parse is called twice with different subcommands (--show-toplevel,
        # then HEAD and FETCH_HEAD); use a stateful dispatcher keyed by the
        # full argv tail instead of just the first subcommand where needed.
        args = argparse.Namespace(
            yes=False,
            ref=None,
            remote=None,
            repo=None,
            timeout=10,
            format="json",
            config_data={},
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)

        state = {"current": "aaa111", "target": "bbb222"}
        state.update(responses_overrides or {})

        def run(cmd, **kwargs):
            calls.append(cmd)
            tail = cmd[1:]
            if tail == ["rev-parse", "--show-toplevel"]:
                return _FakeGitResult(stdout="C:/fake/repo\n")
            if tail == ["status", "--porcelain"]:
                return _FakeGitResult(stdout=state.get("status_output", ""))
            if tail == ["symbolic-ref", "-q", "--short", "HEAD"]:
                if state.get("detached"):
                    return _FakeGitResult(returncode=1)
                return _FakeGitResult(stdout="main\n")
            if tail[:1] == ["fetch"]:
                if state.get("fetch_fails"):
                    return _FakeGitResult(
                        returncode=1, stderr="couldn't find remote ref"
                    )
                return _FakeGitResult(stdout="")
            if tail == ["rev-parse", "HEAD"]:
                return _FakeGitResult(stdout=state["current"] + "\n")
            if tail == ["rev-parse", "FETCH_HEAD"]:
                return _FakeGitResult(stdout=state["target"] + "\n")
            if tail[:1] == ["log"]:
                lines = state.get(
                    "log_lines", ["bbb222 Second commit", "ccc333 First commit"]
                )
                return _FakeGitResult(stdout="\n".join(lines) + "\n" if lines else "")
            if tail[:1] == ["rev-list"]:
                return _FakeGitResult(stdout=str(state.get("rev_list_count", 2)) + "\n")
            if tail[:2] == ["merge-base", "--is-ancestor"]:
                return _FakeGitResult(
                    returncode=0 if state.get("target_is_ancestor") else 1
                )
            if tail[:1] == ["merge"]:
                if state.get("merge_fails"):
                    return _FakeGitResult(
                        returncode=1, stderr="not possible to fast-forward"
                    )
                return _FakeGitResult(stdout="")
            raise AssertionError("Unexpected git invocation: %s" % cmd)

        buffer = io.StringIO()
        with mock.patch("subprocess.run", side_effect=run):
            with mock.patch("sys.stdout", buffer):
                code = cli.command_update(args)
        return buffer.getvalue(), code, calls

    def test_dry_run_reports_available_update_without_merging(self):
        stdout, code, calls = self._run(ref="v1.2.3")
        payload = json.loads(stdout)
        self.assertEqual(0, code)
        self.assertEqual("update_available_dry_run", payload["status"])
        self.assertEqual("aaa111", payload["current_commit"])
        self.assertEqual("bbb222", payload["target_commit"])
        self.assertFalse(any(c[1:2] == ["merge"] for c in calls))

    def test_yes_flag_performs_the_fast_forward_merge(self):
        stdout, code, calls = self._run(ref="v1.2.3", yes=True)
        payload = json.loads(stdout)
        self.assertEqual(0, code)
        self.assertEqual("updated", payload["status"])
        self.assertTrue(any(c[1:2] == ["merge"] for c in calls))

    def test_already_up_to_date_does_not_fetch_or_merge_state_further(self):
        stdout, code, calls = self._run(
            ref="v1.2.3", yes=True, responses_overrides={"target": "aaa111"}
        )
        payload = json.loads(stdout)
        self.assertEqual("up_to_date", payload["status"])
        self.assertFalse(any(c[1:2] == ["merge"] for c in calls))
        self.assertNotIn("commits", payload)

    def test_target_behind_current_reports_up_to_date_not_a_false_update(self):
        # A --ref (or a stale/older release/tag) resolving to a commit
        # already merged into the current branch is just as much nothing-
        # to-update as an exact match -- confirmed live against a real repo
        # where update --ref main falsely reported "update available" when
        # main was actually an ancestor of the current (further-along)
        # branch, before this fix.
        stdout, code, calls = self._run(
            ref="main",
            yes=True,
            responses_overrides={"target_is_ancestor": True},
        )
        payload = json.loads(stdout)
        self.assertEqual("up_to_date", payload["status"])
        self.assertFalse(any(c[1:2] == ["merge"] for c in calls))
        self.assertTrue(any(c[1:3] == ["merge-base", "--is-ancestor"] for c in calls))

    def test_dry_run_lists_the_pending_commits(self):
        stdout, code, calls = self._run(
            ref="v1.2.3",
            responses_overrides={
                "log_lines": ["bbb222 Second commit", "ccc333 First commit"],
                "rev_list_count": 2,
            },
        )
        payload = json.loads(stdout)
        self.assertEqual(2, payload["commit_count"])
        self.assertEqual(
            ["bbb222 Second commit", "ccc333 First commit"], payload["commits"]
        )
        self.assertTrue(any(c[1:2] == ["log"] for c in calls))

    def test_dry_run_truncates_a_long_commit_list_with_a_count(self):
        stdout, code, calls = self._run(
            ref="v1.2.3",
            format="text",
            responses_overrides={
                "log_lines": ["h%d commit %d" % (i, i) for i in range(20)],
                "rev_list_count": 137,
            },
        )
        self.assertIn("... and 117 more", stdout)

    def test_commit_log_failure_does_not_block_the_dry_run(self):
        from lifetxt import cli

        args = argparse.Namespace(
            yes=False,
            ref="v1.2.3",
            remote=None,
            repo=None,
            timeout=10,
            format="json",
            config_data={},
        )

        def run(cmd, **kwargs):
            tail = cmd[1:]
            if tail == ["rev-parse", "--show-toplevel"]:
                return _FakeGitResult(stdout="C:/fake/repo\n")
            if tail == ["status", "--porcelain"]:
                return _FakeGitResult(stdout="")
            if tail == ["symbolic-ref", "-q", "--short", "HEAD"]:
                return _FakeGitResult(stdout="main\n")
            if tail[:1] == ["fetch"]:
                return _FakeGitResult(stdout="")
            if tail == ["rev-parse", "HEAD"]:
                return _FakeGitResult(stdout="aaa111\n")
            if tail == ["rev-parse", "FETCH_HEAD"]:
                return _FakeGitResult(stdout="bbb222\n")
            if tail[:2] == ["merge-base", "--is-ancestor"]:
                return _FakeGitResult(returncode=1)
            if tail[:1] == ["log"] or tail[:1] == ["rev-list"]:
                return _FakeGitResult(returncode=128, stderr="fatal: bad range")
            raise AssertionError("Unexpected git invocation: %s" % cmd)

        buffer = io.StringIO()
        with mock.patch("subprocess.run", side_effect=run):
            with mock.patch("sys.stdout", buffer):
                code = cli.command_update(args)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(0, code)
        self.assertEqual("update_available_dry_run", payload["status"])
        self.assertEqual([], payload["commits"])
        self.assertEqual(0, payload["commit_count"])

    def test_dirty_working_tree_is_refused(self):
        from lifetxt import cli

        args = argparse.Namespace(
            yes=False,
            ref="v1.2.3",
            remote=None,
            repo=None,
            timeout=10,
            format="text",
            config_data={},
        )

        def run(cmd, **kwargs):
            tail = cmd[1:]
            if tail == ["rev-parse", "--show-toplevel"]:
                return _FakeGitResult(stdout="C:/fake/repo\n")
            if tail == ["status", "--porcelain"]:
                return _FakeGitResult(stdout=" M dirty_file.py\n")
            raise AssertionError("Should not proceed past the dirty check: %s" % cmd)

        with mock.patch("subprocess.run", side_effect=run):
            with self.assertRaises(ValueError) as ctx:
                cli.command_update(args)
        self.assertIn("uncommitted changes", str(ctx.exception))

    def test_detached_head_is_refused(self):
        with self.assertRaises(ValueError) as ctx:
            self._run(ref="v1.2.3", responses_overrides={"detached": True})
        self.assertIn("detached HEAD", str(ctx.exception))

    def test_non_git_install_is_refused(self):
        from lifetxt import cli

        args = argparse.Namespace(
            yes=False,
            ref="v1.2.3",
            remote=None,
            repo=None,
            timeout=10,
            format="text",
            config_data={},
        )

        def run(cmd, **kwargs):
            return _FakeGitResult(returncode=128, stderr="not a git repository")

        with mock.patch("subprocess.run", side_effect=run):
            with self.assertRaises(ValueError) as ctx:
                cli.command_update(args)
        self.assertIn("git-based install", str(ctx.exception))

    def test_fetch_failure_fails_loudly(self):
        with self.assertRaises(ValueError) as ctx:
            self._run(ref="v1.2.3", responses_overrides={"fetch_fails": True})
        self.assertIn("git fetch", str(ctx.exception))

    def test_merge_failure_fails_loudly(self):
        with self.assertRaises(ValueError) as ctx:
            self._run(ref="v1.2.3", yes=True, responses_overrides={"merge_fails": True})
        self.assertIn("fast-forward", str(ctx.exception))

    def test_git_not_found_fails_loudly(self):
        from lifetxt import cli

        args = argparse.Namespace(
            yes=False,
            ref="v1.2.3",
            remote=None,
            repo=None,
            timeout=10,
            format="text",
            config_data={},
        )
        with mock.patch("subprocess.run", side_effect=FileNotFoundError()):
            with self.assertRaises(ValueError) as ctx:
                cli.command_update(args)
        self.assertIn("requires git", str(ctx.exception))

    def test_git_timeout_fails_loudly(self):
        import subprocess

        from lifetxt import cli

        args = argparse.Namespace(
            yes=False,
            ref="v1.2.3",
            remote=None,
            repo=None,
            timeout=10,
            format="text",
            config_data={},
        )
        with mock.patch(
            "subprocess.run",
            side_effect=subprocess.TimeoutExpired(cmd="git", timeout=10),
        ):
            with self.assertRaises(ValueError) as ctx:
                cli.command_update(args)
        self.assertIn("timed out", str(ctx.exception))

    def test_option_like_ref_is_rejected(self):
        with self.assertRaises(ValueError):
            self._run(ref="--upload-pack=evil")

    def test_option_like_remote_is_rejected(self):
        with self.assertRaises(ValueError):
            self._run(ref="v1.2.3", remote="--evil")

    def test_no_ref_and_no_release_found_does_nothing(self):
        from lifetxt import cli

        args = argparse.Namespace(
            yes=False,
            ref=None,
            remote=None,
            repo=None,
            timeout=10,
            format="text",
            config_data={},
        )

        def run(cmd, **kwargs):
            tail = cmd[1:]
            if tail == ["rev-parse", "--show-toplevel"]:
                return _FakeGitResult(stdout="C:/fake/repo\n")
            if tail == ["status", "--porcelain"]:
                return _FakeGitResult(stdout="")
            if tail == ["symbolic-ref", "-q", "--short", "HEAD"]:
                return _FakeGitResult(stdout="main\n")
            raise AssertionError("Should not reach git fetch: %s" % cmd)

        with mock.patch("subprocess.run", side_effect=run):
            with mock.patch("lifetxt.cli.urlopen") as opener:
                opener.side_effect = [
                    HTTPError("url", 404, "Not Found", {}, None),
                    _FakeGithubResponse([]),
                ]
                buffer = io.StringIO()
                with mock.patch("sys.stdout", buffer):
                    code = cli.command_update(args)
        self.assertEqual(0, code)
        self.assertIn("nothing to", buffer.getvalue())

    def test_explicit_ref_skips_the_github_api_entirely(self):
        with mock.patch("lifetxt.cli.urlopen") as opener:
            self._run(ref="v1.2.3")
            opener.assert_not_called()

    def test_update_is_wired_into_the_real_cli(self):
        from lifetxt import cli

        parser = cli.build_parser()
        args = parser.parse_args(["update", "--format", "json"])
        self.assertIs(cli.command_update, args.func)


class LifeTxtAssignCliTests(unittest.TestCase):
    def test_assign_updates_assignee_by_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_login id:T001 assignee:alice\n")
            stdout, stderr, code = run_cli("assign", life_file, "T001", "--to", "bob")
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("assignee:bob", content)
            self.assertNotIn("assignee:alice", content)

    def test_assign_adds_assignee_when_none_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_login id:T001\n")
            stdout, stderr, code = run_cli("assign", life_file, "T001", "--to", "carol")
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("assignee:carol", content)

    def test_assign_fails_on_missing_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_login id:T001\n")
            stdout, stderr, code = run_cli("assign", life_file, "T999", "--to", "bob")
            self.assertEqual(1, code)
            self.assertIn("T999", stderr)

    def test_assign_notify_appends_M_item(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_login id:T001\n")
            stdout, stderr, code = run_cli(
                "assign", life_file, "T001", "--to", "dave", "--notify"
            )
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("[ ] M", content)
            self.assertIn("recipient:dave", content)


class LifeTxtHealthCliTests(unittest.TestCase):
    def test_health_clean_file_returns_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug\n")
            stdout, stderr, code = run_cli("health", life_file)
            self.assertEqual(0, code, stderr)
            self.assertIn("OK", normalize_newlines(stdout))

    def test_health_w303_overdue_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Old_task due:2020-01-01\n")
            stdout, stderr, code = run_cli("health", life_file)
            self.assertEqual(1, code)
            self.assertIn("W303", normalize_newlines(stdout))

    def test_health_w303_upcoming_task(self):
        import datetime

        soon = (datetime.date.today() + datetime.timedelta(days=3)).isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Upcoming_task due:%s\n" % soon)
            stdout, stderr, code = run_cli("health", life_file)
            self.assertEqual(1, code)
            self.assertIn("W303", normalize_newlines(stdout))

    def test_health_json_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Old_task due:2020-01-01\n")
            stdout, stderr, code = run_cli("health", life_file, "--format", "json")
            issues = json.loads(stdout)
            self.assertIsInstance(issues, list)
            self.assertTrue(len(issues) > 0)
            self.assertIn("code", issues[0])
            codes = [issue["code"] for issue in issues]
            self.assertIn("W303", codes)

    def test_health_reports_blocked_items_w305(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write(
                    "[ ] T Setup id:task_setup\n"
                    "[ ] T Report id:task_report depends_on:task_setup\n"
                )
            stdout, stderr, code = run_cli("health", life_file, "--format", "json")
            issues = json.loads(stdout)
            codes = [issue["code"] for issue in issues]
            self.assertEqual(1, code)
            self.assertEqual("", stderr)
            self.assertIn("W305", codes)
            issue = [entry for entry in issues if entry["code"] == "W305"][0]
            self.assertEqual("Report", issue["title"])
            self.assertEqual("task_setup", issue["blocked_by"])

    def test_health_w302_open_habit_no_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] H Daily_exercise repeat:daily\n")
            stdout, stderr, code = run_cli("health", life_file)
            self.assertEqual(1, code)
            self.assertIn("W302", normalize_newlines(stdout))


class LifeTxtInboxCliTests(unittest.TestCase):
    def test_inbox_empty_when_all_classified(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug project:work due:2026-12-01\n")
            stdout, stderr, code = run_cli("inbox", life_file)
            self.assertEqual(0, code, stderr)
            self.assertIn("empty", normalize_newlines(stdout).lower())

    def test_inbox_shows_unclassified_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Buy_milk\n")
            stdout, stderr, code = run_cli("inbox", life_file)
            self.assertEqual(0, code, stderr)
            self.assertIn("Buy_milk", normalize_newlines(stdout))

    def test_inbox_excludes_task_with_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Buy_milk project:shopping\n[ ] T Fix_bug\n")
            stdout, stderr, code = run_cli("inbox", life_file)
            self.assertEqual(0, code, stderr)
            self.assertNotIn("Buy_milk", normalize_newlines(stdout))
            self.assertIn("Fix_bug", normalize_newlines(stdout))

    def test_inbox_json_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Unclassified_task\n")
            stdout, stderr, code = run_cli("inbox", life_file, "--format", "json")
            self.assertEqual(0, code, stderr)
            items = json.loads(stdout)
            self.assertEqual(1, len(items))
            self.assertEqual("Unclassified_task", items[0]["title"])


class LifeTxtCleanupCliTests(unittest.TestCase):
    def test_cleanup_ok_with_clean_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug id:T001 project:work\n")
            stdout, stderr, code = run_cli("cleanup", life_file)
            self.assertEqual(0, code, stderr)
            self.assertIn("OK", normalize_newlines(stdout))

    def test_cleanup_reports_missing_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T No_id_here project:work\n")
            stdout, stderr, code = run_cli("cleanup", life_file)
            self.assertEqual(0, code, stderr)
            normalized = normalize_newlines(stdout)
            self.assertIn("ids", normalized)
            self.assertIn("missing", normalized)

    def test_cleanup_json_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T No_id_here\n")
            stdout, stderr, code = run_cli("cleanup", life_file, "--format", "json")
            self.assertEqual(0, code, stderr)
            suggestions = json.loads(stdout)
            self.assertIsInstance(suggestions, list)
            checks = [s["check"] for s in suggestions]
            self.assertIn("ids", checks)


class LifeTxtUndoCliTests(unittest.TestCase):
    def _cfg(self, tmp):
        """Return a --config path that isolates undo/backup dirs inside tmp."""
        cfg_path = os.path.join(tmp, ".lifetxt.json")
        with open(cfg_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "undo": {"dir": os.path.join(tmp, "undo")},
                    "backup": {"dir": os.path.join(tmp, "backup")},
                },
                f,
            )
        return cfg_path

    def test_undo_restores_previous_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._cfg(tmp)
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_one id:T001\n")
            run_cli("--config", cfg, "done", life_file, "T001")
            with open(life_file, encoding="utf-8") as fh:
                content_after_done = fh.read()
            self.assertIn("[x]", content_after_done)
            stdout, stderr, code = run_cli("--config", cfg, "undo", life_file)
            self.assertEqual(0, code, stderr)
            self.assertIn("Restored", normalize_newlines(stdout))
            with open(life_file, encoding="utf-8") as fh:
                restored = fh.read()
            self.assertIn("[ ]", restored)

    def test_undo_list_shows_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._cfg(tmp)
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_one id:T001\n")
            run_cli("--config", cfg, "done", life_file, "T001")
            stdout, stderr, code = run_cli("--config", cfg, "undo", life_file, "--list")
            self.assertEqual(0, code, stderr)
            self.assertIn("op=done", normalize_newlines(stdout))

    def test_undo_no_history_is_graceful(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._cfg(tmp)
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_one\n")
            stdout, stderr, code = run_cli("--config", cfg, "undo", life_file)
            self.assertEqual(0, code, stderr)
            self.assertIn("No undo history", normalize_newlines(stdout))

    def test_undo_dry_run_previews_without_mutating(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._cfg(tmp)
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_one id:T001\n")
            run_cli("--config", cfg, "done", life_file, "T001")
            with open(life_file, encoding="utf-8") as fh:
                content_after_done = fh.read()

            stdout, stderr, code = run_cli(
                "--config", cfg, "undo", life_file, "--dry-run"
            )
            self.assertEqual(0, code, stderr)
            self.assertIn("[dry-run]", normalize_newlines(stdout))
            self.assertIn("op=done", normalize_newlines(stdout))

            # Neither the target file nor the undo stack were touched.
            with open(life_file, encoding="utf-8") as fh:
                self.assertEqual(content_after_done, fh.read())
            list_stdout, _, _ = run_cli("--config", cfg, "undo", life_file, "--list")
            self.assertIn("1 snapshot(s)", normalize_newlines(list_stdout))

            # The real undo still works afterward (snapshot was not consumed).
            stdout, stderr, code = run_cli("--config", cfg, "undo", life_file)
            self.assertEqual(0, code, stderr)
            self.assertIn("Restored", normalize_newlines(stdout))

    def test_undo_dry_run_with_no_history_is_graceful(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._cfg(tmp)
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_one\n")
            stdout, stderr, code = run_cli(
                "--config", cfg, "undo", life_file, "--dry-run"
            )
            self.assertEqual(0, code, stderr)
            self.assertIn("No undo history", normalize_newlines(stdout))

    def test_undo_list_and_dry_run_together_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._cfg(tmp)
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_one id:T001\n")
            run_cli("--config", cfg, "done", life_file, "T001")
            stdout, stderr, code = run_cli(
                "--config", cfg, "undo", life_file, "--list", "--dry-run"
            )
            self.assertNotEqual(0, code)
            self.assertIn("either --list or --dry-run", stderr)

    def test_undo_quick_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._cfg(tmp)
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Existing\n")
            run_cli("--config", cfg, "quick", "--append", life_file, "New_task")
            stdout, stderr, code = run_cli("--config", cfg, "undo", life_file, "--list")
            self.assertEqual(0, code, stderr)
            self.assertIn("op=quick", normalize_newlines(stdout))


class LifeTxtReviewCliTests(unittest.TestCase):
    def _make_file(self, tmp, content):
        life_file = os.path.join(tmp, "life.txt")
        with open(life_file, "w", encoding="utf-8") as f:
            f.write(content)
        return life_file

    def test_review_text_shows_tasks(self):
        with tempfile.TemporaryDirectory() as tmp:
            today = __import__("datetime").date.today().isoformat()
            content = (
                "[x] T Finished_task done:%s id:T001\n[ ] T Open_task id:T002\n"
            ) % today
            life_file = self._make_file(tmp, content)
            stdout, stderr, code = run_cli("review", life_file, "--week")
            self.assertEqual(0, code, stderr)
            out = normalize_newlines(stdout)
            self.assertIn("Completed:", out)
            self.assertIn("Open:", out)

    def test_review_json_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            today = __import__("datetime").date.today().isoformat()
            content = (
                "[x] T Done_task done:%s id:T001\n[ ] T Open_task id:T002\n" % today
            )
            life_file = self._make_file(tmp, content)
            stdout, stderr, code = run_cli(
                "review", life_file, "--week", "--format", "json"
            )
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertIn("completed_tasks", data)
            self.assertIn("open_tasks", data)
            self.assertIn("range", data)
            self.assertEqual(1, data["completed_tasks"])
            self.assertEqual(1, data["open_tasks"])

    def test_review_month_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = (
                "[x] T January_task done:2026-01-15 id:T001\n"
                "[x] T February_task done:2026-02-10 id:T002\n"
            )
            life_file = self._make_file(tmp, content)
            stdout, stderr, code = run_cli(
                "review", life_file, "--month", "2026-01", "--format", "json"
            )
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertEqual(1, data["completed_tasks"])

    def test_review_habit_completion_rate(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = "[x] H Exercise\n[x] H Exercise\n[ ] H Exercise\n"
            life_file = self._make_file(tmp, content)
            stdout, stderr, code = run_cli(
                "review", life_file, "--week", "--format", "json"
            )
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertIn("Exercise", data["habits"])
            h = data["habits"]["Exercise"]
            self.assertEqual(2, h["done"])
            self.assertEqual(1, h["open"])
            self.assertEqual(67, h["completion_rate"])

    def test_review_elapsed_by_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = (
                "[x] T Work_task project:projectA elapsed:1h30m done:2026-01-15 id:T001\n"
                "[x] T Other_task project:projectB elapsed:45m done:2026-01-15 id:T002\n"
            )
            life_file = self._make_file(tmp, content)
            stdout, stderr, code = run_cli(
                "review", life_file, "--month", "2026-01", "--format", "json"
            )
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertIn("projectA", data["elapsed_by_project"])
            self.assertIn("projectB", data["elapsed_by_project"])


class ReviewRangeResolutionTests(unittest.TestCase):
    """Unit coverage for the shared review window resolution used by the
    CLI review command, GET /api/review, and the MCP get_review tool."""

    def test_week_range_is_monday_to_sunday(self):
        import datetime
        from lifetxt.review import resolve_review_range

        wednesday = datetime.date(2026, 7, 8)
        start, end = resolve_review_range(week=True, today=wednesday)
        self.assertEqual(datetime.date(2026, 7, 6), start)
        self.assertEqual(datetime.date(2026, 7, 12), end)

    def test_month_range_covers_whole_month(self):
        import datetime
        from lifetxt.review import resolve_review_range

        start, end = resolve_review_range(month="2026-02")
        self.assertEqual(datetime.date(2026, 2, 1), start)
        self.assertEqual(datetime.date(2026, 2, 28), end)

    def test_from_to_defaults_fill_week_start_and_today(self):
        import datetime
        from lifetxt.review import resolve_review_range

        today = datetime.date(2026, 7, 7)
        start, end = resolve_review_range(today=today)
        self.assertEqual(datetime.date(2026, 7, 6), start)
        self.assertEqual(today, end)
        start, end = resolve_review_range(from_date="2026-06-01", today=today)
        self.assertEqual(datetime.date(2026, 6, 1), start)
        self.assertEqual(today, end)

    def test_invalid_selectors_raise_value_error(self):
        from lifetxt.review import resolve_review_range

        with self.assertRaises(ValueError):
            resolve_review_range(month="2026/02")
        with self.assertRaises(ValueError):
            resolve_review_range(from_date="junk")
        with self.assertRaises(ValueError):
            resolve_review_range(to_date="2026-13-99")


class LifeTxtW225Tests(unittest.TestCase):
    def test_w225_fires_for_completed_parent_with_open_child(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write(
                    "[x] T Parent_task id:P001\n[ ] T Child_task parent:P001 id:C001\n"
                )
            stdout, stderr, code = run_cli("check", life_file)
            out = normalize_newlines(stdout + stderr)
            self.assertIn("W225", out)

    def test_w225_no_fire_when_all_children_done(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write(
                    "[x] T Parent_task id:P001\n[x] T Child_task parent:P001 id:C001\n"
                )
            stdout, stderr, code = run_cli("check", life_file)
            out = normalize_newlines(stdout + stderr)
            self.assertNotIn("W225", out)

    def test_w225_no_fire_for_open_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write(
                    "[ ] T Parent_task id:P001\n[ ] T Child_task parent:P001 id:C001\n"
                )
            stdout, stderr, code = run_cli("check", life_file)
            out = normalize_newlines(stdout + stderr)
            self.assertNotIn("W225", out)

    def test_w225_fires_for_canceled_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write(
                    "[-] T Canceled_parent id:P001\n"
                    "[ ] T Orphan_child parent:P001 id:C001\n"
                )
            stdout, stderr, code = run_cli("check", life_file)
            out = normalize_newlines(stdout + stderr)
            self.assertIn("W225", out)


class LifeTxtInitYesTests(unittest.TestCase):
    def test_init_yes_creates_files_without_prompts(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            config_file = os.path.join(tmp, ".lifetxt.json")
            stdout, stderr, code = run_cli(
                "init",
                "--file",
                life_file,
                "--config-output",
                config_file,
                "--yes",
            )
            self.assertEqual(0, code, stderr)
            self.assertTrue(os.path.exists(life_file))
            self.assertTrue(os.path.exists(config_file))
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("#! self: self", content)
            self.assertIn("#! timezone: UTC", content)

    def test_init_yes_with_name_uses_provided_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            config_file = os.path.join(tmp, ".lifetxt.json")
            run_cli(
                "init",
                "--file",
                life_file,
                "--config-output",
                config_file,
                "--yes",
                "--name",
                "alice",
            )
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("#! self: alice", content)

    def test_init_yes_overwrite_without_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            config_file = os.path.join(tmp, ".lifetxt.json")
            # Create existing file
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("# existing\n")
            stdout, stderr, code = run_cli(
                "init",
                "--file",
                life_file,
                "--config-output",
                config_file,
                "--yes",
            )
            self.assertEqual(0, code, stderr)
            # Should have overwritten without prompting
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("#! self:", content)


class LifeTxtCheckIgnoreTests(unittest.TestCase):
    def test_check_ignore_suppresses_w225(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write(
                    "[x] T Parent_task id:P001\n[ ] T Child_task id:C001 parent:P001\n"
                )
            stdout, stderr, code = run_cli("check", life_file, "--ignore", "W225")
            self.assertEqual(0, code, stderr)
            self.assertNotIn("W225", normalize_newlines(stdout))

    def test_check_ignore_multiple_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Task est:90m\n")
            stdout, stderr, code = run_cli("check", life_file, "--ignore", "W222")
            self.assertEqual(0, code, stderr)
            self.assertNotIn("W222", normalize_newlines(stdout))

    def test_check_w225_shows_hint(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write(
                    "[x] T Parent_task id:P001\n[ ] T Child_task id:C001 parent:P001\n"
                )
            stdout, stderr, code = run_cli("check", life_file)
            self.assertIn("W225", normalize_newlines(stdout))
            self.assertIn("Hint", normalize_newlines(stdout))
            self.assertIn("adopt", normalize_newlines(stdout))

    def test_check_ignore_comma_separated(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[x] T Parent id:P001\n[ ] T Child parent:P001 est:90m\n")
            stdout, stderr, code = run_cli("check", life_file, "--ignore", "W225,W222")
            self.assertEqual(0, code, stderr)
            self.assertNotIn("W225", normalize_newlines(stdout))
            self.assertNotIn("W222", normalize_newlines(stdout))


class LifeTxtAssignTextTests(unittest.TestCase):
    def test_assign_text_selects_by_title(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_login_bug id:T001 assignee:alice\n")
            stdout, stderr, code = run_cli(
                "assign", life_file, "--text", "Fix_login", "--to", "bob"
            )
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("assignee:bob", content)
            self.assertNotIn("assignee:alice", content)

    def test_assign_text_no_match_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_login id:T001\n")
            stdout, stderr, code = run_cli(
                "assign", life_file, "--text", "nonexistent", "--to", "bob"
            )
            self.assertEqual(1, code)
            self.assertIn("nonexistent", stderr)

    def test_assign_requires_id_or_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_login id:T001\n")
            stdout, stderr, code = run_cli("assign", life_file, "--to", "bob")
            self.assertEqual(1, code)


class LifeTxtHealthExtTests(unittest.TestCase):
    def test_health_jsonl_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Old_task due:2020-01-01\n")
            stdout, stderr, code = run_cli("health", life_file, "--format", "jsonl")
            self.assertEqual(1, code)
            lines = [
                line for line in normalize_newlines(stdout).splitlines() if line.strip()
            ]
            self.assertGreater(len(lines), 0)
            records = [json.loads(line) for line in lines]
            codes = [r["code"] for r in records]
            self.assertIn("W303", codes)

    def test_health_type_filter_restricts_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write(
                    "[ ] T Old_task due:2020-01-01\n[ ] H Daily_habit repeat:daily\n"
                )
            stdout, stderr, code = run_cli("health", life_file, "--type", "H")
            self.assertEqual(1, code)
            normalized = normalize_newlines(stdout)
            self.assertIn("W302", normalized)
            self.assertNotIn("W303", normalized)

    def test_health_w301_suppressed_for_deferred_items(self):
        import datetime as _dt

        old_date = (_dt.date.today() - _dt.timedelta(days=60)).isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[>] T Deferred_task updated:%s\n" % old_date)
            stdout, stderr, code = run_cli("health", life_file, "--since", "30")
            self.assertEqual(0, code)
            self.assertNotIn("W301", normalize_newlines(stdout))


class LifeTxtReviewJsonlTests(unittest.TestCase):
    def test_review_jsonl_returns_single_line_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[x] T Done_task done:2026-06-01\n")
            stdout, stderr, code = run_cli("review", life_file, "--format", "jsonl")
            self.assertEqual(0, code, stderr)
            lines = [
                line for line in normalize_newlines(stdout).splitlines() if line.strip()
            ]
            self.assertEqual(1, len(lines))
            record = json.loads(lines[0])
            self.assertIn("range", record)
            self.assertIn("completed_tasks", record)

    def test_review_jsonl_no_pretty_indentation(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Open_task\n")
            stdout, stderr, code = run_cli("review", life_file, "--format", "jsonl")
            self.assertEqual(0, code, stderr)
            output = normalize_newlines(stdout).strip()
            self.assertNotIn("\n  ", output)


class LifeTxtArchiveOrphanTests(unittest.TestCase):
    SOURCE_WITH_CHILDREN = (
        "[x] T Parent_done id:P001 done:2026-01-01\n"
        "[ ] T Child_open id:C001 parent:P001\n"
        "[ ] T Unrelated id:U001\n"
    )

    def test_archive_orphan_block_refuses_when_open_children(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(self.SOURCE_WITH_CHILDREN)
            stdout, stderr, code = run_cli(
                "archive", src, "--dest", dest, "--yes", "--orphan-children", "block"
            )
            self.assertEqual(1, code)
            normalized = normalize_newlines(stdout)
            self.assertIn("P001", normalized)
            self.assertFalse(os.path.exists(dest))

    def test_archive_orphan_adopt_moves_children_as_canceled(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(self.SOURCE_WITH_CHILDREN)
            stdout, stderr, code = run_cli(
                "archive", src, "--dest", dest, "--yes", "--orphan-children", "adopt"
            )
            self.assertEqual(0, code, stderr)
            archive_content = open(dest, encoding="utf-8").read()
            self.assertIn("Parent_done", archive_content)
            self.assertIn("Child_open", archive_content)
            self.assertIn("[-]", archive_content)
            src_content = open(src, encoding="utf-8").read()
            self.assertNotIn("Child_open", src_content)

    def test_archive_orphan_promote_archives_parent_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(self.SOURCE_WITH_CHILDREN)
            stdout, stderr, code = run_cli(
                "archive", src, "--dest", dest, "--yes", "--orphan-children", "promote"
            )
            self.assertEqual(0, code, stderr)
            archive_content = open(dest, encoding="utf-8").read()
            self.assertIn("Parent_done", archive_content)
            self.assertNotIn("Child_open", archive_content)
            src_content = open(src, encoding="utf-8").read()
            self.assertIn("Child_open", src_content)
            self.assertNotIn("parent:P001", src_content)

    def test_archive_orphan_dry_run_block_shows_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(self.SOURCE_WITH_CHILDREN)
            stdout, stderr, code = run_cli("archive", src, "--dest", dest, "--dry-run")
            self.assertEqual(1, code)
            self.assertIn("P001", normalize_newlines(stdout))
            self.assertFalse(os.path.exists(dest))

    def test_archive_no_orphan_when_children_done(self):
        content = (
            "[x] T Parent_done id:P001 done:2026-01-01\n"
            "[x] T Child_done id:C001 parent:P001 done:2026-01-02\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(content)
            stdout, stderr, code = run_cli("archive", src, "--dest", dest, "--yes")
            self.assertEqual(0, code, stderr)
            archive_content = open(dest, encoding="utf-8").read()
            self.assertIn("Parent_done", archive_content)
            self.assertIn("Child_done", archive_content)


class LifeTxtArchiveExternalRefsTests(unittest.TestCase):
    def test_archive_warns_on_external_ref_by_default(self):
        content = (
            "[x] T Done_task id:T001 done:2026-01-01\n"
            "[ ] T Open_blocker depends_on:T001\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(content)
            stdout, stderr, code = run_cli("archive", src, "--dest", dest, "--yes")
            self.assertEqual(0, code, stderr)
            out = normalize_newlines(stdout)
            self.assertIn("Warning", out)
            self.assertIn("T001", out)
            archive_content = open(dest, encoding="utf-8").read()
            self.assertIn("Done_task", archive_content)

    def test_archive_block_on_external_refs_exits_nonzero(self):
        content = (
            "[x] T Done_task id:T001 done:2026-01-01\n"
            "[ ] T Open_blocker depends_on:T001\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(content)
            stdout, stderr, code = run_cli(
                "archive", src, "--dest", dest, "--yes", "--block-on-external-refs"
            )
            self.assertEqual(1, code)
            out = normalize_newlines(stdout)
            self.assertIn("Blocked", out)
            self.assertFalse(os.path.exists(dest))

    def test_archive_no_external_refs_no_warning(self):
        content = (
            "[x] T Done_task id:T001 done:2026-01-01\n[ ] T Unrelated_task id:T002\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(content)
            stdout, stderr, code = run_cli("archive", src, "--dest", dest, "--yes")
            self.assertEqual(0, code, stderr)
            out = normalize_newlines(stdout)
            self.assertNotIn("Warning", out)

    def test_archive_dry_run_shows_external_ref_warning(self):
        content = (
            "[x] T Done_task id:T001 done:2026-01-01\n[ ] T Ref_task depends_on:T001\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(content)
            stdout, stderr, code = run_cli("archive", src, "--dest", dest, "--dry-run")
            self.assertEqual(0, code, stderr)
            out = normalize_newlines(stdout)
            self.assertIn("Warning", out)
            self.assertIn("T001", out)
            self.assertIn("dry run", out)
            self.assertFalse(os.path.exists(dest))


class LifeTxtCleanupArchiveHintTests(unittest.TestCase):
    def test_cleanup_suggests_archive_for_many_old_done_items(self):
        import datetime as _dt

        old_date = (_dt.date.today() - _dt.timedelta(days=100)).isoformat()
        lines = ""
        for i in range(12):
            lines += "[x] T Old_task_%d id:T%03d done:%s\n" % (i, i, old_date)
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write(lines)
            stdout, stderr, code = run_cli("cleanup", life_file)
            self.assertEqual(0, code, stderr)
            normalized = normalize_newlines(stdout)
            self.assertIn("archive", normalized.lower())

    def test_cleanup_no_archive_hint_for_few_old_items(self):
        import datetime as _dt

        old_date = (_dt.date.today() - _dt.timedelta(days=100)).isoformat()
        lines = "[x] T Old_task id:T001 done:%s\n" % old_date
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write(lines)
            stdout, stderr, code = run_cli("cleanup", life_file)
            self.assertEqual(0, code, stderr)
            normalized = normalize_newlines(stdout)
            self.assertNotIn("archive", normalized.lower())


class LifeTxtAssignFromUserEdgeCaseTests(unittest.TestCase):
    def test_assign_from_user_empty_string_falls_back_to_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Task id:T001\n")
            stdout, stderr, code = run_cli(
                "assign",
                life_file,
                "T001",
                "--to",
                "bob",
                "--notify",
                "--from-user",
                "",
            )
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("sender:self", content)

    def test_assign_from_user_without_notify_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Task id:T001\n")
            stdout, stderr, code = run_cli(
                "assign", life_file, "T001", "--to", "bob", "--from-user", "alice"
            )
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertNotIn("sender:", content)
            self.assertIn("assignee:bob", content)


class LifeTxtReviewJournalBodyTests(unittest.TestCase):
    def _make_file(self, tmp, content):
        life_file = os.path.join(tmp, "life.txt")
        with open(life_file, "w", encoding="utf-8") as f:
            f.write(content)
        return life_file

    def test_review_journal_body_shown_in_text_output(self):
        import datetime as _dt

        today = _dt.date.today().isoformat()
        content = '[ ] J Morning_notes on:%s body:"Had_a_great_day"\n' % today
        with tempfile.TemporaryDirectory() as tmp:
            life_file = self._make_file(tmp, content)
            stdout, stderr, code = run_cli("review", life_file, "--week")
            self.assertEqual(0, code, stderr)
            out = normalize_newlines(stdout)
            self.assertIn("Morning_notes", out)
            self.assertIn("Had_a_great_day", out)

    def test_review_journal_no_body_still_shows_title(self):
        import datetime as _dt

        today = _dt.date.today().isoformat()
        content = "[ ] J Evening_notes on:%s\n" % today
        with tempfile.TemporaryDirectory() as tmp:
            life_file = self._make_file(tmp, content)
            stdout, stderr, code = run_cli("review", life_file, "--week")
            self.assertEqual(0, code, stderr)
            out = normalize_newlines(stdout)
            self.assertIn("Evening_notes", out)

    def test_review_journal_body_truncated_at_200_chars(self):
        import datetime as _dt

        today = _dt.date.today().isoformat()
        long_body = "x" * 300
        content = '[ ] J Long_entry on:%s body:"%s"\n' % (today, long_body)
        with tempfile.TemporaryDirectory() as tmp:
            life_file = self._make_file(tmp, content)
            stdout, stderr, code = run_cli("review", life_file, "--week")
            self.assertEqual(0, code, stderr)
            out = normalize_newlines(stdout)
            self.assertIn("x" * 200, out)
            self.assertNotIn("x" * 201, out)

    def test_review_journal_body_in_json_output(self):
        import datetime as _dt

        today = _dt.date.today().isoformat()
        content = '[ ] J Morning_notes on:%s body:"Had_a_great_day"\n' % today
        with tempfile.TemporaryDirectory() as tmp:
            life_file = self._make_file(tmp, content)
            stdout, stderr, code = run_cli(
                "review", life_file, "--week", "--format", "json"
            )
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertEqual(1, data["journals"])
            self.assertIn("journal_entries", data)
            entries = data["journal_entries"]
            self.assertEqual(1, len(entries))
            self.assertEqual("Morning_notes", entries[0]["title"])
            self.assertIn("Had_a_great_day", entries[0]["excerpt"])


class LifeTxtArchivePreserveStructureTests(unittest.TestCase):
    SOURCE = (
        "# Tasks section\n"
        "[x] T Done_task id:T001 done:2026-01-01\n"
        "\n"
        "# Notes section\n"
        "[ ] T Open_task id:T002\n"
    )

    def test_preserve_structure_keeps_comments_in_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(self.SOURCE)
            stdout, stderr, code = run_cli(
                "archive", src, "--dest", dest, "--yes", "--preserve-structure"
            )
            self.assertEqual(0, code, stderr)
            content = open(src, encoding="utf-8").read()
            self.assertIn("# Tasks section", content)
            self.assertIn("# Notes section", content)
            self.assertNotIn("Done_task", content)
            self.assertIn("Open_task", content)

    def test_preserve_structure_keeps_comments_in_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(self.SOURCE)
            stdout, stderr, code = run_cli(
                "archive", src, "--dest", dest, "--yes", "--preserve-structure"
            )
            self.assertEqual(0, code, stderr)
            archive_content = open(dest, encoding="utf-8").read()
            self.assertIn("# Tasks section", archive_content)
            self.assertIn("Done_task", archive_content)

    def test_preserve_structure_keeps_blank_lines_in_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(self.SOURCE)
            stdout, stderr, code = run_cli(
                "archive", src, "--dest", dest, "--yes", "--preserve-structure"
            )
            self.assertEqual(0, code, stderr)
            content = open(src, encoding="utf-8").read()
            self.assertIn("\n\n", content)

    def test_no_preserve_structure_omits_comments_from_archive_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "life.txt")
            dest = os.path.join(tmp, "archive.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write(self.SOURCE)
            stdout, stderr, code = run_cli("archive", src, "--dest", dest, "--yes")
            self.assertEqual(0, code, stderr)
            archive_content = open(dest, encoding="utf-8").read()
            self.assertNotIn("# Tasks section", archive_content)
            self.assertIn("Done_task", archive_content)


class LifeTxtAssignFromUserTests(unittest.TestCase):
    def test_assign_from_user_overrides_sender_in_notify(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Review_PR id:T001\n")
            stdout, stderr, code = run_cli(
                "assign",
                life_file,
                "T001",
                "--to",
                "bob",
                "--notify",
                "--from-user",
                "alice",
            )
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("sender:alice", content)
            self.assertIn("recipient:bob", content)

    def test_assign_without_from_user_uses_default_sender(self):
        with tempfile.TemporaryDirectory() as tmp:
            life_file = os.path.join(tmp, "life.txt")
            with open(life_file, "w", encoding="utf-8") as f:
                f.write("[ ] T Review_PR id:T001\n")
            stdout, stderr, code = run_cli(
                "assign", life_file, "T001", "--to", "bob", "--notify"
            )
            self.assertEqual(0, code, stderr)
            content = open(life_file, encoding="utf-8").read()
            self.assertIn("sender:self", content)
            self.assertIn("recipient:bob", content)


class LifeTxtLinksMermaidTests(unittest.TestCase):
    TEXT = (
        "[ ] T Root id:root_001\n"
        "[x] T Done id:done_001\n"
        "[ ] T Child id:child_001 depends_on:root_001 parent:done_001\n"
    )

    def test_mermaid_starts_with_graph_lr(self):
        stdout, stderr, code = run_cli(
            "links", "--format", "mermaid", input_text=self.TEXT
        )
        self.assertEqual(0, code, stderr)
        self.assertTrue(normalize_newlines(stdout).startswith("graph LR"))

    def test_mermaid_contains_node_ids(self):
        stdout, stderr, code = run_cli(
            "links", "--format", "mermaid", input_text=self.TEXT
        )
        self.assertEqual(0, code, stderr)
        out = normalize_newlines(stdout)
        self.assertIn("root_001", out)
        self.assertIn("child_001", out)

    def test_mermaid_contains_relation_edges(self):
        stdout, stderr, code = run_cli(
            "links", "--format", "mermaid", input_text=self.TEXT
        )
        self.assertEqual(0, code, stderr)
        out = normalize_newlines(stdout)
        self.assertIn("depends_on", out)
        self.assertIn("-->", out)

    def test_mermaid_done_node_has_class(self):
        stdout, stderr, code = run_cli(
            "links", "--format", "mermaid", input_text=self.TEXT
        )
        self.assertEqual(0, code, stderr)
        out = normalize_newlines(stdout)
        self.assertIn(":::done", out)
        self.assertIn("classDef done", out)

    def test_mermaid_no_links_still_outputs_graph(self):
        stdout, stderr, code = run_cli(
            "links", "--format", "mermaid", input_text="[ ] T Solo\n"
        )
        self.assertEqual(0, code, stderr)
        self.assertIn("graph LR", normalize_newlines(stdout))


class LifeTxtLinksDotTests(unittest.TestCase):
    TEXT = "[ ] T Task_A id:ta depends_on:tb\n[x] T Task_B id:tb\n"

    def test_dot_starts_with_digraph(self):
        stdout, stderr, code = run_cli("links", "--format", "dot", input_text=self.TEXT)
        self.assertEqual(0, code, stderr)
        self.assertIn("digraph links", normalize_newlines(stdout))

    def test_dot_contains_arrow_edges(self):
        stdout, stderr, code = run_cli("links", "--format", "dot", input_text=self.TEXT)
        self.assertEqual(0, code, stderr)
        out = normalize_newlines(stdout)
        self.assertIn("->", out)
        self.assertIn("depends_on", out)

    def test_dot_done_node_has_dashed_style(self):
        stdout, stderr, code = run_cli("links", "--format", "dot", input_text=self.TEXT)
        self.assertEqual(0, code, stderr)
        self.assertIn("style=dashed", normalize_newlines(stdout))

    def test_dot_no_links_outputs_empty_digraph(self):
        stdout, stderr, code = run_cli(
            "links", "--format", "dot", input_text="[ ] T Solo\n"
        )
        self.assertEqual(0, code, stderr)
        out = normalize_newlines(stdout)
        self.assertIn("digraph links", out)
        self.assertNotIn("->", out)


class LifeTxtLinksAnalyticsTests(unittest.TestCase):
    """lifetxt links --topo / --critical-path / --path (#564)."""

    TEXT = (
        "[ ] T A id:a depends_on:b\n"
        "[ ] T B id:b depends_on:c\n"
        "[ ] T C id:c\n"
        "[ ] T D id:d depends_on:c related:a\n"
    )
    CYCLE_TEXT = "[ ] T X id:x depends_on:y\n[ ] T Y id:y depends_on:x\n"

    def test_topo_text_output(self):
        stdout, stderr, code = run_cli("links", "--topo", input_text=self.TEXT)
        self.assertEqual(0, code, stderr)
        self.assertEqual(
            ["c", "b", "a", "d"], normalize_newlines(stdout).strip().split("\n")
        )

    def test_topo_json_output(self):
        stdout, stderr, code = run_cli(
            "links", "--topo", "--format", "json", input_text=self.TEXT
        )
        self.assertEqual(0, code, stderr)
        self.assertEqual(["c", "b", "a", "d"], json.loads(stdout)["order"])

    def test_topo_jsonl_output(self):
        stdout, stderr, code = run_cli(
            "links", "--topo", "--format", "jsonl", input_text=self.TEXT
        )
        self.assertEqual(0, code, stderr)
        lines = normalize_newlines(stdout).strip().split("\n")
        self.assertEqual(
            ["c", "b", "a", "d"], [json.loads(line)["id"] for line in lines]
        )

    def test_topo_refuses_a_cycle(self):
        stdout, stderr, code = run_cli("links", "--topo", input_text=self.CYCLE_TEXT)
        self.assertNotEqual(0, code)
        self.assertIn("dependency cycle", stderr)
        self.assertEqual("", stdout)

    def test_topo_conflicts_with_id(self):
        stdout, stderr, code = run_cli(
            "links", "--topo", "--id", "a", input_text=self.TEXT
        )
        self.assertNotEqual(0, code)
        self.assertIn("--topo", stderr)

    def test_critical_path_text_output(self):
        stdout, stderr, code = run_cli("links", "--critical-path", input_text=self.TEXT)
        self.assertEqual(0, code, stderr)
        self.assertIn("Critical path (3 steps): c -> b -> a", stdout)

    def test_critical_path_rooted_at_chain_id(self):
        stdout, stderr, code = run_cli(
            "links", "--critical-path", "--chain", "d", input_text=self.TEXT
        )
        self.assertEqual(0, code, stderr)
        self.assertIn("Critical path (2 steps): c -> d", stdout)

    def test_critical_path_json_output(self):
        stdout, stderr, code = run_cli(
            "links", "--critical-path", "--format", "json", input_text=self.TEXT
        )
        self.assertEqual(0, code, stderr)
        data = json.loads(stdout)
        self.assertEqual(3, data["length"])
        self.assertEqual(["c", "b", "a"], data["path"])

    def test_critical_path_refuses_a_cycle(self):
        stdout, stderr, code = run_cli(
            "links", "--critical-path", input_text=self.CYCLE_TEXT
        )
        self.assertNotEqual(0, code)
        self.assertIn("dependency cycle", stderr)

    def test_critical_path_unknown_chain_id_fails_loudly(self):
        stdout, stderr, code = run_cli(
            "links", "--critical-path", "--chain", "nope", input_text=self.TEXT
        )
        self.assertNotEqual(0, code)
        self.assertIn("nope", stderr)

    def test_path_text_output(self):
        stdout, stderr, code = run_cli(
            "links", "--path", "a", "d", input_text=self.TEXT
        )
        self.assertEqual(0, code, stderr)
        out = normalize_newlines(stdout)
        self.assertIn("a\n", out)
        self.assertIn("-> d (related, incoming)", out)

    def test_path_json_output(self):
        stdout, stderr, code = run_cli(
            "links", "--path", "a", "d", "--format", "json", input_text=self.TEXT
        )
        self.assertEqual(0, code, stderr)
        data = json.loads(stdout)
        self.assertEqual("a", data["from"])
        self.assertEqual("d", data["to"])
        self.assertEqual(["a", "d"], [hop["id"] for hop in data["path"]])

    def test_path_not_found(self):
        text = "[ ] T A id:a\n[ ] T B id:b\n"
        stdout, stderr, code = run_cli("links", "--path", "a", "b", input_text=text)
        self.assertEqual(0, code, stderr)
        self.assertIn("No path found", stdout)

    def test_path_conflicts_with_critical_path(self):
        stdout, stderr, code = run_cli(
            "links",
            "--path",
            "a",
            "d",
            "--critical-path",
            input_text=self.TEXT,
        )
        self.assertNotEqual(0, code)
        self.assertIn("--path", stderr)

    def test_links_help_shows_new_flags(self):
        stdout, stderr, code = run_cli("links", "--help")
        self.assertEqual(0, code, stderr)
        self.assertIn("--topo", stdout)
        self.assertIn("--critical-path", stdout)
        self.assertIn("--path", stdout)


class LifeTxtW219Tests(unittest.TestCase):
    def test_w219_no_warning_for_valid_interval(self):
        _items, diags = parse_text("[ ] H Meditate repeat:daily interval:2\n")
        self.assertFalse(any(d.code == "W219" for d in diags))

    def test_w219_fires_for_non_integer_interval(self):
        _items, diags = parse_text("[ ] H Meditate repeat:daily interval:every_other\n")
        self.assertTrue(any(d.code == "W219" for d in diags))

    def test_w219_no_warning_for_valid_count(self):
        _items, diags = parse_text("[ ] H Meditate repeat:weekly count:5\n")
        self.assertFalse(any(d.code == "W219" for d in diags))

    def test_w219_fires_for_non_integer_count(self):
        _items, diags = parse_text("[ ] H Meditate repeat:weekly count:five\n")
        self.assertTrue(any(d.code == "W219" for d in diags))


class LifeTxtReviewEdgeCaseTests(unittest.TestCase):
    def _make_file(self, tmp, content):
        path = os.path.join(tmp, "life.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path

    def test_review_custom_from_to_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = (
                "[x] T Task_in_range done:2026-03-15 id:T001\n"
                "[x] T Task_out_of_range done:2026-01-10 id:T002\n"
            )
            path = self._make_file(tmp, content)
            stdout, stderr, code = run_cli(
                "review",
                path,
                "--from",
                "2026-03-01",
                "--to",
                "2026-03-31",
                "--format",
                "json",
            )
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertEqual(1, data["completed_tasks"])

    def test_review_empty_period_returns_zero_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = "[x] T Old_task done:2025-01-01 id:T001\n"
            path = self._make_file(tmp, content)
            stdout, stderr, code = run_cli(
                "review",
                path,
                "--from",
                "2026-05-01",
                "--to",
                "2026-05-31",
                "--format",
                "json",
            )
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertEqual(0, data["completed_tasks"])

    def test_review_range_in_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._make_file(tmp, "[x] T Task done:2026-03-15 id:T001\n")
            stdout, stderr, code = run_cli(
                "review",
                path,
                "--from",
                "2026-03-01",
                "--to",
                "2026-03-31",
                "--format",
                "json",
            )
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertIn("range", data)
            self.assertIn("2026-03-01", str(data["range"]))
            self.assertIn("2026-03-31", str(data["range"]))

    def test_review_multi_file_aggregates_tasks(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = os.path.join(tmp, "a.txt")
            p2 = os.path.join(tmp, "b.txt")
            with open(p1, "w", encoding="utf-8") as f:
                f.write("[x] T Task_A done:2026-03-10 id:A001\n")
            with open(p2, "w", encoding="utf-8") as f:
                f.write("[x] T Task_B done:2026-03-12 id:B001\n")
            stdout, stderr, code = run_cli(
                "review",
                p1,
                p2,
                "--from",
                "2026-03-01",
                "--to",
                "2026-03-31",
                "--format",
                "json",
            )
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertEqual(2, data["completed_tasks"])


class LifeTxtCheckIgnoreEdgeCaseTests(unittest.TestCase):
    def test_check_ignore_unknown_code_does_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Normal_task\n")
            stdout, stderr, code = run_cli("check", path, "--ignore", "W999")
            self.assertEqual(0, code, stderr)

    def test_check_ignore_takes_precedence_over_code_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Task est:90m\n")
            stdout, stderr, code = run_cli(
                "check", path, "--code", "W222", "--ignore", "W222"
            )
            self.assertEqual(0, code, stderr)
            self.assertNotIn("W222", normalize_newlines(stdout))

    def test_check_ignore_suppresses_in_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Task est:90m\n")
            stdout, stderr, code = run_cli(
                "check", path, "--ignore", "W222", "--format", "json"
            )
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertIsInstance(data, list)
            codes = [d["code"] for d in data]
            self.assertNotIn("W222", codes)


class LifeTxtWhoCommandTests(unittest.TestCase):
    SOURCE = (
        "[ ] S Alice person:alice state:focus from:2026-06-27T09:00\n"
        "[ ] S Bob person:bob state:away from:2026-06-26T08:00\n"
        "[ ] S Alice person:alice state:lunch from:2026-06-27T12:00\n"
    )

    def test_who_shows_latest_active_per_person(self):
        stdout, stderr, code = run_cli("who", input_text=self.SOURCE)
        self.assertEqual(0, code, stderr)
        out = normalize_newlines(stdout)
        self.assertIn("alice", out)
        self.assertIn("bob", out)
        self.assertIn("lunch", out)
        self.assertNotIn("focus", out)

    def test_who_json_returns_list(self):
        stdout, stderr, code = run_cli(
            "who", "--format", "json", input_text=self.SOURCE
        )
        self.assertEqual(0, code, stderr)
        data = json.loads(stdout)
        self.assertIsInstance(data, list)
        persons = [r["person"] for r in data]
        self.assertIn("alice", persons)
        self.assertIn("bob", persons)

    def test_who_empty_when_no_s_items(self):
        stdout, stderr, code = run_cli("who", input_text="[ ] T Task\n")
        self.assertEqual(0, code, stderr)
        self.assertIn("No active", normalize_newlines(stdout))

    def test_who_excludes_finished_s_records(self):
        source = "[ ] S Alice person:alice state:focus from:2026-06-27T09:00 to:2026-06-27T10:00\n"
        stdout, stderr, code = run_cli("who", input_text=source)
        self.assertEqual(0, code, stderr)
        self.assertIn("No active", normalize_newlines(stdout))


class LifeTxtSearchCommandStdinInputTests(unittest.TestCase):
    # Renamed from a second, colliding LifeTxtSearchCommandTests definition
    # later in this file (found while adding --fuzzy coverage): Python keeps
    # only the last class bound to a repeated top-level name, so every test
    # method below was silently never collected by unittest discover. This
    # class's own coverage (stdin input, --in/title scoping, life-format
    # output) is distinct from the surviving class's (explicit file path,
    # --in/project scoping), so both are kept rather than one being deleted.
    SOURCE = (
        "[ ] T Fix_login_bug project:auth\n"
        "[x] T Write_unit_tests project:testing\n"
        "[N] N Important_note body:login_details_here\n"
        "[ ] T Deploy_service note:urgent\n"
    )

    def test_search_substring_match_in_title(self):
        stdout, stderr, code = run_cli("search", "Fix", input_text=self.SOURCE)
        self.assertEqual(0, code, stderr)
        self.assertIn("Fix_login_bug", normalize_newlines(stdout))
        self.assertNotIn("Write_unit_tests", normalize_newlines(stdout))

    def test_search_no_match_exits_nonzero(self):
        stdout, stderr, code = run_cli(
            "search", "zzz_nonexistent", input_text=self.SOURCE
        )
        self.assertEqual(1, code)

    def test_search_regex_flag(self):
        stdout, stderr, code = run_cli(
            "search", "^fix.*bug$", "--regex", input_text=self.SOURCE
        )
        self.assertEqual(0, code, stderr)
        self.assertIn("Fix_login_bug", normalize_newlines(stdout))

    def test_search_in_title_field(self):
        stdout, stderr, code = run_cli(
            "search", "login", "--in", "title", input_text=self.SOURCE
        )
        self.assertEqual(0, code, stderr)
        out = normalize_newlines(stdout)
        self.assertIn("Fix_login_bug", out)
        self.assertNotIn("Important_note", out)

    def test_search_json_output_schema(self):
        stdout, stderr, code = run_cli(
            "search", "Fix", "--format", "json", input_text=self.SOURCE
        )
        self.assertEqual(0, code, stderr)
        data = json.loads(stdout)
        self.assertIsInstance(data, list)
        self.assertTrue(len(data) >= 1)
        rec = data[0]
        self.assertIn("title", rec)
        self.assertIn("match_field", rec)
        self.assertIn("status", rec)

    def test_search_life_format_outputs_source_line(self):
        stdout, stderr, code = run_cli(
            "search", "login", "--format", "life", input_text=self.SOURCE
        )
        self.assertEqual(0, code, stderr)
        self.assertIn("Fix_login_bug", normalize_newlines(stdout))

    def test_search_fuzzy_flag_matches_a_typo(self):
        stdout, stderr, code = run_cli(
            "search", "Fx_login_bug", "--fuzzy", input_text=self.SOURCE
        )
        self.assertEqual(0, code, stderr)
        self.assertIn("Fix_login_bug", normalize_newlines(stdout))

    def test_search_without_fuzzy_flag_does_not_match_a_typo(self):
        stdout, stderr, code = run_cli("search", "Fx_login_bug", input_text=self.SOURCE)
        self.assertEqual(1, code)

    def test_search_fuzzy_and_regex_are_rejected_together(self):
        stdout, stderr, code = run_cli(
            "search", "Fx_login_bug", "--fuzzy", "--regex", input_text=self.SOURCE
        )
        self.assertEqual(1, code)
        self.assertIn("--fuzzy", stderr)
        self.assertIn("--regex", stderr)


class LifeTxtFindCommandTests(unittest.TestCase):
    # Unlike search, find never reads stdin (stdin_when_empty=False in
    # command_find), so every case here needs a real file path.
    SOURCE = (
        "[ ] T Fix_login_bug project:auth\n[x] T Write_unit_tests project:testing\n"
    )

    def _make_file(self):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(self.SOURCE)
        f.flush()
        f.close()
        return f.name

    def test_find_substring_match(self):
        path = self._make_file()
        try:
            stdout, stderr, code = run_cli("find", "Fix", path)
            self.assertEqual(0, code, stderr)
            self.assertIn("Fix_login_bug", normalize_newlines(stdout))
        finally:
            os.unlink(path)

    def test_find_no_match_without_fuzzy(self):
        path = self._make_file()
        try:
            stdout, stderr, code = run_cli("find", "Fx_login_bug", path)
            self.assertEqual(0, code, stderr)
            self.assertIn("No matches", normalize_newlines(stdout))
        finally:
            os.unlink(path)

    def test_find_fuzzy_flag_matches_a_typo(self):
        path = self._make_file()
        try:
            stdout, stderr, code = run_cli("find", "Fx_login_bug", path, "--fuzzy")
            self.assertEqual(0, code, stderr)
            self.assertIn("Fix_login_bug", normalize_newlines(stdout))
        finally:
            os.unlink(path)

    def test_find_json_output_schema(self):
        path = self._make_file()
        try:
            stdout, stderr, code = run_cli("find", "Fix", path, "--json")
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertIn("groups", data)
            self.assertIn("item", data["groups"])
        finally:
            os.unlink(path)


class LifeTxtHealthEdgeCaseTests(unittest.TestCase):
    def test_health_ignore_suppresses_w303(self):
        import datetime as dt

        today = dt.date.today().isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Overdue due:2020-01-01 updated:%s\n" % today)
            stdout, stderr, code = run_cli("health", path, "--ignore", "W303")
            self.assertEqual(0, code, stderr)
            self.assertNotIn("W303", normalize_newlines(stdout))

    def test_health_w301_not_fired_for_recently_updated_task(self):
        import datetime as dt

        today = dt.date.today().isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Ongoing updated:%s\n" % today)
            stdout, stderr, code = run_cli("health", path)
            self.assertEqual(0, code, stderr)
            self.assertNotIn("W301", normalize_newlines(stdout))

    def test_health_w302_not_fired_for_recently_completed_habit(self):
        import datetime as dt

        today = dt.date.today().isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] H Morning_run\n[x] H Morning_run done:%s\n" % today)
            stdout, stderr, code = run_cli("health", path)
            self.assertEqual(0, code, stderr)
            self.assertNotIn("W302", normalize_newlines(stdout))


class LifeTxtQuickTests(unittest.TestCase):
    def test_quick_creates_task_with_title(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            stdout, stderr, code = run_cli("quick", "Buy_groceries", "--append", path)
            self.assertEqual(0, code, stderr)
            content = open(path, encoding="utf-8").read()
            self.assertIn("Buy_groceries", content)
            self.assertIn("[ ] T", content)

    def test_quick_default_type_is_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            run_cli("quick", "Task_title", "--append", path)
            content = open(path, encoding="utf-8").read()
            self.assertIn("[ ] T Task_title", content)

    def test_quick_explicit_type_event(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            run_cli("quick", "Team_meeting", "--type", "E", "--append", path)
            content = open(path, encoding="utf-8").read()
            self.assertIn("[ ] E Team_meeting", content)

    def test_quick_appends_to_existing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Existing_task\n")
            run_cli("quick", "New_task", "--append", path)
            content = open(path, encoding="utf-8").read()
            self.assertIn("Existing_task", content)
            self.assertIn("New_task", content)

    def test_quick_generated_line_passes_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            run_cli("quick", "Valid_title", "--append", path)
            stdout, stderr, code = run_cli("check", path)
            self.assertEqual(0, code, stderr)


class LifeTxtCleanupIgnoreTests(unittest.TestCase):
    def test_cleanup_ignore_suppresses_specific_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[x] T Parent_task id:P001\n[ ] T Child_task parent:P001\n")
            stdout, stderr, code = run_cli("cleanup", path, "--ignore", "W225")
            self.assertEqual(0, code, stderr)

    def test_cleanup_json_schema_has_required_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_without_project\n")
            stdout, stderr, code = run_cli("cleanup", path, "--format", "json")
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            self.assertIsInstance(data, list)
            if data:
                rec = data[0]
                self.assertIn("priority", rec)
                self.assertIn("check", rec)
                self.assertIn("count", rec)
                self.assertIn("action", rec)

    def test_cleanup_ignore_comma_separated(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[x] T Parent id:P001\n[ ] T Child parent:P001 est:90m\n")
            stdout, stderr, code = run_cli("cleanup", path, "--ignore", "W225,W222")
            self.assertEqual(0, code, stderr)


class LifeTxtUndoEdgeCaseTests(unittest.TestCase):
    def test_undo_creates_snapshot_on_quick_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            cfg_path = os.path.join(tmp, "config.toml")
            with open(cfg_path, "w", encoding="utf-8") as f:
                f.write(
                    '{"undo": {"dir": "%s"}}'
                    % os.path.join(tmp, "undo").replace("\\", "/")
                )
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Old_task\n")
            run_cli("quick", "New_task", "--append", path, "--config", cfg_path)
            stdout, stderr, code = run_cli("undo", path, "--list", "--config", cfg_path)
            self.assertEqual(0, code, stderr)
            self.assertIn("quick", normalize_newlines(stdout))

    def test_undo_restores_previous_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            cfg_path = os.path.join(tmp, "config.toml")
            with open(cfg_path, "w", encoding="utf-8") as f:
                f.write(
                    '{"undo": {"dir": "%s"}}'
                    % os.path.join(tmp, "undo").replace("\\", "/")
                )
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Original_task\n")
            run_cli("quick", "Added_task", "--append", path, "--config", cfg_path)
            run_cli("undo", path, "--config", cfg_path)
            content = open(path, encoding="utf-8").read()
            self.assertIn("Original_task", content)
            self.assertNotIn("Added_task", content)

    def test_undo_creates_snapshot_on_done_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            cfg_path = os.path.join(tmp, "config.toml")
            with open(cfg_path, "w", encoding="utf-8") as f:
                f.write(
                    '{"undo": {"dir": "%s"}}'
                    % os.path.join(tmp, "undo").replace("\\", "/")
                )
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Buy_milk id:t001\n")
            run_cli("done", path, "t001", "--config", cfg_path)
            stdout, stderr, code = run_cli("undo", path, "--list", "--config", cfg_path)
            self.assertEqual(0, code, stderr)
            self.assertIn("done", normalize_newlines(stdout))


class LifeTxtHealthW304Tests(unittest.TestCase):
    def test_w304_fires_when_assignee_has_no_s_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug assignee:alice\n")
            stdout, stderr, code = run_cli("health", path)
            self.assertIn("W304", normalize_newlines(stdout))

    def test_w304_not_fired_when_assignee_has_recent_s_record(self):
        import datetime as dt

        today = dt.date.today().isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(
                    "[ ] T Fix_bug assignee:alice updated:%s\n"
                    "[ ] S Alice person:alice state:active from:%sT09:00\n"
                    % (today, today)
                )
            stdout, stderr, code = run_cli("health", path)
            self.assertNotIn("W304", normalize_newlines(stdout))


class LifeTxtLinksScopeTests(unittest.TestCase):
    TEXT = (
        "[ ] T Root id:root\n"
        "[ ] T Child id:child parent:root\n"
        "[ ] T Unrelated id:other\n"
    )

    def test_links_id_scope_mermaid_limits_nodes(self):
        stdout, stderr, code = run_cli(
            "links",
            "--id",
            "root",
            "--direction",
            "incoming",
            "--format",
            "mermaid",
            input_text=self.TEXT,
        )
        self.assertEqual(0, code, stderr)
        out = normalize_newlines(stdout)
        self.assertIn("child", out)
        self.assertIn("root", out)
        self.assertNotIn("other", out)

    def test_links_id_scope_dot_limits_nodes(self):
        stdout, stderr, code = run_cli(
            "links",
            "--id",
            "root",
            "--direction",
            "incoming",
            "--format",
            "dot",
            input_text=self.TEXT,
        )
        self.assertEqual(0, code, stderr)
        out = normalize_newlines(stdout)
        self.assertIn("child", out)
        self.assertIn("root", out)
        self.assertNotIn("other", out)


class LifeTxtDependencyEdgeCaseTests(unittest.TestCase):
    def test_missing_depends_on_id_fires_w215(self):
        text = "[ ] T Task depends_on:nonexistent_id\n"
        _items, diags = parse_text(text)
        self.assertTrue(any(d.code == "W215" for d in diags))

    def test_duplicate_depends_on_blocks_pair_allowed(self):
        text = "[ ] T Task_A id:A depends_on:B\n[ ] T Task_B id:B blocks:A\n"
        _items, diags = parse_text(text)
        errors = [d for d in diags if d.severity == "error"]
        self.assertEqual([], errors)

    def test_self_reference_fires_w216(self):
        text = "[ ] T Task id:t001 depends_on:t001\n"
        _items, diags = parse_text(text)
        self.assertTrue(any(d.code == "W216" for d in diags))

    def test_ambiguous_id_fires_w218(self):
        text = "[ ] T Task_A id:dup\n[ ] T Task_B id:dup\n[ ] T Task_C depends_on:dup\n"
        _items, diags = parse_text(text)
        self.assertTrue(any(d.code == "W218" for d in diags))


class LifeTxtDoneTests(unittest.TestCase):
    def test_done_marks_item_done_by_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_login id:fix001\n")
            stdout, stderr, code = run_cli("done", path, "fix001")
            self.assertEqual(0, code, stderr)
            content = open(path, encoding="utf-8").read()
            self.assertIn("[x]", content)
            self.assertIn("done:", content)

    def test_done_marks_item_by_line_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T First_task\n[ ] T Second_task\n")
            stdout, stderr, code = run_cli("done", path, "--line", "2")
            self.assertEqual(0, code, stderr)
            content = open(path, encoding="utf-8").read()
            lines = content.splitlines()
            self.assertIn("[x]", lines[1])
            self.assertIn("[ ]", lines[0])

    def test_done_marks_item_by_title_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Login_bug_fix\n[ ] T Deploy_service\n")
            stdout, stderr, code = run_cli("done", path, "--text", "Login_bug")
            self.assertEqual(0, code, stderr)
            content = open(path, encoding="utf-8").read()
            self.assertIn("[x] T Login_bug_fix", content)
            self.assertIn("[ ] T Deploy_service", content)

    def test_done_appends_done_date_today(self):
        import datetime

        today = datetime.date.today().isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Buy_milk id:m001\n")
            run_cli("done", path, "m001")
            content = open(path, encoding="utf-8").read()
            self.assertIn("done:%s" % today, content)


class LifeTxtW222Tests(unittest.TestCase):
    def test_w222_fires_for_90m_not_compact(self):
        items, diags = parse_text("[ ] T Task est:90m\n")
        codes = [d.code for d in diags]
        self.assertIn("W222", codes)

    def test_w222_fires_for_bare_integer(self):
        items, diags = parse_text("[ ] T Task est:90\n")
        codes = [d.code for d in diags]
        self.assertIn("W222", codes)

    def test_w222_not_fired_for_compact_form_1h30m(self):
        items, diags = parse_text("[ ] T Task est:1h30m\n")
        codes = [d.code for d in diags]
        self.assertNotIn("W222", codes)

    def test_w222_message_suggests_compact_form(self):
        items, diags = parse_text("[ ] T Task est:90m\n")
        w222 = next(d for d in diags if d.code == "W222")
        self.assertIn("1h30m", w222.message)


class LifeTxtDirectiveParserTests(unittest.TestCase):
    def test_directives_at_top_are_parsed(self):
        from lifetxt.parser import parse_directives

        text = "#! self: alice\n#! project: myproject\n[ ] T Task\n"
        d = parse_directives(text)
        self.assertEqual("alice", d.get("self"))
        self.assertEqual("myproject", d.get("project"))

    def test_unknown_directive_key_returned_without_error(self):
        from lifetxt.parser import parse_directives

        text = "#! unknown_key: value\n#! self: alice\n"
        d = parse_directives(text)
        self.assertEqual("value", d.get("unknown_key"))
        self.assertEqual("alice", d.get("self"))

    def test_directive_after_item_line_is_not_parsed(self):
        from lifetxt.parser import parse_directives

        text = "[ ] T Task\n#! self: alice\n"
        d = parse_directives(text)
        self.assertEqual(0, len(d))

    def test_directive_block_ends_at_blank_line(self):
        from lifetxt.parser import parse_directives

        text = "#! self: alice\n\n#! project: late\n"
        d = parse_directives(text)
        self.assertIn("self", d)
        self.assertNotIn("project", d)


class LifeTxtReviewMoodTests(unittest.TestCase):
    SOURCE = (
        "[x] J Morning_entry mood:happy done:2026-06-01\n"
        "[x] J Afternoon_entry mood:sad done:2026-06-02\n"
        "[x] J Evening_entry mood:happy done:2026-06-03\n"
    )

    def test_review_mood_trend_sorted_chronologically(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.SOURCE)
            stdout, stderr, code = run_cli(
                "review",
                path,
                "--format",
                "json",
                "--from",
                "2026-06-01",
                "--to",
                "2026-06-30",
            )
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            trend = data.get("mood_trend", [])
            self.assertEqual(3, len(trend))
            dates = [e["date"] for e in trend]
            self.assertEqual(sorted(dates), dates)

    def test_review_elapsed_by_project_returns_formatted_string(self):
        text = "[x] T Work_task project:backend elapsed:90m done:2026-06-01\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            stdout, stderr, code = run_cli(
                "review",
                path,
                "--format",
                "json",
                "--from",
                "2026-06-01",
                "--to",
                "2026-06-30",
            )
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            elapsed = data.get("elapsed_by_project", {})
            self.assertIn("backend", elapsed)
            val = elapsed["backend"]
            self.assertIsInstance(val, str)
            self.assertIn("h", val)


class LifeTxtArchiveMultiFileRefsTests(unittest.TestCase):
    def test_archive_cross_file_warning_shows_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            main_path = os.path.join(tmp, "main.life.txt")
            ref_path = os.path.join(tmp, "refs.life.txt")
            archive_path = os.path.join(tmp, "archive.life.txt")
            with open(main_path, "w", encoding="utf-8") as f:
                f.write("[x] T Done_item id:d001\n")
            with open(ref_path, "w", encoding="utf-8") as f:
                f.write("[ ] T Depends_on_done depends_on:d001\n")
            stdout, stderr, code = run_cli(
                "archive",
                main_path,
                ref_path,
                "--dest",
                archive_path,
                "--dry-run",
                "--yes",
            )
            out = normalize_newlines(stdout)
            self.assertIn("d001", out)
            self.assertIn("depends_on", out)

    def test_archive_block_cross_file_ref_exits_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            main_path = os.path.join(tmp, "main.life.txt")
            ref_path = os.path.join(tmp, "refs.life.txt")
            archive_path = os.path.join(tmp, "archive.life.txt")
            with open(main_path, "w", encoding="utf-8") as f:
                f.write("[x] T Done_item id:d001\n")
            with open(ref_path, "w", encoding="utf-8") as f:
                f.write("[ ] T Depends_on_done depends_on:d001\n")
            stdout, stderr, code = run_cli(
                "archive",
                main_path,
                ref_path,
                "--dest",
                archive_path,
                "--dry-run",
                "--yes",
                "--block-on-external-refs",
            )
            self.assertEqual(1, code)
            self.assertIn("Blocked", normalize_newlines(stdout))


class LifeTxtW219ExtraTests(unittest.TestCase):
    def test_w219_ignore_suppresses_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] R Habit repeat:daily interval:abc\n")
            stdout, stderr, code = run_cli("check", path, "--ignore", "W219")
            self.assertEqual(0, code, stderr)
            self.assertNotIn("W219", normalize_newlines(stdout))

    def test_w219_no_false_positive_for_leading_zero_interval(self):
        items, diags = parse_text("[ ] R Habit repeat:daily interval:02\n")
        codes = [d.code for d in diags]
        self.assertNotIn("W219", codes)

    def test_w219_no_false_positive_for_leading_zero_count(self):
        items, diags = parse_text("[ ] R Habit repeat:daily count:05\n")
        codes = [d.code for d in diags]
        self.assertNotIn("W219", codes)


class LifeTxtQuickExtraTests(unittest.TestCase):
    def test_quick_relative_due_date_resolved(self):
        import datetime

        today = datetime.date.today().isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            run_cli("quick", "Urgent_task", "--due", "today", "--append", path)
            content = open(path, encoding="utf-8").read()
            self.assertIn("due:%s" % today, content)

    def test_quick_validation_error_exits_nonzero_for_bad_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            stdout, stderr, code = run_cli(
                "quick", "Bad_item", "--type", "INVALID_TYPE", "--append", path
            )
            self.assertNotEqual(0, code)


class LifeTxtSummaryStdinTest(unittest.TestCase):
    def test_summary_reads_from_stdin(self):
        text = "[ ] T Open_task\n[x] T Done_task\n"
        stdout, stderr, code = run_cli("summary", "--format", "json", input_text=text)
        self.assertEqual(0, code, stderr)
        data = json.loads(stdout)
        self.assertIsInstance(data, dict)
        self.assertIn("item_count", data)
        self.assertEqual(2, data["item_count"])
        self.assertIn("status_counts", data)


class LifeTxtCheckIgnoreExtraTests(unittest.TestCase):
    def test_check_ignore_comma_separated_suppresses_both(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[x] T Old_task\n[ ] T Task_without_id est:90m\n")
            stdout, stderr, code = run_cli("check", path, "--ignore", "W103,W222")
            self.assertEqual(0, code, stderr)
            out = normalize_newlines(stdout)
            self.assertNotIn("W103", out)
            self.assertNotIn("W222", out)

    def test_check_ignore_repeated_flag_suppresses_both(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[x] T Old_task\n[ ] T Task est:90m\n")
            stdout, stderr, code = run_cli(
                "check", path, "--ignore", "W103", "--ignore", "W222"
            )
            self.assertEqual(0, code, stderr)
            out = normalize_newlines(stdout)
            self.assertNotIn("W103", out)
            self.assertNotIn("W222", out)

    def test_check_ignore_unknown_code_does_not_crash(self):
        text = "[ ] T Normal_task\n"
        stdout, stderr, code = run_cli("check", "--ignore", "W9999", input_text=text)
        self.assertEqual(0, code, stderr)


class LifeTxtUndoEvictionTests(unittest.TestCase):
    def test_undo_keep_evicts_oldest_snapshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            cfg_path = os.path.join(tmp, "config.json")
            undo_dir = os.path.join(tmp, "undo")
            with open(cfg_path, "w", encoding="utf-8") as f:
                f.write(
                    '{"undo": {"dir": "%s", "keep": 2}}' % undo_dir.replace("\\", "/")
                )
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_v1\n")
            for i in range(3):
                run_cli(
                    "quick",
                    "Task_v%d" % (i + 2),
                    "--append",
                    path,
                    "--config",
                    cfg_path,
                )
            entries = sorted(os.listdir(os.path.join(undo_dir, "life.txt")))
            self.assertLessEqual(len(entries), 2)

    def test_backup_auto_creates_file_in_backup_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            cfg_path = os.path.join(tmp, "config.json")
            backup_dir = os.path.join(tmp, "backup")
            undo_dir = os.path.join(tmp, "undo")
            with open(cfg_path, "w", encoding="utf-8") as f:
                f.write(
                    '{"undo": {"dir": "%s"}, "backup": {"auto": true, "dir": "%s"}}'
                    % (undo_dir.replace("\\", "/"), backup_dir.replace("\\", "/"))
                )
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Initial_task\n")
            run_cli("quick", "New_task", "--append", path, "--config", cfg_path)
            backup_subdir = os.path.join(backup_dir, "life.txt")
            self.assertTrue(os.path.isdir(backup_subdir), "backup dir should exist")
            entries = os.listdir(backup_subdir)
            self.assertGreater(
                len(entries), 0, "backup should contain at least one file"
            )


class LifeTxtLinksSpecialCharsTests(unittest.TestCase):
    TEXT = (
        "[ ] T Item-with-dash id:dash-001\n"
        "[ ] T Another_item id:other depends_on:dash-001\n"
    )

    def test_links_mermaid_sanitizes_dash_in_node_id(self):
        stdout, stderr, code = run_cli(
            "links", "--format", "mermaid", input_text=self.TEXT
        )
        self.assertEqual(0, code, stderr)
        out = normalize_newlines(stdout)
        self.assertIn("dash_001", out)
        self.assertIn("graph LR", out)

    def test_links_dot_quotes_dash_id(self):
        stdout, stderr, code = run_cli("links", "--format", "dot", input_text=self.TEXT)
        self.assertEqual(0, code, stderr)
        out = normalize_newlines(stdout)
        self.assertIn('"dash-001"', out)


class LifeTxtWhoMultiFileTests(unittest.TestCase):
    def test_who_aggregates_across_multiple_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            file1 = os.path.join(tmp, "alice.life.txt")
            file2 = os.path.join(tmp, "bob.life.txt")
            with open(file1, "w", encoding="utf-8") as f:
                f.write("[ ] S Alice person:alice state:coding from:2026-06-27T09:00\n")
            with open(file2, "w", encoding="utf-8") as f:
                f.write("[ ] S Bob person:bob state:meeting from:2026-06-27T10:00\n")
            stdout, stderr, code = run_cli("who", file1, file2)
            self.assertEqual(0, code, stderr)
            out = normalize_newlines(stdout)
            self.assertIn("alice", out)
            self.assertIn("bob", out)

    def test_who_multi_file_json_includes_both(self):
        with tempfile.TemporaryDirectory() as tmp:
            file1 = os.path.join(tmp, "file1.life.txt")
            file2 = os.path.join(tmp, "file2.life.txt")
            with open(file1, "w", encoding="utf-8") as f:
                f.write("[ ] S Alice person:alice state:active from:2026-06-27T09:00\n")
            with open(file2, "w", encoding="utf-8") as f:
                f.write("[ ] S Bob person:bob state:active from:2026-06-27T09:00\n")
            stdout, stderr, code = run_cli("who", file1, file2, "--format", "json")
            self.assertEqual(0, code, stderr)
            data = json.loads(stdout)
            persons = [r["person"] for r in data]
            self.assertIn("alice", persons)
            self.assertIn("bob", persons)


class LifeTxtAssignEdgeCaseTests(unittest.TestCase):
    def test_assign_by_id_sets_assignee(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_one id:t001\n")
            stdout, stderr, code = run_cli("assign", path, "t001", "--to", "alice")
            self.assertEqual(0, code, stderr)
            content = open(path, encoding="utf-8").read()
            self.assertIn("assignee:alice", content)

    def test_assign_missing_id_exits_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Task_one id:t001\n")
            stdout, stderr, code = run_cli("assign", path, "noexist", "--to", "alice")
            self.assertNotEqual(0, code)

    def test_assign_notify_appends_m_item(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "life.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[ ] T Fix_bug id:bug001\n")
            stdout, stderr, code = run_cli(
                "assign", path, "bug001", "--to", "bob", "--notify"
            )
            self.assertEqual(0, code, stderr)
            content = open(path, encoding="utf-8").read()
            self.assertIn("[ ] M", content)
            self.assertIn("recipient:bob", content)
            self.assertIn("ref:bug001", content)


_NEUTRAL_CWD = None


def _neutral_cwd():
    """A scratch directory with no lifetxt config in it."""
    global _NEUTRAL_CWD
    if _NEUTRAL_CWD is None or not os.path.isdir(_NEUTRAL_CWD):
        _NEUTRAL_CWD = tempfile.mkdtemp(prefix="lifetxt-cli-")
    return _NEUTRAL_CWD


def run_cli(*args, **kwargs):
    input_text = kwargs.get("input_text")
    env_update = kwargs.get("env_update")
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    # Run from a neutral directory. With cwd=ROOT_DIR, a real .lifetxt.json
    # left in the repository becomes the config for every test: its `paths`
    # override stdin input and its `write_file` redirects writes. PYTHONPATH
    # keeps `python -m lifetxt` importable from outside the tree.
    env["PYTHONPATH"] = os.pathsep.join(
        [ROOT_DIR] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else [])
    )
    if env_update:
        env.update(env_update)
    process = subprocess.Popen(
        [sys.executable, "-m", "lifetxt"] + list(args),
        cwd=kwargs.get("cwd") or _neutral_cwd(),
        env=env,
        stdin=subprocess.PIPE if input_text is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    input_bytes = None
    if input_text is not None:
        input_bytes = input_text.encode("utf-8")
    stdout, stderr = process.communicate(input_bytes)
    return (
        stdout.decode("utf-8"),
        stderr.decode("utf-8"),
        process.returncode,
    )


def normalize_newlines(text):
    return text.replace("\r\n", "\n")


class LifeTxtCheckLineTests(unittest.TestCase):
    """Tests for the /api/check-line logic via parse_text (pure function)."""

    def _check_line(self, line):
        """Mirror the /api/check-line endpoint logic."""
        if not str(line).strip():
            return {"ok": True, "item_count": 0, "diagnostics": []}
        text = str(line).rstrip("\n") + "\n"
        items, diagnostics = parse_text(text)
        has_error = any(d.severity == "error" for d in diagnostics)
        return {
            "ok": not has_error,
            "item_count": len(items),
            "diagnostics": diagnostics_to_output(diagnostics),
        }

    def test_valid_line_returns_ok_true(self):
        result = self._check_line("[ ] T My_task due:2026-01-01")
        self.assertTrue(result["ok"])
        self.assertEqual(result["item_count"], 1)
        errors = [d for d in result["diagnostics"] if d["severity"] == "error"]
        self.assertEqual(errors, [])

    def test_invalid_status_returns_ok_false(self):
        result = self._check_line("[X] T Bad_status")
        self.assertFalse(result["ok"])
        self.assertGreater(len(result["diagnostics"]), 0)

    def test_empty_line_returns_ok_true_zero_items(self):
        result = self._check_line("")
        self.assertTrue(result["ok"])
        self.assertEqual(result["item_count"], 0)

    def test_whitespace_only_returns_ok_true(self):
        result = self._check_line("   \t  ")
        self.assertTrue(result["ok"])
        self.assertEqual(result["item_count"], 0)

    def test_comment_line_is_valid(self):
        result = self._check_line("# This is a comment")
        self.assertTrue(result["ok"])

    def test_valid_event_line(self):
        result = self._check_line(
            "[ ] E Team_standup  from:2026-01-01T09:00  to:2026-01-01T09:30"
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["item_count"], 1)

    def test_done_status_is_valid(self):
        result = self._check_line("[x] T Completed_task  done:2026-01-01")
        self.assertTrue(result["ok"])
        self.assertEqual(result["item_count"], 1)


class LifeTxtGenericCustomFieldCliTests(unittest.TestCase):
    """CLI-level integration for the generic custom_fields registry (#596),
    exercised through the real ``lifetxt check`` entry point end to end."""

    def _run_check(self, life_text, config_data):
        with tempfile.TemporaryDirectory() as temp_dir:
            life_path = os.path.join(temp_dir, "life.txt")
            config_path = os.path.join(temp_dir, "config.json")
            with open(life_path, "w", encoding="utf-8") as handle:
                handle.write(life_text)
            with open(config_path, "w", encoding="utf-8") as handle:
                json.dump(config_data, handle)
            return run_cli(
                "--config", config_path, "check", life_path, "--format", "json"
            )

    def test_declared_field_is_valid_and_not_flagged_as_custom(self):
        config = {
            "custom_fields": {
                "energy": {
                    "type": "enum",
                    "values": ["low", "medium", "high"],
                    "kinds": ["N"],
                }
            }
        }
        out, err, rc = self._run_check('[N] N "Afternoon energy" energy:high\n', config)
        self.assertEqual(rc, 0, err)
        diagnostics = json.loads(out)
        codes = [d["code"] for d in diagnostics]
        self.assertNotIn("W106", codes)

    def test_invalid_declared_value_fails_the_check(self):
        config = {
            "custom_fields": {
                "energy": {
                    "type": "enum",
                    "values": ["low", "medium", "high"],
                    "kinds": ["N"],
                }
            }
        }
        out, err, rc = self._run_check(
            '[N] N "Afternoon energy" energy:extreme\n', config
        )
        self.assertEqual(rc, 1, err)
        diagnostics = json.loads(out)
        codes = [d["code"] for d in diagnostics]
        self.assertIn("CF006", codes)

    def test_undeclared_custom_key_is_unaffected(self):
        out, err, rc = self._run_check(
            '[N] N "Note" mystery_key:1\n', {"custom_fields": {}}
        )
        self.assertEqual(rc, 0, err)
        diagnostics = json.loads(out)
        codes = [d["code"] for d in diagnostics]
        self.assertIn("W106", codes)

    def test_no_custom_fields_configured_behaves_as_today(self):
        out, err, rc = self._run_check('[N] N "Note" mystery_key:1\n', {})
        self.assertEqual(rc, 0, err)
        diagnostics = json.loads(out)
        codes = [d["code"] for d in diagnostics]
        self.assertIn("W106", codes)


class LifeTxtSummaryCommandTests(unittest.TestCase):
    """Tests for the summary command output."""

    def _run_summary(self, text, fmt="text"):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        ) as f:
            f.write(text)
            f.flush()
            fname = f.name
        try:
            out, err, rc = run_cli("summary", fname, "--format", fmt)
        finally:
            os.unlink(fname)
        return out, err, rc

    def test_summary_counts_match_file_content(self):
        text = (
            "[ ] T Task_one  project:work\n"
            "[x] T Task_two  done:2026-01-01\n"
            "[ ] H Daily_habit\n"
        )
        out, err, rc = self._run_summary(text)
        self.assertEqual(rc, 0)
        self.assertIn("Items:", out)
        self.assertIn("3", out)

    def test_summary_type_counts_shown(self):
        text = "[ ] T Task_one\n[ ] T Task_two\n[ ] N Note_one\n"
        out, err, rc = self._run_summary(text)
        self.assertEqual(rc, 0)
        self.assertIn("T:", out)
        self.assertIn("N:", out)

    def test_summary_json_schema_has_required_keys(self):
        text = "[ ] T Task_one  project:work\n"
        out, err, rc = self._run_summary(text, fmt="json")
        self.assertEqual(rc, 0)
        data = json.loads(out)
        for key in (
            "source",
            "line_count",
            "item_count",
            "type_counts",
            "status_counts",
        ):
            self.assertIn(key, data)

    def test_summary_status_counts_accurate(self):
        text = (
            "[ ] T Open_task\n[x] T Done_task  done:2026-01-01\n[-] T Cancelled_task\n"
        )
        out, err, rc = self._run_summary(text, fmt="json")
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertEqual(data["status_counts"].get("[ ]"), 1)
        self.assertEqual(data["status_counts"].get("[x]"), 1)
        self.assertEqual(data["status_counts"].get("[-]"), 1)


class LifeTxtDoneCommandTests(unittest.TestCase):
    """Tests for the done command."""

    def _run_done(self, text, *extra_args):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        ) as f:
            f.write(text)
            f.flush()
            fname = f.name
        try:
            out, err, rc = run_cli("done", fname, *extra_args)
            with open(fname, encoding="utf-8") as fh:
                new_text = fh.read()
        finally:
            os.unlink(fname)
        return out, err, rc, new_text

    def test_done_by_line_marks_item(self):
        text = "[ ] T Task_to_complete\n"
        out, err, rc, new_text = self._run_done(text, "--line", "1")
        self.assertEqual(rc, 0)
        self.assertIn("[x]", new_text)

    def test_done_by_text_marks_item(self):
        text = "[ ] T My_unique_task\n"
        out, err, rc, new_text = self._run_done(text, "--text", "unique_task")
        self.assertEqual(rc, 0)
        self.assertIn("[x]", new_text)
        self.assertIn("done:", new_text)

    def test_done_already_done_prints_message(self):
        text = "[x] T Already_done  done:2026-01-01\n"
        out, err, rc, new_text = self._run_done(text, "--line", "1")
        self.assertEqual(rc, 0)
        self.assertIn("Already done", out)

    def test_done_missing_line_exits_nonzero(self):
        text = "[ ] T Task\n"
        out, err, rc, new_text = self._run_done(text, "--line", "99")
        self.assertNotEqual(rc, 0)

    def test_done_writes_today_date(self):
        import datetime as _dt

        today = _dt.date.today().isoformat()
        text = "[ ] T Dateable_task\n"
        out, err, rc, new_text = self._run_done(text, "--line", "1")
        self.assertEqual(rc, 0)
        self.assertIn("done:" + today, new_text)


class LifeTxtParserEdgeCaseTests(unittest.TestCase):
    """Edge-case tests for the parser."""

    def test_unicode_title_is_preserved(self):
        text = "[ ] T 日本語タイトル  project:work\n"
        items, diags = parse_text(text)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].title, "日本語タイトル")

    def test_emoji_in_title(self):
        text = "[ ] T 🎯_Goal_item\n"
        items, diags = parse_text(text)
        self.assertEqual(len(items), 1)
        self.assertIn("🎯", items[0].title)

    def test_body_continuation_multiline(self):
        text = "[ ] J Journal_entry  body:First_line\n| Second line\n| Third line\n"
        items, diags = parse_text(text)
        self.assertEqual(len(items), 1)
        body = items[0].details.get("body", [])
        self.assertTrue(body)
        self.assertIn("Second line", body[0])
        self.assertIn("Third line", body[0])

    def test_empty_file_parses_cleanly(self):
        items, diags = parse_text("")
        self.assertEqual(items, [])
        errors = [d for d in diags if d.severity == "error"]
        self.assertEqual(errors, [])

    def test_comment_lines_ignored(self):
        text = "# Comment line\n[ ] T Real_item\n"
        items, diags = parse_text(text)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].title, "Real_item")

    def test_windows_line_endings(self):
        text = "[ ] T Task_one\r\n[x] T Task_two\r\n"
        items, diags = parse_text(text)
        self.assertEqual(len(items), 2)

    def test_multiple_values_for_same_key(self):
        text = "[ ] T Multi_tag  tag:a  tag:b  tag:c\n"
        items, diags = parse_text(text)
        self.assertEqual(len(items), 1)
        tags = items[0].details.get("tag", [])
        self.assertEqual(len(tags), 3)
        self.assertIn("a", tags)

    def test_directive_line_not_parsed_as_item(self):
        text = "#! self:alice\n[ ] T Normal_item\n"
        items, diags = parse_text(text)
        item_titles = [i.title for i in items]
        self.assertNotIn("self:alice", item_titles)
        self.assertIn("Normal_item", item_titles)


class LifeTxtSearchCommandTests(unittest.TestCase):
    """Tests for the search command."""

    def _make_file(self, text):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(text)
        f.flush()
        f.close()
        return f.name

    def test_search_finds_substring_in_title(self):
        path = self._make_file(
            "[ ] T My_special_task  project:work\n[x] T Other_task\n"
        )
        try:
            out, err, rc = run_cli("search", path, "special")
            self.assertEqual(rc, 0)
            self.assertIn("special", out.lower())
        finally:
            os.unlink(path)

    def test_search_no_match_returns_nonzero(self):
        path = self._make_file("[ ] T Ordinary_task\n")
        try:
            out, err, rc = run_cli("search", path, "xyzzy_no_match")
            self.assertNotEqual(rc, 0)
        finally:
            os.unlink(path)

    def test_search_regex_mode(self):
        path = self._make_file("[ ] T Task_2026\n[ ] T Another_2025\n")
        try:
            out, err, rc = run_cli("search", path, "Task_[0-9]+", "--regex")
            self.assertEqual(rc, 0)
            self.assertIn("Task_2026", out)
        finally:
            os.unlink(path)

    def test_search_json_format(self):
        path = self._make_file("[ ] T Find_me  project:work\n")
        try:
            out, err, rc = run_cli("search", path, "Find_me", "--format", "json")
            self.assertEqual(rc, 0)
            data = json.loads(out)
            self.assertIsInstance(data, list)
            self.assertEqual(len(data), 1)
            self.assertIn("title", data[0])
        finally:
            os.unlink(path)

    def test_search_in_field_scope(self):
        path = self._make_file(
            "[ ] T Task  project:targeted_project\n[ ] T Other  project:different\n"
        )
        try:
            out, err, rc = run_cli(
                "search", path, "targeted", "--in", "project", "--format", "json"
            )
            self.assertEqual(rc, 0)
            data = json.loads(out)
            # Only the item with project:targeted_project should match
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]["title"], "Task")
        finally:
            os.unlink(path)


class LifeTxtSnapshotCommandTests(unittest.TestCase):
    """Tests for the snapshot command."""

    def test_snapshot_creates_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src = os.path.join(tmpdir, "life.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write("[ ] T My_task\n")
            snap_dir = os.path.join(tmpdir, "snaps")
            out, err, rc = run_cli("snapshot", src, "--dir", snap_dir)
            self.assertEqual(rc, 0)
            snaps = os.listdir(snap_dir)
            self.assertEqual(len(snaps), 1)
            self.assertIn("life.txt", snaps[0])

    def test_snapshot_content_matches_source(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src = os.path.join(tmpdir, "data.txt")
            content = "[ ] T Snapshot_test\n"
            with open(src, "w", encoding="utf-8") as f:
                f.write(content)
            out, err, rc = run_cli("snapshot", src)
            self.assertEqual(rc, 0)
            snap_dir = os.path.join(tmpdir, "snapshots")
            snaps = os.listdir(snap_dir)
            dest = os.path.join(snap_dir, snaps[0])
            with open(dest, encoding="utf-8") as f:
                self.assertEqual(f.read(), content)

    def test_snapshot_custom_output_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src = os.path.join(tmpdir, "life.txt")
            dest = os.path.join(tmpdir, "my_snap.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write("[ ] T Task\n")
            out, err, rc = run_cli("snapshot", src, "-o", dest)
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.exists(dest))

    def test_snapshot_missing_source_exits_nonzero(self):
        out, err, rc = run_cli("snapshot", "/nonexistent/path/life.txt")
        self.assertNotEqual(rc, 0)


class LifeTxtLintCommandTests(unittest.TestCase):
    """Tests for the lint command."""

    def _make_file(self, text):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(text)
        f.flush()
        f.close()
        return f.name

    def test_lint_detects_key_typo(self):
        path = self._make_file("[ ] T Task  proj:work\n")
        try:
            out, err, rc = run_cli("lint", path)
            self.assertNotEqual(rc, 0)
            self.assertIn("proj", out)
        finally:
            os.unlink(path)

    def test_lint_clean_file_exits_zero(self):
        path = self._make_file("[ ] T Task  project:work  due:2026-01-01\n")
        try:
            out, err, rc = run_cli("lint", path)
            self.assertEqual(rc, 0)
            self.assertIn("No lint issues", out)
        finally:
            os.unlink(path)

    def test_lint_json_format(self):
        path = self._make_file("[ ] T Task  proj:myproject\n")
        try:
            out, err, rc = run_cli("lint", path, "--format", "json")
            self.assertNotEqual(rc, 0)
            data = json.loads(out)
            self.assertIsInstance(data, list)
            self.assertGreater(len(data), 0)
            self.assertIn("code", data[0])
            self.assertIn("message", data[0])
        finally:
            os.unlink(path)

    def test_lint_stdin_input(self):
        out, err, rc = run_cli("lint", "-", input_text="[ ] T Task  proj:work\n")
        self.assertNotEqual(rc, 0)
        self.assertIn("proj", out)


class LifeTxtDiffCommandTests(unittest.TestCase):
    """Tests for the diff command."""

    def _make_file(self, text):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(text)
        f.flush()
        f.close()
        return f.name

    def test_diff_detects_added_item(self):
        a = self._make_file("[ ] T Task_one\n")
        b = self._make_file("[ ] T Task_one\n[x] T New_task  done:2026-01-01\n")
        try:
            out, err, rc = run_cli("diff", a, b)
            self.assertEqual(rc, 0)
            self.assertIn("added", out)
            self.assertIn("New_task", out)
        finally:
            os.unlink(a)
            os.unlink(b)

    def test_diff_detects_removed_item(self):
        a = self._make_file("[ ] T Task_one\n[ ] T Task_two\n")
        b = self._make_file("[ ] T Task_one\n")
        try:
            out, err, rc = run_cli("diff", a, b)
            self.assertEqual(rc, 0)
            self.assertIn("removed", out)
            self.assertIn("Task_two", out)
        finally:
            os.unlink(a)
            os.unlink(b)

    def test_diff_detects_completed_item(self):
        a = self._make_file("[ ] T Task_one\n")
        b = self._make_file("[x] T Task_one  done:2026-01-01\n")
        try:
            out, err, rc = run_cli("diff", a, b)
            self.assertEqual(rc, 0)
            self.assertIn("Task_one", out)
        finally:
            os.unlink(a)
            os.unlink(b)

    def test_diff_detects_detail_change(self):
        a = self._make_file("[ ] T Task_one  project:work\n")
        b = self._make_file("[ ] T Task_one  project:work  due:2026-12-31\n")
        try:
            out, err, rc = run_cli("diff", a, b)
            self.assertEqual(rc, 0)
            self.assertIn("detail-changed", out)
        finally:
            os.unlink(a)
            os.unlink(b)

    def test_diff_no_changes_empty_output(self):
        a = self._make_file("[ ] T Task_one\n")
        b = self._make_file("[ ] T Task_one\n")
        try:
            out, err, rc = run_cli("diff", a, b)
            self.assertEqual(rc, 0)
            self.assertIn("No differences", out)
        finally:
            os.unlink(a)
            os.unlink(b)

    def test_diff_json_format(self):
        a = self._make_file("[ ] T Task_one\n")
        b = self._make_file("[ ] T Task_one\n[x] T New_item  done:2026-01-01\n")
        try:
            out, err, rc = run_cli("diff", a, b, "--format", "json")
            self.assertEqual(rc, 0)
            data = json.loads(out)
            self.assertIsInstance(data, list)
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]["change"], "added")
        finally:
            os.unlink(a)
            os.unlink(b)

    def test_diff_type_filter(self):
        a = self._make_file("[ ] T Task_add\n")
        b = self._make_file("[ ] T Task_add\n[x] H Habit_add  done:2026-01-01\n")
        try:
            out, err, rc = run_cli("diff", a, b, "--format", "json", "--type", "T")
            self.assertEqual(rc, 0)
            data = json.loads(out)
            # Only T items should appear
            for item in data:
                self.assertEqual(item["type"], "T")
        finally:
            os.unlink(a)
            os.unlink(b)


class LifeTxtMigrateCommandTests(unittest.TestCase):
    """Tests for the migrate command."""

    def _make_file(self, text):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(text)
        f.flush()
        f.close()
        return f.name

    def test_rename_key_dry_run(self):
        path = self._make_file("[ ] T Task  proj:work\n")
        try:
            out, err, rc = run_cli(
                "migrate", path, "--migration", "rename-key=proj=project", "--dry-run"
            )
            self.assertEqual(rc, 0)
            self.assertIn("dry-run", out.lower())
            self.assertIn("project", out)
            # File unchanged
            with open(path, encoding="utf-8") as f:
                self.assertIn("proj:work", f.read())
        finally:
            os.unlink(path)

    def test_rename_key_applies_change(self):
        path = self._make_file("[ ] T Task  proj:work\n")
        try:
            out, err, rc = run_cli(
                "migrate", path, "--migration", "rename-key=proj=project"
            )
            self.assertEqual(rc, 0)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("project:work", content)
            self.assertNotIn("proj:work", content)
        finally:
            os.unlink(path)

    def test_normalize_elapsed_converts_minutes(self):
        path = self._make_file("[ ] T Task  elapsed:90m\n")
        try:
            out, err, rc = run_cli("migrate", path, "--migration", "normalize-elapsed")
            self.assertEqual(rc, 0)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("elapsed:1h30m", content)
        finally:
            os.unlink(path)

    def test_backup_flag_creates_bak(self):
        path = self._make_file("[ ] T Task  proj:work\n")
        try:
            out, err, rc = run_cli(
                "migrate", path, "--migration", "rename-key=proj=project", "--backup"
            )
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.exists(path + ".bak"))
        finally:
            os.unlink(path)
            if os.path.exists(path + ".bak"):
                os.unlink(path + ".bak")

    def test_no_changes_exits_zero(self):
        path = self._make_file("[ ] T Task  project:work\n")
        try:
            out, err, rc = run_cli(
                "migrate", path, "--migration", "rename-key=proj=project"
            )
            self.assertEqual(rc, 0)
            self.assertIn("No changes", out)
        finally:
            os.unlink(path)

    def test_missing_file_exits_nonzero(self):
        out, err, rc = run_cli(
            "migrate", "/nonexistent/path.txt", "--migration", "normalize-elapsed"
        )
        self.assertNotEqual(rc, 0)


class LifeTxtLintFixTests(unittest.TestCase):
    """Tests for lint --fix auto-correction."""

    def _make_file(self, text):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(text)
        f.flush()
        f.close()
        return f.name

    def test_fix_renames_typo_key_in_place(self):
        path = self._make_file("[ ] T Task  proj:work\n")
        try:
            out, err, rc = run_cli("lint", path, "--fix")
            self.assertEqual(rc, 0)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("project:work", content)
            self.assertNotIn("proj:work", content)
        finally:
            os.unlink(path)

    def test_fix_reports_count(self):
        path = self._make_file(
            "[ ] T Task  proj:work\n[ ] T Another  date:2026-01-01\n"
        )
        try:
            out, err, rc = run_cli("lint", path, "--fix")
            self.assertIn("Fixed", out)
        finally:
            os.unlink(path)

    def test_fix_does_not_affect_clean_file(self):
        path = self._make_file("[ ] T Task  project:work  due:2026-01-01\n")
        try:
            out, err, rc = run_cli("lint", path, "--fix")
            self.assertEqual(rc, 0)
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("project:work", content)
        finally:
            os.unlink(path)


class LifeTxtReviewMarkdownTests(unittest.TestCase):
    """Tests for review --format markdown."""

    def _make_file(self, text):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(text)
        f.flush()
        f.close()
        return f.name

    def test_markdown_output_has_heading(self):
        import datetime as _dt

        today = _dt.date.today()
        path = self._make_file(
            "[x] T Completed_task  done:%s\n[ ] T Open_task\n" % today.isoformat()
        )
        try:
            out, err, rc = run_cli("review", path, "--format", "markdown", "--week")
            self.assertEqual(rc, 0)
            self.assertTrue(out.startswith("#"))
            self.assertIn("Tasks", out)
        finally:
            os.unlink(path)

    def test_markdown_completed_section(self):
        import datetime as _dt

        today = _dt.date.today()
        path = self._make_file("[x] T My_done_task  done:%s\n" % today.isoformat())
        try:
            out, err, rc = run_cli("review", path, "--format", "markdown", "--week")
            self.assertEqual(rc, 0)
            self.assertIn("Completed", out)
            self.assertIn("My_done_task", out)
        finally:
            os.unlink(path)

    def test_markdown_habit_bar(self):
        path = self._make_file(
            "[x] H Daily_habit\n[x] H Daily_habit\n[ ] H Daily_habit\n"
        )
        try:
            out, err, rc = run_cli("review", path, "--format", "markdown")
            self.assertEqual(rc, 0)
            self.assertIn("Habits", out)
        finally:
            os.unlink(path)


class LifeTxtFilterLimitTests(unittest.TestCase):
    """Tests for filter --limit N."""

    def _make_file(self, text):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(text)
        f.flush()
        f.close()
        return f.name

    def test_limit_restricts_output(self):
        text = "".join("[ ] T Task_%d\n" % i for i in range(10))
        path = self._make_file(text)
        try:
            out, err, rc = run_cli("filter", path, "--limit", "3")
            self.assertEqual(rc, 0)
            lines = [line for line in out.strip().splitlines() if line.startswith("[")]
            self.assertLessEqual(len(lines), 3)
        finally:
            os.unlink(path)

    def test_limit_zero_returns_all(self):
        text = "".join("[ ] T Task_%d\n" % i for i in range(5))
        path = self._make_file(text)
        try:
            out, err, rc = run_cli("filter", path, "--limit", "0")
            self.assertEqual(rc, 0)
            lines = [line for line in out.strip().splitlines() if line.startswith("[")]
            self.assertEqual(len(lines), 5)
        finally:
            os.unlink(path)


class LifeTxtSearchHighlightCountTests(unittest.TestCase):
    """Tests for search --highlight and --count."""

    def _make_file(self, text):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(text)
        f.flush()
        f.close()
        return f.name

    def test_count_returns_number(self):
        path = self._make_file(
            "[ ] T Apple_task\n[ ] T Banana_task\n[ ] T Another_apple\n"
        )
        try:
            out, err, rc = run_cli("search", path, "apple", "--count")
            self.assertEqual(rc, 0)
            self.assertEqual(out.strip(), "2")
        finally:
            os.unlink(path)

    def test_highlight_includes_ansi_codes(self):
        path = self._make_file("[ ] T Find_this_item\n")
        try:
            out, err, rc = run_cli("search", path, "Find_this", "--highlight")
            self.assertEqual(rc, 0)
            self.assertIn("\033[", out)  # ANSI escape present
        finally:
            os.unlink(path)


class LifeTxtDoneDryRunTests(unittest.TestCase):
    """Tests for done --dry-run."""

    def _make_file(self, text):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(text)
        f.flush()
        f.close()
        return f.name

    def test_dry_run_does_not_write(self):
        path = self._make_file("[ ] T Preview_task\n")
        original = open(path, encoding="utf-8").read()
        try:
            out, err, rc = run_cli("done", path, "--line", "1", "--dry-run")
            self.assertEqual(rc, 0)
            self.assertIn("dry-run", out.lower())
            with open(path, encoding="utf-8") as f:
                self.assertEqual(f.read(), original)  # File unchanged
        finally:
            os.unlink(path)

    def test_dry_run_shows_would_mark(self):
        path = self._make_file("[ ] T My_pending_task\n")
        try:
            out, err, rc = run_cli("done", path, "--line", "1", "--dry-run")
            self.assertEqual(rc, 0)
            self.assertIn("My_pending_task", out)
        finally:
            os.unlink(path)


class LifeTxtFromMarkdownTests(unittest.TestCase):
    """Tests for the from-markdown command."""

    def test_converts_unchecked_task(self):
        out, err, rc = run_cli("from-markdown", "-", input_text="- [ ] My open task\n")
        self.assertEqual(rc, 0)
        self.assertIn("[ ]", out)
        self.assertIn("My_open_task", out)

    def test_converts_checked_task(self):
        out, err, rc = run_cli("from-markdown", "-", input_text="- [x] Done task\n")
        self.assertEqual(rc, 0)
        self.assertIn("[x]", out)

    def test_converts_multiple_tasks(self):
        text = "- [ ] Task one\n- [x] Task two\n- [ ] Task three\n"
        out, err, rc = run_cli("from-markdown", "-", input_text=text)
        self.assertEqual(rc, 0)
        self.assertIn("Task_one", out)
        self.assertIn("Task_two", out)
        self.assertIn("Task_three", out)

    def test_project_flag_applied(self):
        out, err, rc = run_cli(
            "from-markdown", "-", "--project", "myproject", input_text="- [ ] A task\n"
        )
        self.assertEqual(rc, 0)
        self.assertIn("project:myproject", out)

    def test_non_task_lines_ignored(self):
        text = "# Heading\nSome paragraph.\n- [ ] Real task\n- Note without checkbox\n"
        out, err, rc = run_cli("from-markdown", "-", input_text=text)
        self.assertEqual(rc, 0)
        items = [line for line in out.strip().splitlines() if line.startswith("[")]
        self.assertEqual(len(items), 1)

    def test_asterisk_bullet_supported(self):
        out, err, rc = run_cli("from-markdown", "-", input_text="* [ ] Star task\n")
        self.assertEqual(rc, 0)
        self.assertIn("Star_task", out)


class LifeTxtSummaryCompareTests(unittest.TestCase):
    """Tests for summary --compare."""

    def _make_file(self, text):
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(text)
        f.flush()
        f.close()
        return f.name

    def test_compare_shows_both_files(self):
        a = self._make_file("[ ] T Task_one\n[ ] T Task_two\n")
        b = self._make_file(
            "[ ] T Task_one\n[x] T Task_two  done:2026-01-01\n[ ] T Task_three\n"
        )
        try:
            out, err, rc = run_cli("summary", a, "--compare", b)
            self.assertEqual(rc, 0)
            self.assertIn("Items", out)
        finally:
            os.unlink(a)
            os.unlink(b)

    def test_compare_shows_delta(self):
        a = self._make_file("[ ] T Task_one\n")
        b = self._make_file("[ ] T Task_one\n[ ] T Task_two\n[ ] T Task_three\n")
        try:
            out, err, rc = run_cli("summary", a, "--compare", b)
            self.assertEqual(rc, 0)
            self.assertIn("+2", out)
        finally:
            os.unlink(a)
            os.unlink(b)


class LifeTxtCliExpansionTests(unittest.TestCase):
    def _make_file(self, text):
        handle = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        handle.write(text)
        handle.flush()
        handle.close()
        return handle.name

    def test_agenda_json_includes_occurrence_metadata(self):
        path = self._make_file(
            "[ ] T Daily_check from:2026-06-01T09:00 repeat:daily id:t-daily\n"
        )
        try:
            out, err, rc = run_cli(
                "agenda",
                path,
                "--from",
                "2026-06-03",
                "--to",
                "2026-06-03",
                "--format",
                "json",
            )
            self.assertEqual(rc, 0, err)
            data = json.loads(out)
            self.assertEqual("t-daily", data[0]["source_id"])
            self.assertEqual("daily", data[0]["repeat_rule"])
            self.assertEqual("2026-06-03T09:00", data[0]["occurrence_start"])
            self.assertEqual(3, data[0]["occurrence_index"])
        finally:
            os.unlink(path)

    def test_agenda_blocked_filter_and_width(self):
        path = self._make_file(
            "[ ] T Parent do:2026-06-01 id:p1\n"
            "[ ] T Child do:2026-06-01 depends_on:p1 id:c1\n"
        )
        try:
            out, err, rc = run_cli(
                "agenda",
                path,
                "--from",
                "2026-06-01",
                "--to",
                "2026-06-01",
                "--blocked",
                "--width",
                "60",
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("Child", out)
            self.assertNotIn("Parent", out)
        finally:
            os.unlink(path)

    def test_agenda_blocked_mode_only_and_hide(self):
        path = self._make_file(
            "[ ] T Parent do:2026-06-01 id:p1\n"
            "[ ] T Child do:2026-06-01 depends_on:p1 id:c1\n"
            "[ ] T Free do:2026-06-01 id:f1\n"
        )
        try:
            out, err, rc = run_cli(
                "agenda",
                path,
                "--from",
                "2026-06-01",
                "--to",
                "2026-06-01",
                "--blocked",
                "only",
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("Child", out)
            self.assertNotIn("Free", out)

            out, err, rc = run_cli(
                "agenda",
                path,
                "--from",
                "2026-06-01",
                "--to",
                "2026-06-01",
                "--blocked",
                "hide",
            )
            self.assertEqual(rc, 0, err)
            self.assertNotIn("Child", out)
            self.assertIn("Free", out)
        finally:
            os.unlink(path)

    def test_stats_width_compact_output(self):
        path = self._make_file("[x] T Done done:2026-06-10 project:work\n")
        try:
            out, err, rc = run_cli(
                "stats",
                path,
                "--from",
                "2026-06-01",
                "--to",
                "2026-06-30",
                "--width",
                "50",
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("tasks done", out)
            self.assertLessEqual(max(len(line) for line in out.splitlines()), 50)
        finally:
            os.unlink(path)

    def test_stats_uses_shared_item_filters(self):
        path = self._make_file(
            "[x] T Research done:2026-06-10 project:work tag:focus assignee:alice\n"
            "[x] T Other done:2026-06-10 project:work tag:other assignee:bob\n"
            "[N] J Notes on:2026-06-10 tag:focus\n"
        )
        try:
            out, err, rc = run_cli(
                "stats",
                path,
                "--from",
                "2026-06-01",
                "--to",
                "2026-06-30",
                "--tag",
                "focus",
                "--assignee",
                "alice",
                "--format",
                "json",
            )
            self.assertEqual(rc, 0, err)
            data = json.loads(out)
            self.assertEqual(1, data["tasks"]["total"])
            self.assertEqual(1, data["tasks"]["done"])
            self.assertEqual(
                {"work": {"done": 1, "total": 1, "rate": 100}}, data["by_project"]
            )
        finally:
            os.unlink(path)

    def test_stats_reads_stdin_path(self):
        out, err, rc = run_cli(
            "stats",
            "-",
            "--from",
            "2026-06-01",
            "--to",
            "2026-06-30",
            "--format",
            "json",
            input_text="[x] T Done done:2026-06-10\n",
        )

        self.assertEqual(rc, 0, err)
        data = json.loads(out)
        self.assertEqual(1, data["tasks"]["total"])

    def test_to_json_occurrences_exports_generated_records(self):
        text = (
            "[ ] E Training repeat:RRULE:FREQ=WEEKLY;BYDAY=MO,WE;COUNT=3 "
            "from:2026-06-01T09:00 to:2026-06-01T10:00 id:event_training\n"
        )

        out, err, rc = run_cli(
            "to-json",
            "--occurrences",
            "--after",
            "2026-06-01",
            "--before",
            "2026-06-03",
            "--pretty",
            input_text=text,
        )

        self.assertEqual(rc, 0, err)
        data = json.loads(out)
        self.assertEqual(2, len(data))
        self.assertEqual(
            ["2026-06-01T09:00", "2026-06-03T09:00"],
            [row["occurrence_start"] for row in data],
        )
        self.assertEqual(["Training", "Training"], [row["title"] for row in data])
        self.assertEqual(
            ["event_training", "event_training"], [row["source_id"] for row in data]
        )
        self.assertEqual([1, 2], [row["occurrence_index"] for row in data])

    def test_to_csv_occurrences_exports_stable_columns(self):
        text = (
            "[ ] H Standup repeat:daily on:2026-06-01 at:09:00 "
            "id:habit_standup project:work\n"
        )

        out, err, rc = run_cli(
            "to-csv",
            "--occurrences",
            "--after",
            "2026-06-02",
            "--before",
            "2026-06-03",
            input_text=text,
        )

        self.assertEqual(rc, 0, err)
        lines = normalize_newlines(out).splitlines()
        self.assertEqual(3, len(lines))
        self.assertIn("when,key,line,source_id,occurrence_start", lines[0])
        self.assertIn("2026-06-02T09:00", lines[1])
        self.assertIn("2026-06-03T09:00", lines[2])
        self.assertIn("habit_standup", out)
        self.assertIn("Standup", out)

    def test_to_jsonl_occurrences_exports_one_row_per_occurrence(self):
        text = "[ ] H Stretch repeat:daily on:2026-06-01 at:07:00 count:2 id:habit_stretch\n"

        out, err, rc = run_cli(
            "to-jsonl",
            "--occurrences",
            "--after",
            "2026-06-01",
            "--before",
            "2026-06-02",
            input_text=text,
        )

        self.assertEqual(rc, 0, err)
        rows = [json.loads(line) for line in normalize_newlines(out).splitlines()]
        self.assertEqual(
            ["2026-06-01T07:00", "2026-06-02T07:00"],
            [row["occurrence_start"] for row in rows],
        )
        self.assertEqual(
            ["habit_stretch", "habit_stretch"], [row["source_id"] for row in rows]
        )

    def test_to_json_occurrences_requires_bounded_range(self):
        out, err, rc = run_cli(
            "to-json",
            "--occurrences",
            input_text="[ ] H Stretch repeat:daily on:2026-06-01 at:07:00\n",
        )

        self.assertEqual("", out)
        self.assertEqual(1, rc)
        self.assertIn("--occurrences requires both --after and --before", err)

    def test_encrypt_decrypt_key_file(self):
        path = self._make_file("[N] N Secret note:hidden\n")
        key_path = self._make_file("passphrase\n")
        try:
            out, err, rc = run_cli(
                "encrypt", path, "--field", "note", "--key-file", key_path
            )
            self.assertEqual(rc, 0, err)
            encrypted = Path(path).read_text(encoding="utf-8")
            self.assertIn("note:enc:XSK:", encrypted)
            out, err, rc = run_cli(
                "decrypt", path, "--field", "note", "--key-file", key_path
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("note:hidden", Path(path).read_text(encoding="utf-8"))
        finally:
            os.unlink(path)
            os.unlink(key_path)

    def test_encrypt_decrypt_aesgcm_when_cryptography_is_installed(self):
        try:
            import cryptography  # noqa: F401
        except Exception:
            self.skipTest("cryptography is not installed")

        path = self._make_file("[N] N Secret note:hidden\n")
        key_path = self._make_file("passphrase\n")
        try:
            out, err, rc = run_cli(
                "encrypt",
                path,
                "--field",
                "note",
                "--key-file",
                key_path,
                "--algorithm",
                "aesgcm",
            )
            self.assertEqual(rc, 0, err)
            encrypted = Path(path).read_text(encoding="utf-8")
            self.assertIn("note:enc:GCM:", encrypted)

            out, err, rc = run_cli(
                "decrypt", path, "--field", "note", "--key-file", key_path
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("note:hidden", Path(path).read_text(encoding="utf-8"))
        finally:
            os.unlink(path)
            os.unlink(key_path)

    def test_done_refuses_configured_generated_path(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            life_path = os.path.join(temp_dir, "generated.life.txt")
            config_path = os.path.join(temp_dir, ".lifetxt.json")
            Path(life_path).write_text("[ ] T Task id:t1\n", encoding="utf-8")
            Path(config_path).write_text(
                json.dumps({"generated_paths": [life_path]}),
                encoding="utf-8",
            )

            out, err, rc = run_cli("--config", config_path, "done", life_path, "t1")

            self.assertEqual("", out)
            self.assertEqual(1, rc)
            self.assertIn("refuses to modify generated file", err)
            self.assertEqual(
                "[ ] T Task id:t1\n", Path(life_path).read_text(encoding="utf-8")
            )

    def test_review_html_output(self):
        path = self._make_file("[x] T Done done:2026-06-10\n")
        try:
            out, err, rc = run_cli(
                "review",
                path,
                "--from",
                "2026-06-01",
                "--to",
                "2026-06-30",
                "--format",
                "html",
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("<!doctype html>", out)
            self.assertIn("<h1>Review</h1>", out)
        finally:
            os.unlink(path)

    def test_plot_svg_output(self):
        path = self._make_file("[x] T Done done:2026-06-10\n")
        try:
            out, err, rc = run_cli(
                "plot",
                path,
                "--chart",
                "tasks",
                "--from",
                "2026-06-01",
                "--to",
                "2026-06-30",
                "--format",
                "svg",
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("<svg", out)
            self.assertIn("Tasks Completed", out)
        finally:
            os.unlink(path)

    def test_export_heatmap_svg_output(self):
        path = self._make_file("[x] T Done done:2026-06-10\n")
        try:
            out, err, rc = run_cli(
                "export-heatmap",
                path,
                "--from",
                "2026-06-01",
                "--to",
                "2026-06-30",
                "--title",
                "Work heatmap",
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("<svg", out)
            self.assertIn("Work heatmap", out)
            self.assertIn("2026-06-10: 1", out)
        finally:
            os.unlink(path)

    def test_batch_done_dry_run(self):
        path = self._make_file("[ ] T Task id:t1\n")
        try:
            out, err, rc = run_cli("batch", "done", path, "--id", "t1", "--dry-run")
            self.assertEqual(rc, 0, err)
            self.assertIn("Planned 1 batch operation", out)
            self.assertIn("[ ] T Task", Path(path).read_text(encoding="utf-8"))
        finally:
            os.unlink(path)

    def test_batch_tag_rename_updates_multiple_files(self):
        first = self._make_file("[ ] T Task_one tag:old\n")
        second = self._make_file("[ ] T Task_two tag:old\n")
        try:
            out, err, rc = run_cli(
                "batch", "tag-rename", first, second, "--old", "old", "--new", "new"
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("Applied 2 batch operation", out)
            self.assertIn("tag:new", Path(first).read_text(encoding="utf-8"))
            self.assertIn("tag:new", Path(second).read_text(encoding="utf-8"))
        finally:
            os.unlink(first)
            os.unlink(second)

    def test_filter_table_output_and_width(self):
        path = self._make_file(
            "[x] T Write_Report project:research\n[ ] T Read_Papers project:research\n"
        )
        try:
            out, err, rc = run_cli("filter", path, "--format", "table")
            self.assertEqual(rc, 0, err)
            self.assertIn("STATUS", out)
            self.assertIn("Write_Report", out)
            self.assertIn("research", out)

            out, err, rc = run_cli("filter", path, "--format", "table", "--width", "40")
            self.assertEqual(rc, 0, err)
            self.assertIn("Write_Report", out)
            self.assertLessEqual(max(len(line) for line in out.splitlines()), 40)
        finally:
            os.unlink(path)


class LifeTxtShareDigestTemplateTests(unittest.TestCase):
    def _make_file(self, text):
        handle = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        handle.write(text)
        handle.flush()
        handle.close()
        return handle.name

    def test_share_html_output_is_self_contained(self):
        path = self._make_file(
            "[x] T Write_Report project:research elapsed:2h\n"
            "[ ] T Read_Papers project:research\n"
        )
        out_path = path + ".html"
        try:
            out, err, rc = run_cli(
                "share", path, "-o", out_path, "--title", "Weekly report"
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("Wrote", out)
            html_text = Path(out_path).read_text(encoding="utf-8")
            self.assertIn("<!doctype html>", html_text)
            self.assertIn("Weekly report", html_text)
            self.assertIn("Write_Report", html_text)
            self.assertIn("<svg", html_text)
        finally:
            os.unlink(path)
            if os.path.exists(out_path):
                os.unlink(out_path)

    def test_share_markdown_output_with_filters(self):
        path = self._make_file(
            "[x] T Write_Report project:research\n[ ] T Read_Papers project:other\n"
        )
        out_path = path + ".md"
        try:
            out, err, rc = run_cli(
                "share",
                path,
                "--project",
                "research",
                "--format",
                "markdown",
                "-o",
                out_path,
            )
            self.assertEqual(rc, 0, err)
            md_text = Path(out_path).read_text(encoding="utf-8")
            self.assertIn("Write_Report", md_text)
            self.assertNotIn("Read_Papers", md_text)
        finally:
            os.unlink(path)
            if os.path.exists(out_path):
                os.unlink(out_path)

    def test_digest_dry_run_file_channel_makes_no_write(self):
        path = self._make_file("[x] T Done done:2026-06-10\n")
        digest_path = path + ".digest.md"
        try:
            out, err, rc = run_cli(
                "digest",
                path,
                "--month",
                "2026-06",
                "--format",
                "file",
                "--path",
                digest_path,
                "--dry-run",
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("[dry-run]", out)
            self.assertFalse(os.path.exists(digest_path))
        finally:
            os.unlink(path)

    def test_digest_file_channel_appends_markdown(self):
        path = self._make_file("[x] T Done done:2026-06-10\n")
        digest_path = path + ".digest.md"
        try:
            out, err, rc = run_cli(
                "digest",
                path,
                "--month",
                "2026-06",
                "--format",
                "file",
                "--path",
                digest_path,
            )
            self.assertEqual(rc, 0, err)
            self.assertTrue(os.path.exists(digest_path))
            text = Path(digest_path).read_text(encoding="utf-8")
            self.assertIn("lifetxt digest", text)
            self.assertIn("Completed tasks: 1", text)
        finally:
            os.unlink(path)
            if os.path.exists(digest_path):
                os.unlink(digest_path)

    def test_digest_slack_webhook_requires_env_var_before_network(self):
        path = self._make_file("[x] T Done done:2026-06-10\n")
        try:
            out, err, rc = run_cli(
                "digest",
                path,
                "--format",
                "slack-webhook",
                "--url-env",
                "LIFETXT_TEST_MISSING_WEBHOOK_ENV",
            )
            self.assertEqual(rc, 1)
            self.assertIn("LIFETXT_TEST_MISSING_WEBHOOK_ENV", err)
        finally:
            os.unlink(path)

    def test_digest_email_dry_run_with_smtp_port(self):
        path = self._make_file("[x] T Done done:2026-06-10\n")
        try:
            out, err, rc = run_cli(
                "digest",
                path,
                "--month",
                "2026-06",
                "--format",
                "email",
                "--to",
                "me@example.com",
                "--smtp-port",
                "587",
                "--dry-run",
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("[dry-run]", out)
            self.assertIn("port 587", out)
        finally:
            os.unlink(path)

    def test_digest_email_invalid_smtp_port_fails_before_dry_run_output(self):
        path = self._make_file("[x] T Done done:2026-06-10\n")
        try:
            out, err, rc = run_cli(
                "digest",
                path,
                "--month",
                "2026-06",
                "--format",
                "email",
                "--to",
                "me@example.com",
                "--smtp-port",
                "0",
                "--dry-run",
            )
            self.assertEqual("", out)
            self.assertEqual(1, rc)
            self.assertIn("SMTP port", err)
        finally:
            os.unlink(path)

    def test_template_list_and_apply(self):
        life_path = self._make_file("[ ] T Existing\n")
        config_path = self._make_file(
            json.dumps(
                {
                    "templates": {
                        "weekly_review": {
                            "lines": [
                                "[ ] T Weekly_Review due:{next_monday} project:reflection",
                            ]
                        }
                    }
                }
            )
        )
        try:
            out, err, rc = run_cli("--config", config_path, "template", "list")
            self.assertEqual(rc, 0, err)
            self.assertIn("weekly_review", out)

            out, err, rc = run_cli(
                "--config",
                config_path,
                "template",
                "apply",
                "weekly_review",
                "--append",
                life_path,
                "--dry-run",
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("[dry-run]", out)
            self.assertNotIn(
                "Weekly_Review", Path(life_path).read_text(encoding="utf-8")
            )

            out, err, rc = run_cli(
                "--config",
                config_path,
                "template",
                "apply",
                "weekly_review",
                "--append",
                life_path,
            )
            self.assertEqual(rc, 0, err)
            self.assertIn("Weekly_Review", Path(life_path).read_text(encoding="utf-8"))
        finally:
            os.unlink(life_path)
            os.unlink(config_path)

    def test_template_apply_unknown_name_errors(self):
        life_path = self._make_file("[ ] T Existing\n")
        try:
            out, err, rc = run_cli(
                "template", "apply", "does_not_exist", "--append", life_path
            )
            self.assertEqual(rc, 1)
            self.assertIn("Template not found", err)
        finally:
            os.unlink(life_path)


class LifeTxtDemoCommandTests(unittest.TestCase):
    def test_demo_generates_requested_count_from_date(self):
        out, err, rc = run_cli("demo", "--count", "9", "--date", "2026-07-12T09:30")

        items, diagnostics = parse_text(out)
        self.assertEqual("", err)
        self.assertEqual(0, rc)
        self.assertEqual([], [d for d in diagnostics if d.severity == "error"])
        self.assertEqual(9, len(items))
        self.assertEqual(
            ["T", "E", "D", "R", "H", "N", "S", "M", "J"], [item.kind for item in items]
        )
        self.assertEqual(["2026-07-12"], items[0].details["do"])
        self.assertEqual(["2026-07-14"], items[0].details["due"])

    def test_demo_filters_types_and_start_index(self):
        out, err, rc = run_cli(
            "demo",
            "--count",
            "2",
            "--date",
            "2026-07-12",
            "--types",
            "S,M",
            "--start-index",
            "10",
            "--person",
            "self",
            "--person",
            "alice",
        )

        items, diagnostics = parse_text(out)
        self.assertEqual("", err)
        self.assertEqual(0, rc)
        self.assertEqual([], [d for d in diagnostics if d.severity == "error"])
        self.assertEqual(["S", "M"], [item.kind for item in items])
        self.assertEqual(["demo_status_010"], items[0].details["id"])
        self.assertEqual(["demo_message_011"], items[1].details["id"])
        self.assertIn(items[0].details["person"][0], ("self", "alice"))

    def test_demo_preserves_timezone_in_timed_values(self):
        out, err, rc = run_cli(
            "demo",
            "--count",
            "1",
            "--date",
            "2026-07-12T09:30:15+09:00",
            "--types",
            "E",
        )

        items, diagnostics = parse_text(out)
        self.assertEqual("", err)
        self.assertEqual(0, rc)
        self.assertEqual([], [d for d in diagnostics if d.severity == "error"])
        self.assertEqual(1, len(items))
        self.assertIn("+09:00", items[0].details["from"][0])
        self.assertIn("+09:00", items[0].details["to"][0])

    def test_demo_output_and_append_continue_demo_ids(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "demo.life.txt")

            out, err, rc = run_cli(
                "demo", "--count", "2", "--date", "2026-07-12", "-o", path
            )
            self.assertEqual("", err)
            self.assertEqual(0, rc)
            self.assertIn("Generated 2 demo item(s)", out)

            out, err, rc = run_cli(
                "demo", "--count", "2", "--date", "2026-07-13", "-o", path, "--append"
            )
            self.assertEqual("", err)
            self.assertEqual(0, rc)
            self.assertIn("Appended 2 demo item(s)", out)

            text = Path(path).read_text(encoding="utf-8")
            items, diagnostics = parse_text(text)
            self.assertEqual([], [d for d in diagnostics if d.severity == "error"])
            self.assertEqual(4, len(items))
            ids = [item.details["id"][0] for item in items]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertIn("demo_task_003", ids)
            self.assertIn("demo_event_004", ids)

    def test_demo_invalid_date_errors(self):
        out, err, rc = run_cli("demo", "--date", "not-a-date")

        self.assertEqual("", out)
        self.assertEqual(1, rc)
        self.assertIn("--date must be", err)

    def test_demo_append_requires_output(self):
        out, err, rc = run_cli("demo", "--append")

        self.assertEqual("", out)
        self.assertEqual(1, rc)
        self.assertIn("--append requires --output", err)


if __name__ == "__main__":
    unittest.main()
