# Decisions

- Keep diagnostic-map.json canonical and verify the browser-safe module against
  it in the Node unit suite.
- Remove Node-only parser byte, file-count and diagnostic-count caps. Keep the
  browser picker limits and Web Crypto limits documented independently.
- Accept stdin through - or when no input paths are given, following Core.
- Record representative renderer parity and known diagnostic wording gaps
  explicitly; do not claim complete message parity without fixture evidence.
- #2216 has merged, satisfying #2220's separate CI dependency.
