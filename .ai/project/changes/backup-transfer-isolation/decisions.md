# Decisions

Reuse the existing copy-only rclone adapter. Never include raw targets or tool output in returned results. Do not connect the session to scheduled backups or server-init until operational review. Remote verification and durable retries remain separate work. Revert this PR to remove the internal module.
