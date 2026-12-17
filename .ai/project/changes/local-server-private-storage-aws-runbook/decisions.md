# Decisions

- Refuse an unsuitable directory and show its path and the permission change
  the operator can review. Automatically changing permissions could disrupt an
  intentional sharing arrangement.
- Use AWS Session Manager for the initial personal-server procedure. A
  separate HTTPS reverse proxy with authentication is needed for direct browser
  access from devices without a tunnel.
- Keep the setup compatible with existing helper-generated workspaces and user
  units. The Unix permission check does not provide storage encryption.
- Revert the PR to roll back the helper. No data or permission migration is
  performed by the change.
