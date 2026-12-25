# Generic custom fields in the JavaScript checker

This is the first parity slice under #2210, tracked by task #2211. The
JavaScript parser remains the shared implementation for the Node CLI and the
official-site checker. Configuration enters through `parseCheckerConfig` or
the browser's existing settings path and is passed into that parser.

The implementation mirrors `lifetxt.custom_fields` and
`lifetxt.custom_field_primitives`: type registry, common metadata validation,
typed value normalization, and `CF001`–`CF008` diagnostics. Generic fields
apply only to matching `kinds` and `projects`; `record:ticket` remains owned by
the ticket registry. `W106` is suppressed only for a declared field that
applies to that item.

The Core comparison test runs both implementations against the same fixture
data and compares all diagnostic identity fields; for generic custom-field
diagnostics it also compares message, source, and hint. Browser coverage checks
the configured and undeclared-field cases. Broader diagnostic, filter, output,
and I/O parity remain separate tasks under #2210.
