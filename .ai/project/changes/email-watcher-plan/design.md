# Email watcher plan

The private planner returns an unapplied systemd unit and state directory plan for an explicitly enabled single watcher. It validates paths, account names and poll intervals. The unit references an environment file without reading its contents.

The existing notifier may print notification content and addresses. The unit discards standard output and error, so operations must monitor service exit status and restart counts. A separate sanitized diagnostic procedure is needed.

The existing watcher saves state after delivery. A failure before state persistence can cause duplicate delivery on restart. No exactly-once guarantee is made.
