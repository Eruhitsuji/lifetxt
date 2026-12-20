# Decisions

- Keep verification of the distributed installers and bundled Core.
- Tauri restores the main executable after bundling, so its final intermediate state is excluded from signature verification.
- Retain all existing signer, byte and provenance checks.
- Run the full non-public preflight after merge before requesting release approval.
