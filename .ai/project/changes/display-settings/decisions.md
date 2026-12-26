# Decisions

- Extend cap-web-desk and add req-web-display-settings-v1 rather than creating a parallel display capability.
- Use a config allowlist named elements and URL override named show; the latter is concise for kiosk URLs.
- Keep defaults compatible with the merged display page; URL overrides remain request-only.
- Provide scroll_mode auto|fit rather than silently disabling scrolling. Fit mode is explicit because clipping is observable and operators may need to reduce sections/tasks.
- Keep API content bounds at 1..8 tasks and 1..14 days; cap refresh to 30..86400 seconds to avoid aggressive always-on polling.
- No runtime dependency, schema migration, per-browser persistence, or /display editor.
