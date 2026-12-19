# Feed item conversion

Convert supplied calendar text using the existing property and event conversion helpers. Hash each UID within the feed name namespace. Convert supported times to the explicitly selected timezone, rejecting ambiguous or nonexistent wall times.

Recurrence exceptions, cross-zone recurrence, unsupported durations and sub-minute event times are rejected. The resulting naive wall times must match the consumer timezone. Embedded custom timezone definitions are not interpreted.
