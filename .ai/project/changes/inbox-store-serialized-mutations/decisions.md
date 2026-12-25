# Decisions

- Reuse the existing mutation lock/CAS; do not add a second lock framework.
- Keep proposal-v1 and legacy wrappers; do not auto-repair a corrupt store.
- Treat a preexisting malformed store as a mutation failure, not an empty list.
- Separate cross-file acceptance recovery and identity/authorization contracts.
- Owner requested next implementation; independent review and merge authority remain pending.
