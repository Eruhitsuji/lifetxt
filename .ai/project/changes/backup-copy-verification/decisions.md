# Decisions

Use the existing rclone adapter without exposing command output. Check file type and size before copying, bound the transfer, and clean up staging on exit. No remote deletion or restore is performed.

Merge #2102 before this change. Revert this PR to remove the checker. Live service tests and deployment integration require separate owner approval.
