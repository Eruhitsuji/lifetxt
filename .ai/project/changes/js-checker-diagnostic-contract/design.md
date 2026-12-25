# JavaScript checker diagnostic codes and categories

The parser keeps its existing symbolic rule keys because browser messages and
rule-specific context use them. `diagnostic-map.json` is the shared contract
from those keys to Python Core code and category. Node CLI and browser display
Core's stable code while continuing to use the symbolic key for explanatory
text. The Python differential harness imports the same JSON table and calls
the exported `diagnosticContract()` helper against each parser diagnostic.

Column and span are not calculated in this change. The README records that
gap; it remains a follow-up under #2210. CLI filters, JSON/SARIF, and file I/O
parity are also separate slices.
