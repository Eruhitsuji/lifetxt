# Decisions

- Keep the current explicit close dialog. Its Keep in tray action is offered
  only when the setting and live tray availability allow it.
- Preflight remote server profiles for every path that opens a remote window;
  map network and response failures to a localized generic error.
- Build the health endpoint relative to the normalized deployment base so
  reverse-proxy prefixes are retained.
- Exclude always-on-top after the owner confirmed the setting can disable it.
