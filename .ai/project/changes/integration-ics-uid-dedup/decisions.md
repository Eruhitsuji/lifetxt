# Decisions

- Use established ICS source/uid semantics; no new schema or dependency.
- Scope UID identity to the current profile generation and resolved workspace.
- Reuse exact unchanged proposal; refuse changed event instead of creating a duplicate.
- Keep change and deletion handling in the existing sync-ics flow.
- Required CI and independent High-assurance review remain pending.
