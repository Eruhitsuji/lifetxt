# Design: Configurable lightweight display

## Resolution
- The server configuration namespace is web.display.
- Defaults preserve current behavior: elements are title/clock/date/next_event/statuses/tasks/updated, refresh_seconds=300, task_limit=5, horizon_days=7, scroll_mode=auto.
- URL options override only values explicitly present in the current request. The accepted names are show, title, refresh, limit, horizon, and scroll; language and area/saved_view continue to work as before.
- show is a comma-separated allowlist. It replaces the configured element list, including an empty value meaning no listed elements.
- Ranges are refresh 30..86400 seconds, limit 1..8, horizon 1..14 days, title at most 80 characters, and scroll auto|fit.

## Page and API
- /display resolves and validates config plus URL options, then embeds compact JSON settings in an application/json script element. Less-than signs are escaped before insertion; rendered titles continue through textContent.
- The page toggles existing semantic elements with the hidden property, uses the configured refresh interval, and forwards limit/horizon alongside area/saved_view.
- The snapshot API uses configured limit/horizon if direct callers omit those query parameters. Existing API bounds, authentication, scope and no-store response behavior remain unchanged.
- Fit mode disables document scrolling and uses a compact flex/grid layout with clipped/ellipsized content. It does not change the snapshot or remove items from its API response; operators choose a smaller task limit or fewer visible sections when the screen is too small.

## Security and compatibility
- No user-provided markup, CSS, script, auth material, or write operation is introduced.
- Bad request values fail closed with a generic 400 response. Config validation reports invalid web.display settings.
- Existing defaults keep the page's current appearance and five-minute poll interval. All new URL parameters are additive and do not persist.
