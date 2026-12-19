# Email watcher integration

Reuse the offline watcher planner for the systemd unit. Require a private
environment file before applying. The service stores seen IDs in a private
systemd state directory. The update coordinator includes the enabled unit.
