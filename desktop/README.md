# lifetxt Desktop (Tauri companion shell)

A native desktop window wrapping lifetxt's existing Web UI. It is a
**companion-process** shell: it spawns `lifetxt serve` as a child process
on a freshly reserved local port and points a native window at it. It adds
no life.txt logic of its own -- see `.kiro/specs/desktop-app-companion-shell/`
for the original (#233) requirements and design.

**Standalone installers bundle a real lifetxt runtime** (#574): the same
PyInstaller artifact `standalone-binaries.yml` builds for #570 is packaged
directly into the installer under `resources/bin/`, so an installed lifetxt
Desktop needs no separate Python/lifetxt install. A source build via
`cargo build`/`cargo run` (below) still needs an existing `lifetxt` on
PATH, since it has nothing bundled -- see
[Build and run (source, no bundling)](#build-and-run-source-no-bundling)
vs. [Build a real installer](#build-a-real-installer-bundled-runtime).

Backend resolution order: a bundled runtime under this app's own resource
directory first, falling back to `lifetxt`, `python -m lifetxt`,
`python3 -m lifetxt`, `py -m lifetxt` on PATH -- so a source build behaves
exactly as it did before #574.

## Why Tauri, not Electron

Tauri uses the OS's native webview instead of bundling a full Chromium +
Node runtime, producing much smaller binaries -- a better fit for this
project's dependency-light design principle (see `.ai/project/RULES.md`).

## Prerequisites

- Rust (`rustc`/`cargo`). On Windows without Microsoft's MSVC Build Tools
  installed, use the GNU toolchain instead, since it can link with an
  existing MinGW-w64 `gcc` (for example from MSYS2) rather than requiring a
  multi-gigabyte Visual Studio install:

  ```sh
  rustup toolchain install stable-x86_64-pc-windows-gnu
  rustup default stable-x86_64-pc-windows-gnu
  ```

- On Windows, the Microsoft Edge WebView2 Runtime (pre-installed on
  Windows 10 22H2+ and Windows 11; Tauri's own installer bundles it for
  older systems).
- No `npm install` is required. The bundled loading and settings pages are static assets in
  `src-tauri/dist/`. There is no JS build step.
- For a real installer build only: `lifetxt[web,tui]` and `pyinstaller`
  installed (to build the bundled runtime) and `tauri-cli`
  (`cargo install tauri-cli --version "^2" --locked`).

## Build and run (source, no bundling)

```sh
cd desktop/src-tauri
cargo build            # or `cargo build --release`
cargo run               # or run the built target/debug/lifetxt_desktop(.exe) directly
```

With nothing in `resources/bin/`, this falls straight through to
PATH-based discovery, matching this crate's original (#233) behavior --
an existing `lifetxt` install reachable from a terminal
(`lifetxt --version`) is required.

## Build a real installer (bundled runtime)

```sh
# From the repository root:
python -m pip install ".[web,tui]" pyinstaller
python packaging/tauri-desktop/prepare_bundled_runtime.py
python scripts/set_tauri_desktop_version.py --version 1.0.0   # ties the installer's own version to a release

cargo install tauri-cli --version "^2" --locked
cd desktop/src-tauri
cargo tauri build
```

Installers land under `desktop/src-tauri/target/release/bundle/` (MSI/NSIS
on Windows, dmg/app on macOS, deb/AppImage on Linux, per Tauri's own
per-platform bundle target selection). `.github/workflows/desktop-installers.yml`
runs this same sequence natively per platform on every tagged release.

## Connect to an existing lifetxt server

Pass the address you normally open in your browser. The desktop app loads
the server's Web UI directly, using the server's existing login and
permissions. Use an address reachable from your desktop over your LAN or
VPN. For example:

```powershell
# In PowerShell, from the directory containing the installed executable:
.\lifetxt_desktop.exe --server-url http://192.168.1.20:8765/
```

For a Windows shortcut, append `--server-url http://192.168.1.20:8765/`
after the quoted executable path in **Target**. For a source build, pass
the same option after `cargo run --`.

HTTP and HTTPS are supported. Use HTTPS when it is available for your
server, and sign in through the Web UI. The remote window does not expose
native WebView permissions. Closing the app leaves the remote server
running. In **Desktop → Settings → Connections**, save a name and an HTTP or
HTTPS URL for each server. Select a profile and use **Connect** or **Check
server**, or set it under **Use at startup**. Connect, Reconnect, startup
profiles, and `--server-url` first verify that the address responds to
lifetxt's `/api/health` with `ok: true`; this check preserves a deployment
prefix such as `/life/`. A failed check leaves the remote window unopened.
**Use local workspace** starts or shows the local companion. Sign-in remains
in the server's Web UI.

### Connection policy and verification (#2062)

| Connection | Behavior |
| --- | --- |
| Local companion | Spawned on `127.0.0.1` with a reserved port; plain HTTP on loopback only. |
| Saved or `--server-url` profile, HTTPS | Normal path. The certificate must be trusted by the OS WebView; an invalid certificate is rejected by the WebView and is not bypassed. |
| Saved or `--server-url` profile, HTTP | Accepted for existing LAN/VPN profiles (compatibility). Traffic is not encrypted; use only on a trusted network. Userinfo (`user:pass@`) and non-HTTP(S) schemes are refused. |
| Notification polling | Uses the same origin and path prefix as the connected profile (`/api/notifications`, `/api/config`), separate from page browsing. |

The URL parsing, profile and notification-URL rules are covered by Rust unit
tests (`server_url.rs`, `connections.rs`). Per-OS WebView checks of invalid
certificates and HTTP warnings are manual and unverified here; changing the HTTP
policy (for example a warning banner or refusal) needs a separately approved
migration plan.

## Desktop window settings

Use the native **Desktop** menu. It appears in the system menu bar on
macOS and inside the app window on Windows and Linux.

Under **Desktop → Settings → Language**, choose the system language,
English, or Japanese. The selection applies to the native settings and
Desktop menu and is saved on this device.

On Windows, the NSIS installer, uninstaller, and bundled lifetxt executable
use the lifetxt icon. The application checks that its notification icon
is reachable before sending the window to the tray. On exit the Windows
job also stops descendants of the bundled local process.


- **Always on Top** pins or unpins the current window immediately. The app
  restores this preference on the next launch, including when you connect
  to an existing server.
- **Startup Page (Next Launch)** selects **Home**, **Desk**, **Planner**,
  or **Capture** for local and saved remote connections. Home is the default. When you
  pass `--server-url`, the supplied URL determines the initial page.

Use **Open Capture** in the tray or Desktop menu to restore the current
connection directly to the capture screen. Save entries using the existing
Capture interface.

**Desktop → Settings** also controls window placement, **Keep running in
the tray when the window closes**, and **Launch at login**. On Linux, tray
mode requires a desktop panel with StatusNotifierHost support. If the panel
is unavailable when you close the window, the tray choice is unavailable.
If the panel disappears while the window is hidden, the app shows the window
again. On Windows the app checks the notification icon's rectangle. Look in
the taskbar's hidden icons if it is not visible. Use **Check system tray** in
Settings to refresh availability after the desktop panel starts.
Use **Show lifetxt** to restore the window or **Quit lifetxt** to exit and
stop the local server.
When closing the main window, choose **Keep in tray**, **Quit completely**,
or **Cancel**. Keep in tray is offered when the setting is enabled and the
system tray is available. The close dialog explains which actions are
available and can be operated with the keyboard. The tray **Quit lifetxt**
action also asks for confirmation. A missing tray can cause the application
to exit after confirmation.

Use **Quick add** from the tray or Desktop menu for a separate Capture window.
**Kiosk display** opens a maximized Web Kiosk window for the
current connection. Close that window to leave Kiosk.
**Always on Top** controls window pinning and defaults to off. The display uses the
existing Web Kiosk refresh and filtering behavior.

**Reset window settings** restores Home, normal window layering, ordinary
close behavior, and the default window size and position. Login launch is
independent of the reset.

The app stores window and connection settings in the device's app
configuration directory. Local Desk stores its theme, active layout,
named layouts, startup layouts, and presentation settings by workspace.
The app restores them even when the local server port changes. Existing
Desk design JSON import and export can move a design between workspaces
or devices. Drafts and saved searches continue to use the Web UI's
existing storage.

## Local runtime behavior (both build modes)

The window shows a "Starting lifetxt…" placeholder, then navigates to the
real served Web UI once `GET /api/health` on the spawned server responds.
If no usable runtime is found (bundled or on PATH), or the server does not
become healthy within 15 seconds, the window shows a plain-language error
explaining what was tried instead of staying blank or frozen indefinitely.

Exiting the app terminates the spawned server. When tray mode is disabled,
closing the main window also exits;
no orphaned process or bound port is left behind. Normal exit waits for the companion process to stop. On Windows, the job
handle also limits the lifetime of the packaged process tree when the
Desktop process is forcibly ended. Other platforms rely on graceful exit.

## Desktop alerts

Open **Desktop → Notification settings…** or the same item in the system
tray. Turn on **Enable automatic desktop notifications** and save. Use
**Send test** to check OS delivery and **Check notification API** to test the
active server connection. **Open notifications** opens that server's list.
Notification sound and quiet hours are device settings. Quiet hours use the
device clock, can cross midnight, and apply to automatic alerts only.

Desktop checks the active connection while Desk or Planner is open or the app
is in the tray. It supports the bundled backend and configured HTTP or HTTPS
servers, including deployments under a URL prefix. The server must enable Web
notifications and allow Desktop to read the notification API for its default
recipient. HTTPS requires a certificate trusted by the operating system.
Desktop uses its own HTTP client without sharing WebView sign-in cookies.
Servers that require an interactive sign-in for the API still require the
signed-in Web UI for automatic delivery. An older bundled backend without
Desktop instance proof also uses the Web UI for automatic delivery.

The OS banner carries a generic message. Where supported, activating a
remote banner opens that server's list if it is still the active connection.
Exiting Desktop stops checks. Linux requires a notification service.

On Windows, enable **Keep running in the tray when the window closes** in Desktop
Settings and close the main window to keep receiving alerts from the active
HTTPS connection. New automatic alerts add a dot to the lifetxt tray icon.
Right-click the icon and select **Open notifications** to open the server's
list and clear the dot. Items keep their read status until you change it in
the list. To review OS toasts, open Windows Notification Center with **Win+N**
on Windows 11 or **Win+A** on Windows 10. Windows controls whether lifetxt
banners and Notification Center history are visible.

## Check for an update

In **Desktop → Settings → Updates**, select **Check for updates** and
then **Open official downloads** for the installer listed for your OS.
Quit the app before running an installer. Use the same installation
channel and application identity when upgrading. Device settings live
outside the installation directory. The existing release preflight builds
and verifies the installer artifacts.

## Verification performed for the bundled-runtime path (#574)

On this project's own Windows sandbox: built the #570 standalone binary,
staged it at `resources/bin/lifetxt.exe`, confirmed (via the debug build's
resolved resource directory) that a source `cargo run` correctly finds
*nothing* there and falls through to PATH -- the pre-#574 behavior is
unchanged -- then copied the binary to that same resolved directory to
simulate what Tauri's bundler places in a real installed app, launched the
app, and confirmed via the real process tree that
`lifetxt_desktop.exe` spawned exactly
`...\resources\bin\lifetxt.exe serve --host 127.0.0.1 --port <port>` as its
child, not any PATH-based interpreter.

A real `cargo tauri build` producing an actual installer was **not**
completed in this sandbox: installing `tauri-cli` failed here on a
pre-existing, environment-specific toolchain conflict (this sandbox has
multiple competing `gcc`/`dlltool` installs -- FPC, MSYS2, Anaconda -- and
`ring`/`parking_lot_core`'s build scripts picked up the wrong one; the
existing `cargo build`/`cargo run` path is unaffected since it does not
pull in those crates). This is recorded as an explicit, unverified gap
rather than claimed complete -- the GitHub Actions workflow runs on clean,
single-toolchain runners and is expected to be unaffected, but that has not
been confirmed by an actual CI run yet.

## What's out of scope here

Recorded as explicit follow-up candidates rather than gaps:

- Publicly trusted signing and macOS notarization remain unavailable. See the
  [Desktop self-signing guide](../docs/en/desktop-signing.md) for the CI
  configuration and remaining SmartScreen/Gatekeeper warnings.
- Automatic installation of verified updates.
- A first-run file picker / "create or open life.txt" UI in the Tauri
  shell itself -- the served Web UI already owns that flow; this shell
  does not duplicate it.
- Reducing the desktop installer's own version away from a 1:1 tie to the
  bundled lifetxt version (see `scripts/set_tauri_desktop_version.py`).

Remote WebView navigation is confined to the selected server origin. Select a
different saved profile explicitly to change servers. HTTPS certificate errors
must be resolved through the server certificate and OS trust store. HTTP profiles
remain available for compatibility and carry unencrypted traffic. Native
notification requests do not follow redirects. Test certificate rejection and
cross-origin navigation on Windows, macOS and Linux before release.
