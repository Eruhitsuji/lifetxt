# Decisions

## Keep one cross-language mapping

Use a checked-in JSON table so Node, browsers, and Python tests consume the
same code/category data. Avoid copying category rules into each surface.

## Preserve internal rule keys

Continue using symbolic JS keys for localized explanations and parser behavior;
show Core's numeric code at the public checker surfaces.

## Track location parity separately

This change does not infer columns from line-only parser diagnostics. The
README states the limitation, and the diagnostic-location work remains under
#2210.
