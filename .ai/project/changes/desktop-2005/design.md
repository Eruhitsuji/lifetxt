# Desktop integration

The native settings page is packaged with Tauri and is the only WebView with
settings IPC. An external server uses the remote window and the existing Web
session. Startup honors an explicit CLI URL first, then the saved profile,
then the local companion.

The launched backend hashes a per-process nonce in its health response. Only a
matching companion gains Desk persistence and native polling. The Desktop
application hashes absolute workspace source paths, write target, configuration
path, and user to select a preference file. Each snapshot stores the
allow-listed Desk design keys in a bounded JSON value. Browser Desk continues
to use the existing design schema, imports, and browser storage.

The companion polls its existing notification API and shares occurrence
deduplication with automatic delivery from the Web UI. The app sends generic
banners and does not grant remote pages native access. Tray behavior is opt-in
and explicit quit stops the companion.

Update discovery compares stable public release numbers and opens the fixed
project release page. Credentials, application signing, and publication remain
within the release process.
