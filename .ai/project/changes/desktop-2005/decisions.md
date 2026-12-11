# Decisions

- Keep existing preference files for the local startup page, always-on-top,
  and automatic alerts. Store native options and profiles under the existing
  app configuration directory.
- Integrate the five task contracts in one PR because they share the settings
  page, window lifecycle, and native permissions. Each task keeps its own
  acceptance criteria and traceability entry.
- Use the official Tauri autostart plugin and native tray support. Disable the
  tray option on Linux when the indicator library or session bus is absent.
- Use the existing installer and release preflight. Automatic installation of
  signed updates requires the distribution signing design and credentials.
- Revert the integration PR to roll back. Existing Desktop versions ignore
  the additional preference files.
