# v1.0.5.3

## Highlights

- **Scheduled reports.** Set `email.layout` to `structured` to send searchable Markdown with the report name, reporting period and time zone. Add the Report v2 `planning` section to include upcoming events, scheduled tasks, overdue and upcoming deadlines, blocked work and next actions. Preview with `lifetxt report send <profile> --previous --dry-run`. [Report guide](reports.md), [#2018](https://github.com/Eruhitsuji/lifetxt/pull/2018), [#2021](https://github.com/Eruhitsuji/lifetxt/pull/2021)
- **Desktop.** Choose Japanese, English or the system language under **Desktop → Settings → Language**. **Desktop → Notifications** opens the list for the active connection. Windows uses lifetxt icons for the installer, uninstaller and bundled executable, checks for a usable tray icon before hiding the window and stops the bundled process tree on exit. [Desktop guide](../../desktop/README.md), [#2019](https://github.com/Eruhitsuji/lifetxt/pull/2019)
- **MCP.** Generated client configuration preserves the explicit write target when it differs from the input file. The connection guide documents read-only access to a private server over SSH. [AI integration guide](ai-integration.md), [#2026](https://github.com/Eruhitsuji/lifetxt/pull/2026)
- **Web UI and API.** Fixed a Windows attachment upload failure and added same-ID retry coverage. Revision discovery in `required` mode no longer sets the compatibility cookie. Writes covered by the revision contract still require the expected revision. The Planner CI test now waits for Chromium's DevTools page to be ready. [Revision API guide](public-surface-revisions.md), [#2022](https://github.com/Eruhitsuji/lifetxt/pull/2022), [#2024](https://github.com/Eruhitsuji/lifetxt/pull/2024), [#2029](https://github.com/Eruhitsuji/lifetxt/pull/2029)

## Upgrade and verification

Core reports `1.0.5.3`. Mini uses Cargo version `1.0.5+3`. Desktop applies the existing packaging version mapping, and Editor uses independent versioning. No life.txt format migration is required. Quit Desktop before updating with the same installation channel.

[Distribution guide](distribution.md) · [Release tracking issue #2030](https://github.com/Eruhitsuji/lifetxt/issues/2030) · [All changes since v1.0.5.2](https://github.com/Eruhitsuji/lifetxt/compare/v1.0.5.2...v1.0.5.3)
