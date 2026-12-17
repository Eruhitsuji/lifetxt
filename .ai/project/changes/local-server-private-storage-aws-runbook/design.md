# Local storage and AWS deployment

The helper checks the actual directory owner and mode without following a
symbolic link at the managed directory entry. The workspace and backup root
require owner-only permissions. The parent used for the operation lock and
the runtime directory may be readable by others for compatibility with the
previous runtime installation, but may only be writable by their owner.
At setup, the directory check happens before dependency installation. At
backup, it happens before a running service is paused. The helper keeps
existing directory metadata untouched.

The EC2 procedure runs the same loopback system service used by the Ubuntu
reference deployment. The data volume is separate from the app, and the
service requires the data volume to be mounted before startup. Session
Manager replaces inbound admin ports in the personal-server baseline.
