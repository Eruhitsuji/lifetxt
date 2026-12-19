# ICS feed plan

The private planner validates feed declarations and returns service and timer previews with distinct output and cache paths. It only accepts environment variable names, never URL values. It does not invoke systemd or fetch feeds.

The existing sync command is not yet connected to the feed identity and timezone adapter. Plans are not applicable until that integration and the operations review are complete. Soft deletion is disabled.
