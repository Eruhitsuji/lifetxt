# Backup copy verification

The private checker validates the local archive, checks the remote object with rclone stat, and copies it into a private temporary directory. It verifies the downloaded archive and compares SHA-256 with the local archive. A changed source invalidates the check.

The result describes only the bytes retrieved at the time of verification. It does not establish retention, encryption, or a successful restore on another host. The checker is not connected to scheduled backups.
