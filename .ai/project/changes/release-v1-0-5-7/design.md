# Release preparation

Keep the maintainer-selected public identity `1.0.5.7`. Update Python distribution metadata, the runtime constant and its existing import assertion. Update the Mini manifest and lock entry to the established SemVer representation `1.0.5+7`. Desktop obtains its version from the release packaging process. Editor has independent release metadata.

Review the metadata together and keep release notes aligned with merged work since v1.0.5.6. Verify tag parity, a clean wheel install and the strict release policy. After human review and merge, use the exact merge SHA with successful main CI in the 14-target preflight. The Release workflow prepares a plan from that verified bundle, which the Release Authority approves for that specific run. Record distribution receipts and external/GUI acceptance separately in #2262.

Revert the preparation PR if needed before publication. For partial publication, preserve remote tags and bytes and follow the documented immutable retry rules.
