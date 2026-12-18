# Standalone browser origin protection

- Reject malformed or duplicate Host and unlisted configured hosts.
- Require same effective origin on unsafe standalone browser requests.
- Preserve originless clients and dedicated upload and collaboration checks.

Reuse the existing authorization and transport contracts. Opt-in host allowlist remains necessary for DNS rebinding protection.
