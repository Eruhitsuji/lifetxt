---
name: lifetxt-semantics
description: >-
  Interpret or choose lifetxt record types, statuses, times, and item relations.
  Use when translating user intent, deciding between scheduled work and a
  deadline, explaining recurrence or dependencies, or interpreting Personal Context.
---

# Interpret lifetxt records

1. Choose the type from the user's intent. Use `T` for actionable work,
   `E` for an occurrence, `D` for a cutoff recorded as its own item, `R` for
   an attention cue, `H` for repeated practice, `N` for an enduring note,
   `J` for a dated reflection, `S` for presence, and `M` for a message.
   Preserve the distinction between the type and the workflow marker.
2. Interpret `[ ]` as not completed, `[/]` as in progress, `[x]` as
   completed, `[-]` as canceled, `[>]` as deferred or moved, `[?]` as
   pending or uncertain, and `[N]` as note or journal status. Preserve
   uncertainty and avoid fabricating an ID, project, owner, or priority.
3. Use `do:` for intended execution, `due:` for the latest acceptable
   completion, and `done:` for actual completion. Use `on:` for a date-only
   occurrence, `at:` for a time or datetime, and `from:` plus `to:` for
   an interval. A time-only `at:` may have no date anchor. Resolve relative
   dates against the user's date and timezone and retain known offsets.
   Ask if a missing date or timezone would change the record materially.
4. Use `parent:` for hierarchy. `A depends_on:B` means A waits while B is
   open. `A blocks:B` means A is a blocker for B. Use `requires:B=done`
   when B specifically must reach `[x]`, and keep missing or ambiguous
   targets unresolved. Repeated `requires:` conditions are ANDed.
   Refer to stable IDs and do not add inverse assertions automatically.
5. Read explicit lifecycle directions as `current follows:previous`,
   `actual realizes:plan`, and `old replaced_by:new`. Dates alone do not
   establish a relationship or causality. For recurrence, preserve its
   author-supplied rule and date anchor. For Personal Context, distinguish
   a recorded claim, its validity period, and its review freshness.

## Example

```text
[ ] T "Send for review" id:send_review do:2030-01-08
[ ] T "Finish review" id:finish_review depends_on:send_review
[ ] T "Submit report" due:2030-01-10 requires:finish_review=done
```

The submission requires a completed review. Sending the report for review
or canceling the review does not satisfy that condition.

[Format 1.0 specification](https://github.com/Eruhitsuji/lifetxt/blob/main/docs/en/life_txt_format_spec.md) · [Authoring patterns](https://github.com/Eruhitsuji/lifetxt/blob/main/docs/en/ai-patterns.md) · [Personal Context toolkit](https://github.com/Eruhitsuji/lifetxt/blob/main/docs/en/personal-context-toolkit.md)
