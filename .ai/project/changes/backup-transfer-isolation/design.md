# Backup transfer coordination

The private transfer session validates the destination declaration, resolves targets only when explicitly constructed, and checks the local archive before transfer. Each destination records attempts, outcome and unverified remote integrity. A repeated run skips successful destinations.

The session checks the archive hash before and after transfers. A detected change invalidates prior success results. The check cannot prove remote integrity or eliminate races with concurrent writers. Keep the archive immutable during transfer. State is in memory only.
