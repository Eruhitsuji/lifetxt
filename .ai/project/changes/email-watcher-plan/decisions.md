# Decisions

Use systemd StateDirectory with mode 0700 and a dedicated state file. Do not overwrite existing units or enable any service. Ownership, environment file permissions, recipient configuration and input access require operator review.

The planner is not connected to server-init. Real SMTP testing and deployment require explicit approval. Revert the PR to remove the internal planner.
