---
name: lifetxt-review
description: >-
  Produce evidence-based daily, weekly, or project reviews from lifetxt tasks,
  events, habits, decisions, and time logs. Use for retrospectives, statistics,
  historical reconstruction, or identifying open questions.
---

# Review lifetxt activity and evidence

1. Identify the workspace or excerpt, date window, timezone and subject.
   Clarify whether the user wants completed activity, present attention
   items, or evidence that was available at a historical cutoff. For
   reproducible reviews, use explicit bounds.
2. Use `review` for dated completions and time, `stats` for aggregate
   counts and trends, and `agenda` for scheduled or upcoming records.
   With MCP, check for `get_review`, `get_stats` and `get_agenda` in the
   advertised schema. With pasted records, count only facts visible in
   the excerpt and say if coverage is partial.
3. Keep `done:` and recorded work sessions separate from `do:`, `due:`,
   recurrence previews and intentions. Use `decision-review` when
   reviewing explicit links from actual outcomes to recorded decisions.
   For historical questions, use `context history --as-of` or the MCP
   `get_semantic_as_of` tool with an explicit offset-aware cutoff. Preserve
   partial and unavailable states. Never substitute present fields for
   missing historical evidence or infer causality from nearby dates.
4. Report the window, source coverage and material limitations. Separate
   measured observations, possible interpretations and proposed follow-ups.
   Distinguish no records from a measured zero, and mention the sample size
   when interpreting a rate or trend. Cite only authorized, relevant record
   IDs or aggregates.
5. Keep review output read-only. Suggest updates as drafts. In Personal
   Context, distinguish a fact due for review from a fact the user has
   actually confirmed or corrected. An explicit `review:never` suppresses
   periodic review and leaves validity and supersession rules in effect.

## Examples

```sh
python -m lifetxt review life.txt --from 2030-01-07 --to 2030-01-13 --format json
python -m lifetxt context history personal.life.txt --as-of 2030-01-13T23:59:59+09:00 --format json
```

[CLI reference](https://github.com/Eruhitsuji/lifetxt/blob/main/docs/en/cli.md) · [Temporal review reads](https://github.com/Eruhitsuji/lifetxt/blob/main/docs/en/temporal-review-reads.md) · [MCP semantic as-of](https://github.com/Eruhitsuji/lifetxt/blob/main/docs/en/mcp-semantic-as-of.md)
