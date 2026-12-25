# Decisions

- Reuse the existing item model, conversion registry, validator, native serialiser and ICS snapshot validation.
- Use a fixed local adapter registry; no arbitrary plugin import.
- Treat all local payloads as sensitive; no default candidate disclosure, no health values.
- No auto-write or remote connection in this slice; explicit future Owner/security review for the remaining high-risk gates in #2190.
- Owner requested implementation following the proposal; final High assurance acceptance and merge remain human decisions.
