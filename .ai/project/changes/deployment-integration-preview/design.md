# Deployment integration previews

The CLI composes existing planners only on explicit request. It returns
redacted summaries and never applies a plan. Connection assessment remains
static and cannot authorize public exposure.

The internal backup runner records redacted results in a private directory.
Existing evidence blocks replay pending human reconciliation. The optional
restore check uses a temporary directory and verifies restored file hashes.
The internal ICS adapter accepts complete fetched text and preserves missing
events. No production scheduler or authoritative file writer is connected.
