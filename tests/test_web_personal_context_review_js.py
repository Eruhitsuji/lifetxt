"""Behavioral coverage for Personal Context review-outcome JS (#960/#961)."""

import json
import re
import shutil
import subprocess
import unittest

from lifetxt.web_assets import HTML_PAGE


def _script_block():
    match = re.search(r"<script>(.*)</script>", HTML_PAGE, re.S)
    assert match is not None
    script = match.group(1)
    end = script.index("function renderPersonalContextPreview")
    renderer_start = script.index("function personalContextTags")
    return script[renderer_start:end]


_HARNESS = r"""
%s

// ── Minimal DOM/runtime stub, matching the established Node harness
// pattern used by tests.test_web_quick_status_js. ──
const state = {
  current: {
    setAttribute: (name, value) => { state.current[name] = value; },
    getAttribute: name => state.current[name],
    _menus: [],
    querySelectorAll: selector => selector.includes("[open]")
      ? state.current._menus.filter(menu => menu.open) : state.current._menus,
    set innerHTML(html) {
      this._html = html;
      this._menus = [...html.matchAll(/<details class="personal-context-review-menu" data-personal-context-id="([^"]+)"/g)]
        .map(match => ({dataset: {personalContextId: match[1]}, open: false}));
    },
    get innerHTML() { return this._html || ""; },
    dataset: {
      personalContextItems: "[]",
      personalContextSourceRevision: "",
    },
  },
  filter: {value: "current"},
};
global.document = {
  getElementById: id => {
    if (id === "personal-context-current") return state.current;
    if (id === "personal-context-filter") return state.filter;
    if (id === "personal-context-feedback") return state.feedback || (state.feedback = {textContent: ""});
    return null;
  },
  querySelectorAll: () => [],
};
global.window = {scrollY: 0, scrollTo: (_x, y) => { global.window.scrollY = y; }};
const t = value => value;
const escapeHtml = value => String(value);
let personalContextReadOnly = false;
let personalContextLoadRevision = 0;
const personalContextSelectedIds = new Set();
const PERSONAL_CONTEXT_DOMAINS = ["profile", "preference", "skill", "goal", "project"];
const PERSONAL_CONTEXT_LABELS = {profile: "Profile", preference: "Preferences", skill: "Skills", goal: "Goals", project: "Projects"};

let apiCalls = [];
let apiImpl = null;
const api = async (path, options) => {
  apiCalls.push({path, options});
  return apiImpl(path, options);
};

async function reviewRequest(call) {
  const request = new Request("http://localhost" + call.path, call.options);
  return {
    path: call.path,
    method: request.method,
    content_type: request.headers.get("content-type"),
    body: await request.json(),
  };
}

function fakePage(offset, limit, total) {
  const items = [];
  for (let i = offset; i < Math.min(offset + limit, total); i += 1) {
    items.push({id: `item${i}`, title: `Item ${i}`, stale: false, details: {}});
  }
  return {
    schema: "personal-context-capsule-v1",
    items,
    offset,
    count: items.length,
    total_count: total,
    has_more: offset + items.length < total,
    source_revision: `rev-${total}`,
    currentness_counts: {current: total, stale: 0},
  };
}


async function main() {
  const results = {};

  // 1. A single page (<=100 loaded) refetches exactly that page, not the
  //    default page-1-only shape, and starts offset back at 0.
  state.current.dataset.personalContextItems = JSON.stringify(
    fakePage(0, 40, 40).items
  );
  apiCalls = [];
  apiImpl = async (path) => {
    const match = /offset=(\d+)/.exec(path);
    const offset = match ? Number(match[1]) : 0;
    return fakePage(offset, 100, 40);
  };
  const small = await refreshLoadedPersonalContext();
  results.small_page_calls = apiCalls.length;
  results.small_page_items = small.items.length;
  results.small_page_offset = new URLSearchParams(apiCalls[0].path.split("?")[1]).get("offset");

  // 2. A range spanning more than one 100-record server page (as produced
  //    by two Load more clicks) is refetched in full, not reset to the
  //    first page -- the actual #961 regression.
  state.current.dataset.personalContextItems = JSON.stringify(
    fakePage(0, 250, 250).items
  );
  apiCalls = [];
  apiImpl = async (path) => {
    const match = /offset=(\d+)/.exec(path);
    const offset = match ? Number(match[1]) : 0;
    return fakePage(offset, 100, 250);
  };
  const large = await refreshLoadedPersonalContext();
  results.large_page_calls = apiCalls.length;
  results.large_page_items = large.items.length;
  results.large_page_has_more = large.has_more;
  results.large_page_ids = large.items.map(row => row.id);

  // 3. include_stale is preserved across the refresh.
  state.filter.value = "include-stale";
  state.current.dataset.personalContextItems = JSON.stringify(fakePage(0, 10, 10).items);
  apiCalls = [];
  apiImpl = async () => fakePage(0, 10, 10);
  await refreshLoadedPersonalContext();
  results.include_stale_forwarded = apiCalls.every(call => call.path.includes("include_stale=true"));
  state.filter.value = "current";

  // Switching to stale-only clears the selection and preserves the filter
  // on subsequent pages and on a refresh after the last fact is reviewed.
  state.filter.value = "stale-only";
  personalContextSelectedIds.add("item0");
  apiCalls = [];
  apiImpl = async (path) => {
    const params = new URLSearchParams(path.split("?")[1]);
    return {...fakePage(Number(params.get("offset")), Number(params.get("limit")), 103), stale_only: true};
  };
  await changePersonalContextFilter();
  results.selection_cleared = !personalContextSelectedIds.size;
  await loadMorePersonalContext();
  results.stale_only_forwarded = apiCalls.filter(call => call.path.includes("?")).every(call => call.path.includes("stale_only=true"));
  results.filtered_page_items = JSON.parse(state.current.dataset.personalContextItems).length;
  personalContextSelectedIds.add("item0");
  apiImpl = async () => ({...fakePage(0, 100, 0), stale_only: true});
  await refreshLoadedPersonalContext();
  results.reviewed_selection_cleared = !personalContextSelectedIds.size;
  results.filtered_empty = state.current.innerHTML.includes("No records need review.");
  state.filter.value = "current";

  // 4. Scroll position is restored after the refresh (never reset to top
  //    just because a review action ran).
  global.window.scrollY = 842;
  state.current.dataset.personalContextItems = JSON.stringify(fakePage(0, 10, 10).items);
  apiImpl = async () => fakePage(0, 10, 10);
  await refreshLoadedPersonalContext();
  results.scroll_restored = global.window.scrollY;

  // 5. reconfirmPersonalContext/expirePersonalContext/correctPersonalContext
  //    all call the shared refresh, never the full-reset loadPersonalContext.
  apiCalls = [];
  apiImpl = async (path) => {
    if (path.includes("/reconfirm")) return {id: "item1", reconfirmed: true};
    return fakePage(0, 10, 10);
  };
  state.current.dataset.personalContextItems = JSON.stringify(fakePage(0, 10, 10).items);
  await reconfirmPersonalContext("item1");
  results.reconfirm_refreshed = apiCalls.some(call => call.path.startsWith("/api/personal-context?"));
  results.reconfirm_feedback = state.feedback.textContent;

  apiCalls = [];
  apiImpl = async (path) => {
    if (path.includes("/expire")) return {id: "item1", state: "expired"};
    return fakePage(0, 10, 10);
  };
  await expirePersonalContext("item1");
  results.expire_feedback = state.feedback.textContent;
  results.expire_called_expire_route = apiCalls.some(call => call.path.includes("/expire"));

  // The selection toolbar must send JSON that the server will decode.
  state.current.dataset.personalContextSourceRevision = "before-review";
  togglePersonalContextSelection("item0", true);
  togglePersonalContextSelection("item1", true);
  apiCalls = [];
  window.confirm = () => false;
  await bulkReconfirmPersonalContext();
  results.no_request_after_cancel = apiCalls.length === 0;
  window.confirm = () => true;
  apiImpl = async path => {
    if (path === "/api/personal-context/bulk-review") {
      return {selected: 2, succeeded: 1, conflicted: 0, failed: 1, results: [
        {id: "item0", status: "succeeded"},
        {id: "item1", status: "failed"},
      ]};
    }
    return fakePage(0, 10, 10);
  };
  await bulkReconfirmPersonalContext();
  results.bulk_reconfirm_request = await reviewRequest(apiCalls[0]);
  results.bulk_reconfirm_refreshed = apiCalls.some(call => call.path.startsWith("/api/personal-context?"));
  results.remaining_selection = [...personalContextSelectedIds];

  apiCalls = [];
  window.prompt = () => " 2026-12-05 ";
  await bulkExpirePersonalContext();
  results.bulk_expire_request = await reviewRequest(apiCalls[0]);
  clearPersonalContextSelection();

  apiCalls = [];
  window.prompt = label => label.startsWith("Effective from") ? "2026-12-05" : "Replacement fact";
  apiImpl = async path => path.includes("?") ? fakePage(0, 10, 10) : {};
  await reconfirmPersonalContext("item1");
  await expirePersonalContext("item1");
  await changePersonalContext("item1");
  await correctPersonalContext("item1");
  results.single_review_requests = await Promise.all(apiCalls.filter(call => call.options?.method === "POST").map(reviewRequest));

  // Expanded menu state follows stable IDs after an authoritative refresh.
  state.current.dataset.personalContextItems = JSON.stringify(fakePage(0, 3, 3).items);
  renderPersonalContextCurrent(fakePage(0, 3, 3));
  state.current._menus.find(menu => menu.dataset.personalContextId === "item0").open = true;
  apiImpl = async path => path.includes("/reconfirm") ? {id: "item1", reconfirmed: true} : ({...fakePage(0, 3, 3), items: [
    {id: "item2", title: "C", details: {}},
    {id: "item0", title: "A", details: {}},
    {id: "item1", title: "B", details: {}},
  ]});
  await reconfirmPersonalContext("item1");
  results.open_menu_after_reorder = state.current._menus.filter(menu => menu.open).map(menu => menu.dataset.personalContextId);
  apiImpl = async () => ({...fakePage(0, 2, 2), items: [
    {id: "item2", title: "C", details: {}},
    {id: "item1", title: "B", details: {}},
  ]});
  await refreshLoadedPersonalContext();
  results.open_menu_after_removal = state.current._menus.filter(menu => menu.open).map(menu => menu.dataset.personalContextId);
  personalContextSelectedIds.add("item2");
  renderPersonalContextCurrent({...fakePage(0, 3, 3), items: [
    {id: "item0", title: "A long fact ".repeat(30), stale: false, details: {tag: ["profile"]}, review_policy: {mode: "periodic", days: 30, source: "inherited"}},
    {id: "item1", title: "Never reviewed", stale: false, details: {tag: ["profile"]}, review_policy: {mode: "never", source: "record_override"}},
    {id: "item2", title: "Older fact", stale: true, details: {tag: ["profile"]}, review_policy: {mode: "periodic", days: 30, source: "inherited"}},
  ]});
  results.cards = state.current.innerHTML;
  personalContextReadOnly = true;
  renderPersonalContextCurrent({...fakePage(0, 1, 1), items: [{id: "item1", title: "B", stale: true, details: {}}]});
  results.read_only_no_mutation_controls = !state.current.innerHTML.includes("Still correct") && !state.current.innerHTML.includes("personal-context-review-menu") && !state.current.innerHTML.includes("data-personal-context-select");
  results.read_only_card = state.current.innerHTML;
  personalContextReadOnly = false;
  return results;
}

main().then(results => console.log(JSON.stringify(results))).catch(error => {
  console.error(error);
  process.exit(1);
});
"""


@unittest.skipUnless(shutil.which("node"), "node is not on PATH")
class PersonalContextReviewJsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        proc = subprocess.run(
            ["node", "-e", _HARNESS % _script_block()],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        if proc.returncode != 0:
            raise AssertionError(proc.stderr or proc.stdout)
        cls.results = json.loads(proc.stdout)

    def test_open_menu_tracks_record_id_and_disappeared_records_are_ignored(self):
        self.assertEqual(["item0"], self.results["open_menu_after_reorder"])
        self.assertEqual([], self.results["open_menu_after_removal"])

    def test_read_only_renderer_hides_review_mutations(self):
        self.assertTrue(self.results["read_only_no_mutation_controls"])
        self.assertIn('class="personal-context-item ', self.results["read_only_card"])
        self.assertNotIn("personal-context-item-actions", self.results["read_only_card"])

    def test_cards_separate_fact_state_policy_and_actions(self):
        cards = self.results["cards"]
        self.assertEqual(3, cards.count('class="personal-context-item '))
        self.assertIn("personal-context-stale personal-context-item-selected", cards)
        self.assertIn('class="personal-context-item-title"', cards)
        self.assertIn('class="personal-context-item-meta"', cards)
        self.assertIn("No periodic review", cards)
        self.assertIn("Use inherited review policy", cards)
        self.assertIn("Still correct", cards)
        self.assertIn("personal-context-item-actions", cards)

    def test_small_loaded_range_is_refetched_as_one_page(self):
        self.assertEqual(1, self.results["small_page_calls"])
        self.assertEqual(40, self.results["small_page_items"])
        self.assertEqual("0", self.results["small_page_offset"])

    def test_multi_page_loaded_range_is_refetched_in_full_not_reset(self):
        # 250 previously-loaded records span three server pages (100+100+50).
        self.assertEqual(3, self.results["large_page_calls"])
        self.assertEqual(250, self.results["large_page_items"])
        self.assertFalse(self.results["large_page_has_more"])
        self.assertEqual(
            [f"item{i}" for i in range(250)], self.results["large_page_ids"]
        )

    def test_include_stale_filter_is_preserved_across_the_refresh(self):
        self.assertTrue(self.results["include_stale_forwarded"])

    def test_stale_only_filter_is_preserved_across_pages_and_review(self):
        self.assertTrue(self.results["selection_cleared"])
        self.assertTrue(self.results["stale_only_forwarded"])
        self.assertEqual(103, self.results["filtered_page_items"])
        self.assertTrue(self.results["filtered_empty"])
        self.assertTrue(self.results["reviewed_selection_cleared"])

    def test_scroll_position_is_restored_after_refresh(self):
        self.assertEqual(842, self.results["scroll_restored"])

    def test_reconfirm_uses_the_shared_range_preserving_refresh(self):
        self.assertTrue(self.results["reconfirm_refreshed"])
        self.assertEqual("Reconfirmed.", self.results["reconfirm_feedback"])

    def test_bulk_reconfirm_sends_json_with_selected_ids_and_revisions(self):
        self.assertTrue(self.results["no_request_after_cancel"])
        self.assertEqual(
            {
                "path": "/api/personal-context/bulk-review",
                "method": "POST",
                "content_type": "application/json",
                "body": {
                    "ids": ["item0", "item1"],
                    "action": "reconfirm",
                    "expected_source_revision": "before-review",
                },
            },
            self.results["bulk_reconfirm_request"],
        )
        self.assertTrue(self.results["bulk_reconfirm_refreshed"])
        self.assertEqual(["item1"], self.results["remaining_selection"])

    def test_bulk_expire_sends_json_with_selected_ids_and_date(self):
        request = self.results["bulk_expire_request"]
        self.assertEqual("application/json", request["content_type"])
        self.assertEqual(
            {
                "ids": ["item1"],
                "action": "expire",
                "valid_to": "2026-12-05",
                "expected_source_revision": "rev-10",
            },
            request["body"],
        )

    def test_single_review_actions_send_json_with_current_revision(self):
        requests = self.results["single_review_requests"]
        self.assertEqual(
            ["reconfirm", "expire", "change", "correct"],
            [request["path"].rsplit("/", 1)[1] for request in requests],
        )
        for request in requests:
            with self.subTest(path=request["path"]):
                self.assertEqual("application/json", request["content_type"])
                self.assertEqual("rev-10", request["body"]["expected_source_revision"])

    def test_expire_calls_the_expire_route_and_reports_feedback(self):
        self.assertTrue(self.results["expire_called_expire_route"])
        self.assertEqual("No longer valid.", self.results["expire_feedback"])


if __name__ == "__main__":
    unittest.main()
