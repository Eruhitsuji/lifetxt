# Decisions

- Extend `cap-web-desk` and keep the display API independent from its initial browser consumer.
- Keep the initial view read-only: next event, current statuses and a bounded next-action list.
- Use a revision of the visible projection so a client can skip re-rendering; do not represent it as a source-file hash or claim it avoids server work.
- Serve a single self-contained page with inline styles and script to avoid loading the full Desk bundle or additional assets.
- Keep the default data refresh at five minutes and let the display clock progress locally.
- Preserve existing authentication middleware and read-scope semantics. No token is accepted from a URL or embedded in the page.
- Do not claim Raspberry Pi Zero 2 W browser compatibility; a native/non-browser client is follow-up work if desired.
- Assurance is High because this adds a public API and targets constrained-device performance. Independent implementation/security and integration review remain required.
