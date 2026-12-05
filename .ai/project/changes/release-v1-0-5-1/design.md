# Release preparation

Keep the canonical public identity `1.0.5.1` selected by the maintainer. Update Python distribution metadata, the runtime constant and its existing import assertion. Update the Mini manifest and lock entry to the existing SemVer representation `1.0.5+1`. Desktop obtains its version from the release packaging process. Editor has its own release metadata.

Review the metadata together, read release notes against the merged work, and verify tag parity, a clean wheel install and the release policy. After human review and merge, use the exact merge SHA with successful main CI in the 14-target preflight. The Release workflow prepares a plan from the verified bundle, which the Release Authority approves for that particular run. Check the resulting distribution receipts and record external and GUI acceptance separately in #1952.

Revert the preparation PR if necessary before publication. For partial publication, preserve remote tags and bytes and apply the documented immutable retry rules.
