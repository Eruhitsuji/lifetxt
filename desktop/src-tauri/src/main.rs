// Companion-process desktop shell for lifetxt (issue #233 first slice,
// standalone bundling added in #574).
//
// This binary owns no life.txt logic of its own. It locates a lifetxt
// runtime -- preferring one bundled directly into this app's own resource
// directory (see #570's standalone binary and this crate's
// bundle.resources config) so a fresh install needs no separate Python/
// lifetxt setup, falling back to an already-installed `lifetxt` on PATH
// for developer/source builds that do not bundle one -- spawns
// `lifetxt serve` as a child process on a freshly reserved local port,
// waits for it to answer /api/health, then points the window at it.
// Explicit app exit stops the companion server. Closing can instead hide
// the window when the user enables tray mode.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod alerts;
mod connections;
mod desk_design;
mod desktop_menu;
mod desktop_windows;
mod language;
mod preferences;
mod server_url;
mod settings;
#[cfg(target_os = "linux")]
mod tray_host;
mod updates;
mod window_state;
#[cfg(windows)]
mod windows_shell;

use std::net::TcpListener;
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::{
    Mutex,
    atomic::{AtomicBool, Ordering},
};
use std::time::{Duration, Instant};

use sha2::{Digest, Sha256};
use tauri::webview::PageLoadEvent;
use tauri::{AppHandle, Manager, RunEvent, Url, WindowEvent};

use preferences::Preferences;

struct CompanionProcess {
    child: Child,
    #[cfg(windows)]
    job: windows_shell::CompanionJob,
}

fn spawn_companion(command: &mut Command) -> std::io::Result<CompanionProcess> {
    #[cfg(windows)]
    let job = windows_shell::CompanionJob::new()?;
    let process = CompanionProcess {
        child: command.spawn()?,
        #[cfg(windows)]
        job,
    };
    #[cfg(windows)]
    if let Err(error) = process.job.start(&process.child) {
        stop_child(process);
        return Err(error);
    }
    Ok(process)
}

#[derive(Default)]
struct ServerProcess {
    child: Option<CompanionProcess>,
    exiting: bool,
}

#[derive(Default)]
struct CompanionOrigin {
    url: Mutex<Option<Url>>,
    verified: AtomicBool,
    pending_path: Mutex<Option<&'static str>>,
}

impl CompanionOrigin {
    fn startup_path(&self, page: preferences::StartupPage) -> &'static str {
        self.pending_path
            .lock()
            .unwrap()
            .take()
            .unwrap_or(page.path())
    }
}

/// Candidates tried, in order, to locate an installed lifetxt. The first
/// whose `--version` invocation exits successfully wins (Requirement 1.1).
fn backend_candidates() -> Vec<Vec<&'static str>> {
    vec![
        vec!["lifetxt"],
        vec!["python", "-m", "lifetxt"],
        vec!["python3", "-m", "lifetxt"],
        vec!["py", "-m", "lifetxt"],
    ]
}

/// Resolve `program` against the `PATH` environment variable only --
/// deliberately narrower than `Command::new`'s own unqualified-name
/// lookup, which on Windows also searches the directory this app was
/// loaded from and the current working directory *before* PATH. Trusting
/// either of those for the actual `lifetxt serve` launch would let a
/// planted `python.exe`/`lifetxt.exe` sitting next to a portable build
/// (e.g. in a Downloads folder) execute silently in place of the real
/// interpreter. PATH itself is a trusted input, matching the treatment
/// of environment variables elsewhere in this project.
fn resolve_on_path(program: &str) -> Option<PathBuf> {
    let path_var = std::env::var_os("PATH")?;
    let extensions: Vec<String> = if cfg!(windows) {
        std::env::var("PATHEXT")
            .unwrap_or_else(|_| ".EXE;.CMD;.BAT;.COM".to_string())
            .split(';')
            .filter(|ext| !ext.is_empty())
            .map(|ext| ext.to_string())
            .collect()
    } else {
        Vec::new()
    };
    for dir in std::env::split_paths(&path_var) {
        let base = dir.join(program);
        if base.is_file() {
            return Some(base);
        }
        for ext in &extensions {
            let candidate = dir.join(format!("{program}{ext}"));
            if candidate.is_file() {
                return Some(candidate);
            }
        }
    }
    None
}

fn command_with_no_window(program: impl AsRef<std::ffi::OsStr>) -> Command {
    let command = Command::new(program);
    #[cfg(windows)]
    let command = {
        use std::os::windows::process::CommandExt;
        use windows_sys::Win32::System::Threading::{CREATE_NO_WINDOW, CREATE_SUSPENDED};
        let mut command = command;
        command.creation_flags(CREATE_NO_WINDOW | CREATE_SUSPENDED);
        command
    };
    command
}

/// The bundled standalone lifetxt binary this app's own installer packages
/// under `resources/bin/` (see tauri.conf.json's `bundle.resources` and
/// `packaging/tauri-desktop/prepare_bundled_runtime.py`), if present. A
/// source build run via `cargo build`/`cargo run` with nothing copied into
/// `resources/bin/` simply has no resource directory entry here and falls
/// through to the PATH-based candidates below, matching this crate's
/// pre-#574 developer workflow unchanged.
fn bundled_backend_path(app_handle: &tauri::AppHandle) -> Option<PathBuf> {
    let resource_dir = app_handle.path().resource_dir().ok()?;
    let binary_name = if cfg!(windows) {
        "lifetxt.exe"
    } else {
        "lifetxt"
    };
    let candidate = resource_dir.join("bin").join(binary_name);
    candidate.is_file().then_some(candidate)
}

/// Probe one resolved backend candidate the same way regardless of source
/// (bundled resource vs. PATH lookup): a `--version` invocation must exit
/// successfully before it is trusted.
fn probe_backend(program: &std::path::Path, args: &[&str]) -> bool {
    let mut cmd = command_with_no_window(program);
    cmd.args(args)
        .arg("--version")
        .stdout(Stdio::null())
        .stderr(Stdio::null());
    matches!(spawn_companion(&mut cmd).and_then(|mut process| process.child.wait()), Ok(status) if status.success())
}

fn find_backend(app_handle: &tauri::AppHandle) -> Option<Vec<String>> {
    if let Some(bundled) = bundled_backend_path(app_handle) {
        if probe_backend(&bundled, &[]) {
            return Some(vec![bundled.to_string_lossy().into_owned()]);
        }
        // A bundle that exists but fails to run (corrupted install, wrong
        // architecture) falls through to PATH discovery rather than
        // failing outright -- see show_error's bundled-aware message for
        // how this case is still surfaced to the user if PATH has nothing
        // usable either.
    }
    for candidate in backend_candidates() {
        let (program, args) = candidate.split_first().expect("candidate is non-empty");
        let Some(resolved) = resolve_on_path(program) else {
            continue;
        };
        if probe_backend(&resolved, args) {
            let mut resolved_candidate = vec![resolved.to_string_lossy().into_owned()];
            resolved_candidate.extend(args.iter().map(|s| s.to_string()));
            return Some(resolved_candidate);
        }
    }
    None
}

fn reserve_port() -> std::io::Result<u16> {
    let listener = TcpListener::bind("127.0.0.1:0")?;
    let port = listener.local_addr()?.port();
    drop(listener);
    Ok(port)
}

fn spawn_server(backend: &[String], port: u16, nonce: &str) -> std::io::Result<CompanionProcess> {
    let (program, prefix_args) = backend.split_first().expect("backend is non-empty");
    let mut cmd = command_with_no_window(program);
    cmd.args(prefix_args)
        .args(["serve", "--host", "127.0.0.1", "--port"])
        .arg(port.to_string())
        .env("LIFETXT_DESKTOP_INSTANCE", nonce)
        .stdout(Stdio::null())
        .stderr(Stdio::null());
    spawn_companion(&mut cmd)
}

fn wait_for_health(app: &AppHandle, origin: &Url, timeout: Duration) -> Option<serde_json::Value> {
    let url = origin.join("api/health").ok()?;
    let deadline = Instant::now() + timeout;
    while Instant::now() < deadline
        && !app
            .state::<alerts::DesktopAlerts>()
            .stopped
            .load(Ordering::Acquire)
    {
        if let Ok(health) = updates::json_response(url.as_str(), 1_048_576, 3) {
            if health["ok"] == true {
                return Some(health);
            }
        }
        std::thread::sleep(Duration::from_millis(200));
    }
    None
}

fn show_error(window: &tauri::WebviewWindow, message: &str) {
    let message = serde_json::to_string(message).expect("string serialization");
    let script = format!("document.body.textContent = {message};");
    let _ = window.eval(&script);
}

fn show_launch_error(app: &tauri::AppHandle, message: &'static str) -> tauri::Result<()> {
    let mut config = app.config().app.windows[0].clone();
    config.label = "launch-error".into();
    tauri::WebviewWindowBuilder::from_config(app, &config)?
        .on_page_load(move |window, payload| {
            if payload.event() == PageLoadEvent::Finished {
                show_error(&window, message);
            }
        })
        .build()?;
    Ok(())
}

fn stop_child(mut process: CompanionProcess) {
    #[cfg(windows)]
    drop(process.job);
    let _ = process.child.kill();
    let _ = process.child.wait();
}

fn kill_server(app: &AppHandle, exiting: bool) {
    let state = app.state::<Mutex<ServerProcess>>();
    let child = {
        let mut state = state.lock().unwrap();
        state.exiting |= exiting;
        state.child.take()
    };
    if let Some(child) = child {
        stop_child(child);
    }
}

pub fn open_local(app: &AppHandle) -> tauri::Result<()> {
    let preferences = app.state::<Preferences>();
    let window = if let Some(window) = app.get_webview_window("main") {
        window
    } else {
        let port = reserve_port()?;
        let origin: Url = format!("http://127.0.0.1:{port}/")
            .parse()
            .expect("valid companion URL");
        let script = include_str!("alerts-init.js")
            .replace("__LIFETXT_ORIGIN__", &origin.origin().ascii_serialization());
        let window = tauri::WebviewWindowBuilder::from_config(app, &app.config().app.windows[0])?
            .initialization_script(script)
            .always_on_top(preferences.always_on_top())
            .visible(false)
            .build()?;
        window_state::restore(&window, &preferences);
        let page = preferences.startup_page();
        let handle = app.clone();
        let local_window = window.clone();
        std::thread::spawn(move || {
            start_companion(handle, local_window, origin, port, page);
        });
        window
    };
    window.show()?;
    let _ = window.unminimize();
    connections::set_active_remote(app, None);
    if let Some(remote) = app.get_webview_window("remote") {
        let _ = remote.hide();
    }
    let _ = window.set_focus();
    Ok(())
}

fn start_companion(
    app: AppHandle,
    window: tauri::WebviewWindow,
    origin: Url,
    port: u16,
    page: preferences::StartupPage,
) {
    let Some(backend) = find_backend(&app) else {
        show_error(
            &window,
            "Could not find a usable lifetxt runtime. Reinstall the standalone app, or install lifetxt and confirm that lifetxt --version works from a terminal.",
        );
        return;
    };
    let nonce = uuid::Uuid::new_v4().to_string();
    let child = match spawn_server(&backend, port, &nonce) {
        Ok(child) => child,
        Err(error) => {
            show_error(&window, &format!("Could not start lifetxt serve: {error}"));
            return;
        }
    };

    {
        let state = app.state::<Mutex<ServerProcess>>();
        let mut state = state.lock().unwrap();
        if state.exiting {
            stop_child(child);
            return;
        }
        state.child = Some(child);
    }

    let Some(health) = wait_for_health(&app, &origin, Duration::from_secs(15)) else {
        show_error(
            &window,
            "lifetxt serve did not become ready. Try running lifetxt serve from a terminal to check the error.",
        );
        kill_server(&app, false);
        return;
    };

    let proof = format!("{:x}", Sha256::digest(nonce.as_bytes()));
    let verified = health["desktop_instance"].as_str() == Some(&proof);
    if health.get("desktop_instance").is_some() && !verified {
        show_error(
            &window,
            "The local lifetxt server identity changed. Restart the desktop app.",
        );
        kill_server(&app, false);
        return;
    }

    if let Err(error) =
        alerts::grant_webview_access(&app, &origin.origin().ascii_serialization(), verified)
    {
        show_error(
            &window,
            &format!("Could not initialize desktop integration: {error}"),
        );
        kill_server(&app, false);
        return;
    }

    if verified {
        *app.state::<desk_design::DeskDesign>().0.lock().unwrap() = std::env::current_dir()
            .ok()
            .and_then(|directory| desk_design::workspace_file(&health, &directory));
    }
    let companion = app.state::<CompanionOrigin>();
    let mut current_origin = companion.url.lock().unwrap();
    *current_origin = Some(origin.clone());
    companion.verified.store(verified, Ordering::Release);
    // Serialize startup navigation with menu requests so the last request wins.
    let path = companion.startup_path(page);
    let url = origin.join(path).expect("valid local startup page");
    let _ = window.navigate(url);
    drop(current_origin);
}

pub fn show_notifications(app: &AppHandle) {
    let active = app
        .state::<connections::ActiveRemote>()
        .0
        .lock()
        .unwrap()
        .clone();
    if let Some(server) = active {
        if let Some(window) = app.get_webview_window("remote") {
            if window
                .navigate(connections::notification_url(&server))
                .is_ok()
            {
                desktop_menu::show_main(app);
                #[cfg(windows)]
                desktop_menu::set_notification_badge(app, false);
            }
        }
        return;
    }
    show_local_notifications(app);
}

fn open_local_path(app: &AppHandle, path: &'static str) {
    let companion = app.state::<CompanionOrigin>();
    {
        let origin = companion.url.lock().unwrap();
        if let (Some(origin), Some(window)) = (origin.as_ref(), app.get_webview_window("main")) {
            if open_local(app).is_ok() {
                let _ = window.navigate(origin.join(path).expect("valid local page"));
            }
            return;
        }
        *companion.pending_path.lock().unwrap() = Some(path);
    }
    if open_local(app).is_err() {
        *companion.pending_path.lock().unwrap() = None;
    }
}

pub fn show_local_notifications(app: &AppHandle) {
    let app = app.clone();
    tauri::async_runtime::spawn(async move {
        open_local_path(&app, "/?workspace=notifications");
        #[cfg(windows)]
        desktop_menu::set_notification_badge(&app, false);
    });
}

pub fn show_capture(app: &AppHandle) {
    let active = app
        .state::<connections::ActiveRemote>()
        .0
        .lock()
        .unwrap()
        .clone();
    if let Some(server) = active {
        if let Some(window) = app.get_webview_window("remote") {
            if window.navigate(connections::capture_url(&server)).is_ok() {
                desktop_menu::show_main(app);
            }
        }
        return;
    }
    let app = app.clone();
    tauri::async_runtime::spawn(async move {
        open_local_path(&app, "/capture");
    });
}

pub fn open_display_window(app: &AppHandle, view: desktop_windows::DisplayWindow) {
    let app = app.clone();
    std::thread::spawn(move || {
        // The local companion may still be starting when the tray is first used.
        let deadline = Instant::now() + Duration::from_secs(16);
        loop {
            if app
                .state::<alerts::DesktopAlerts>()
                .stopped
                .load(Ordering::Acquire)
            {
                return;
            }
            let remote = app
                .state::<connections::ActiveRemote>()
                .0
                .lock()
                .unwrap()
                .clone();
            let origin =
                remote.or_else(|| app.state::<CompanionOrigin>().url.lock().unwrap().clone());
            if let Some(origin) = origin {
                if let Err(error) = desktop_windows::open_view(&app, origin, view) {
                    eprintln!("Could not open desktop display: {error}");
                }
                return;
            }
            if Instant::now() >= deadline {
                eprintln!("The local companion is not ready for display");
                desktop_menu::show_main(&app);
                return;
            }
            std::thread::sleep(Duration::from_millis(200));
        }
    });
}

fn stop_desktop(app: &AppHandle) {
    app.state::<alerts::DesktopAlerts>()
        .stopped
        .store(true, Ordering::Release);
    #[cfg(target_os = "linux")]
    app.state::<tray_host::TrayHost>().stop();
    kill_server(app, true);
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_autostart::init(
            tauri_plugin_autostart::MacosLauncher::LaunchAgent,
            None,
        ))
        .invoke_handler(tauri::generate_handler![
            alerts::desktop_alerts_enabled,
            alerts::set_desktop_alerts_enabled,
            alerts::send_desktop_alert,
            desk_design::load_desktop_desk_design,
            desk_design::save_desktop_desk_design,
            settings::desktop_settings_action,
            desktop_windows::desktop_window_action,
        ])
        .manage(Mutex::new(ServerProcess::default()))
        .manage(CompanionOrigin::default())
        .manage(connections::ActiveRemote::default())
        .manage(desk_design::DeskDesign::default())
        .manage(desktop_windows::CloseRequest::default())
        .setup(|app| {
            let config_dir = app.path().app_config_dir().ok();
            let preferences =
                Preferences::new(config_dir.as_ref().map(|path| path.join("desktop")));
            app.manage(alerts::DesktopAlerts::new(
                config_dir.map(|path| path.join("automatic-alerts")),
            ));
            app.manage(preferences.clone());
            #[cfg(target_os = "linux")]
            app.manage(tray_host::TrayHost::default());
            settings::grant(app.handle())?;
            desktop_windows::grant(app.handle())?;
            desktop_menu::install(app.handle(), &preferences)?;
            let handle = app.handle();
            let profiles: connections::Profiles = preferences.read_json("profiles.json");
            match server_url::parse(std::env::args_os().skip(1)) {
                Ok(Some(url)) => {
                    if connections::verify_lifetxt_server(&url).is_ok() {
                        connections::open_remote(handle, url, &preferences)?;
                    } else {
                        show_launch_error(
                            app.handle(),
                            preferences.language().label(
                                "The supplied address did not respond as a reachable lifetxt server.",
                                "指定されたURLは、接続可能な lifetxt サーバーとして応答しませんでした。",
                            ),
                        )?;
                    }
                }
                Ok(None) => {
                    if let Some(url) = profiles.startup_url() {
                        if connections::verify_lifetxt_server(&url).is_ok() {
                            connections::open_remote_page(handle, url, &preferences)?;
                        } else {
                            show_launch_error(
                                app.handle(),
                                preferences.language().label(
                                    "The saved startup address did not respond as a reachable lifetxt server.",
                                    "保存された起動時の接続先は、接続可能な lifetxt サーバーとして応答しませんでした。",
                                ),
                            )?;
                        }
                    } else {
                        open_local(handle)?;
                    }
                }
                Err(message) => {
                    show_launch_error(app.handle(), message)?;
                }
            }
            alerts::poll(handle.clone());
            Ok(())
        })
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { api, .. } = event {
                let app = window.app_handle();
                match window.label() {
                    "desktop-close-confirm" => desktop_windows::cancel_request(app),
                    "main" | "remote" => {
                        api.prevent_close();
                        let preferences = app.state::<Preferences>();
                        if let Some(webview) = app.get_webview_window(window.label()) {
                            window_state::save(&webview, &preferences);
                        }
                        desktop_windows::request_window_close(app, window.label());
                    }
                    "launch-error" => {
                        api.prevent_close();
                        stop_desktop(app);
                        app.exit(0);
                    }
                    _ => {}
                }
            }
        })
        .build(tauri::generate_context!())
        .expect("error while building tauri application")
        .run(|app, event| {
            if let RunEvent::ExitRequested { .. } = event {
                if let Some(window) = connections::main_window(app) {
                    window_state::save(&window, &app.state::<Preferences>());
                }
                stop_desktop(app);
            }
        });
}

#[cfg(test)]
mod navigation_tests {
    use super::*;
    use crate::preferences::StartupPage;

    #[test]
    fn pending_navigation_overrides_startup_once() {
        let companion = CompanionOrigin::default();
        assert_eq!(companion.startup_path(StartupPage::Desk), "/desk");
        *companion.pending_path.lock().unwrap() = Some("/capture");
        assert_eq!(companion.startup_path(StartupPage::Desk), "/capture");
        assert_eq!(companion.startup_path(StartupPage::Desk), "/desk");
    }
}
