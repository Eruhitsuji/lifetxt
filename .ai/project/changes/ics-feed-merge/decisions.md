# Decisions

Keep this operation pure and preserve existing content outside updated records. Do not infer that a missing event was deleted at its source. Soft deletion requires a separate completeness and ownership policy.

Merge #2109 and #2110 first. Revert this PR to remove the helper.
