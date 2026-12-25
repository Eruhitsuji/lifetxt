# JavaScript checker diagnostic codes and categories

The parser keeps its existing symbolic rule keys because browser messages and
rule-specific context use them. `diagnostic-map.json` is the canonical contract
from those keys to Python Core code and category. A browser-safe ESM module is
generated from that JSON and imported by the parser; the unit suite verifies
that both forms match. The Python differential harness reads the JSON and
calls `diagnosticContract()` against each parser diagnostic.

Column and span are not calculated in this change. The README records that
gap; it remains a follow-up under #2210. CLI filters, JSON/SARIF, and file I/O
parity are also separate slices.
