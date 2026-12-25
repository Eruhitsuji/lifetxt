# Decisions

## Keep one cross-language mapping

Use a checked-in JSON table as canonical data for Python tests and generate a
browser-safe ESM module from it for Node and browsers. A unit test verifies the
generated module matches the JSON table, keeping category rules in one source.

## Preserve internal rule keys

Continue using symbolic JS keys for localized explanations and parser behavior;
show Core's numeric code at the public checker surfaces.

## Track location parity separately

This change does not infer columns from line-only parser diagnostics. The
README states the limitation, and the diagnostic-location work remains under
#2210.
