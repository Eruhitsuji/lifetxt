# Decisions

Production service integration and real external service tests remain subject
to Security and Operations approval. Revert the PR to remove the new interfaces.
An interrupted backup run requires manual reconciliation before retrying.
No cross-process retry skipping or soft deletion is enabled.
