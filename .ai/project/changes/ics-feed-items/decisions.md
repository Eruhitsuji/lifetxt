# Decisions

Use the system IANA timezone database. Do not fetch URLs, write files or change the existing sync command. Reject unsupported input rather than silently approximating it.

Merge #2109 first. Revert this PR to remove the internal converter.
