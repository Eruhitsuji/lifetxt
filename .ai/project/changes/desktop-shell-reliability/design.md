# Design

## Summary

Retain the existing explicit close-confirmation flow and make the available
choices understandable at a glance. Keep-in-tray availability remains derived
from the close intent, the saved preference, and the live tray availability.
The bundled dialog will explain the actions, use a clearer visual hierarchy,
and keep its controls accessible in both supported languages and system themes.

For remote profiles, derive `api/health` from the existing deployment-prefix
base URL, then use the same bounded JSON request helper already used by Desktop.
Only a JSON body with `ok: true` proves a lifetxt server. The check runs before
opening the remote WebView for manual connect, reconnect, and saved startup
profiles. Errors are mapped to a short localized message so URLs, query values,
and network internals are not exposed.

## Interfaces and Contracts

- MODIFIED: Desktop connection flow now performs a preflight health check.
- MODIFIED: Health endpoint construction preserves reverse-proxy path prefixes.
- MODIFIED: Close confirmation copy/layout describes the choices and eligibility.
- UNCHANGED: lifetxt `/api/health` contract, selected-origin navigation guard,
  user-selected HTTP(S) support, and explicit close choices.

## Alternatives

- Saving a profile without checking it and checking only when the user presses a
  separate button was the existing behavior; it allows ordinary Connect and
  startup to treat an arbitrary URL as lifetxt, so it does not meet the
  requirement.
- Replacing the dialog with automatic hide-to-tray would remove the existing
  direct Quit/Cancel choice on window close. Keep the explicit dialog and polish
  it instead.

## Risks

- Startup may wait for the bounded health request when a saved server is
  unreachable. Use the existing 8-second request timeout and fail closed.
- A remote server may require authentication for health checks. Such servers
  must return the existing Desktop-compatible health response; no login or
  credential changes are made here.

## Operations Impact

No server operations or deployment changes. Validate with focused Rust tests
and the Desktop CI path. Manual native window/tray checks remain platform
dependent.

## Compatibility Impact

No changes to saved profile format, public API, CLI URL syntax, or lifetxt
server behavior. URLs with a deployment prefix continue to resolve within that
prefix.
