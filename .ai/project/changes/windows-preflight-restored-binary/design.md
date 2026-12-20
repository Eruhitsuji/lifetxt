# Design

Tauri restores the unsigned main binary after each bundle. The intermediate binary is not distributed. Keep its existence check and verify the runtime and each installer with the existing signer and trust verifier.

Review implementation and integration behavior, including failure propagation and existing byte verification. Test restored intermediates, missing files, and failed signature verification. No signing secrets or trust settings change.

Rollback by reverting this change before publication.
