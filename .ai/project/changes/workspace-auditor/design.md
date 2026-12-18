# Independent workspace membership audit

- Require workspace auditor membership and read scope.
- Return only bounded, sanitized membership events for that workspace.
- Deny workspace data and membership changes to auditors.

Reuse the existing authorization and transport contracts. Existing audit logging is best effort and may rotate. Server administrators retain access to logs.
