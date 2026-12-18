# Backup plan validation

The proposed remotes array contains a unique lowercase name, rclone backend and unique environment variable name per entry. The legacy remote form remains accepted. A non-null legacy remote cannot coexist with remotes.

The preview validates shape only. It does not resolve environment values, invoke rclone or change the server-init configuration.
