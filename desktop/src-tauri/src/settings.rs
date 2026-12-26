use serde::Deserialize;
use serde_json::{Value, json};
use tauri::{
    AppHandle, Manager, WebviewUrl, WebviewWindowBuilder, ipc::CapabilityBuilder,
    webview::PageLoadEvent,
};
use tauri_plugin_autostart::ManagerExt;

use crate::{
    alerts::{self, DesktopAlerts},
    connections::{self, ActiveRemote, Profiles},
    desktop_menu,
    preferences::{DesktopOptions, Preferences, StartupPage},
    server_url, updates,
};

async fn verify_profile(
    url: tauri::Url,
    language: crate::language::Language,
) -> Result<(), String> {
    let result =
        tauri::async_runtime::spawn_blocking(move || connections::verify_lifetxt_server(&url))
            .await
            .map_err(|_| {
                language
                    .label(
                        "Could not verify the lifetxt server.",
                        "lifetxt サーバーを確認できませんでした。",
                    )
                    .to_string()
            })?;
    result.map_err(|_| {
        language
            .label(
                "This address did not respond as a reachable lifetxt server.",
                "このURLは、接続可能な lifetxt サーバーとして応答しませんでした。",
            )
            .to_string()
    })
}

#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub enum Action {
    SetLanguage {
        language: crate::language::Language,
    },
    Read,
    SetWindow {
        startup_page: String,
        always_on_top: bool,
        keep_in_tray: Option<bool>,
    },
    ResetWindow,
    SetLoginLaunch {
        enabled: bool,
    },
    SetAlerts {
        enabled: bool,
        sound: bool,
        quiet_hours: Option<crate::preferences::QuietHours>,
    },
    TestAlert,
    CheckAlertSource,
    OpenNotifications,
    SaveProfile {
        previous: Option<String>,
        name: String,
        address: String,
    },
    DeleteProfile {
        name: String,
    },
    SetStartupProfile {
        name: Option<String>,
    },
    Connect {
        name: String,
    },
    UseLocal,
    Reconnect,
    CheckConnection {
        name: String,
    },
    CheckForUpdates,
    OpenReleases,
}

pub fn grant(app: &AppHandle) -> tauri::Result<()> {
    app.add_capability(
        CapabilityBuilder::new("lifetxt-desktop-settings")
            .webview("desktop-settings")
            .permission("allow-desktop-settings-action"),
    )
}

pub fn title(language: crate::language::Language) -> &'static str {
    language.label("lifetxt Desktop Settings", "lifetxt デスクトップ設定")
}

const FOCUS_NOTIFICATIONS: &str = "window.dispatchEvent(new Event('lifetxt:focus-notifications'))";

pub fn show(app: &AppHandle, focus_notifications: bool) -> tauri::Result<()> {
    if let Some(window) = app.get_webview_window("desktop-settings") {
        window.show()?;
        let _ = window.unminimize();
        if focus_notifications {
            window.eval(FOCUS_NOTIFICATIONS)?;
        }
        return window.set_focus();
    }
    WebviewWindowBuilder::new(
        app,
        "desktop-settings",
        WebviewUrl::App("settings.html".into()),
    )
    .title(title(app.state::<Preferences>().language()))
    .always_on_top(app.state::<Preferences>().always_on_top())
    .inner_size(720.0, 780.0)
    .min_inner_size(390.0, 450.0)
    .on_page_load(move |window, payload| {
        if focus_notifications && payload.event() == PageLoadEvent::Finished {
            let _ = window.eval(FOCUS_NOTIFICATIONS);
        }
    })
    .build()?;
    Ok(())
}

fn read(app: &AppHandle, preferences: &Preferences) -> Value {
    let profiles: Profiles = preferences.read_json("profiles.json");
    let options: DesktopOptions = preferences.read_json("options.json");
    let active_remote = app.state::<ActiveRemote>().0.lock().unwrap().clone();
    json!({
        "language": preferences.language(),
        "japanese": preferences.language().japanese(),
        "startup_page": preferences.startup_page().key(),
        "always_on_top": preferences.always_on_top(),
        "options": options,
        "profiles": profiles,
        "active_remote": active_remote.as_ref().map(|url| url.as_str()),
        "login_launch": app.autolaunch().is_enabled().ok(),
        "tray_available": desktop_menu::tray_available(app),
        "alerts_enabled": app.state::<DesktopAlerts>().enabled(),
        "version": app.package_info().version.to_string(),
    })
}

fn set_window(
    app: &AppHandle,
    preferences: &Preferences,
    page: &str,
    top: bool,
    tray: Option<bool>,
) -> Result<(), String> {
    let page = StartupPage::ALL
        .into_iter()
        .find(|value| value.key() == page)
        .ok_or("Select a local startup page")?;
    let mut options: DesktopOptions = preferences.read_json("options.json");
    if let Some(tray) = tray {
        if tray && !desktop_menu::tray_available(app) {
            return Err("The system tray is unavailable".into());
        }
        options.keep_in_tray = tray;
    }
    preferences
        .set_startup_page(page)
        .map_err(|err| err.to_string())?;
    desktop_menu::set_always_on_top(app, preferences, top)?;
    preferences
        .write_json("options.json", &options)
        .map_err(|err| err.to_string())?;
    desktop_menu::refresh(app, preferences);
    Ok(())
}

fn profile_url(preferences: &Preferences, name: &str) -> Result<tauri::Url, String> {
    let profiles: Profiles = preferences.read_json("profiles.json");
    let address = profiles.entries.get(name).ok_or("Select a saved profile")?;
    Ok(server_url::validate(address)?)
}

#[tauri::command]
pub async fn desktop_settings_action(app: AppHandle, action: Action) -> Result<Value, String> {
    let preferences = app.state::<Preferences>();
    match action {
        Action::Read => {}
        Action::SetLanguage { language } => {
            preferences
                .set_language(language)
                .map_err(|err| err.to_string())?;
            desktop_menu::relabel(&app, language);
        }
        Action::SetWindow {
            startup_page,
            always_on_top,
            keep_in_tray,
        } => {
            set_window(
                &app,
                &preferences,
                &startup_page,
                always_on_top,
                keep_in_tray,
            )?;
        }
        Action::ResetWindow => {
            set_window(&app, &preferences, "home", false, Some(false))?;
            preferences
                .reset_window_geometry()
                .map_err(|err| err.to_string())?;
            if let Some(window) = connections::main_window(&app) {
                let config = &app.config().app.windows[0];
                if window.is_maximized().unwrap_or(false) {
                    let _ = window.unmaximize();
                }
                let _ = window.set_size(tauri::LogicalSize::new(config.width, config.height));
                let _ = window.center();
            }
        }
        Action::SetLoginLaunch { enabled } => {
            let autolaunch = app.autolaunch();
            if enabled {
                autolaunch.enable()
            } else {
                autolaunch.disable()
            }
            .map_err(|err| err.to_string())?;
        }
        Action::SetAlerts {
            enabled,
            sound,
            quiet_hours,
        } => {
            if quiet_hours.as_ref().is_some_and(|hours| !hours.valid()) {
                return Err("Choose two distinct valid times".into());
            }
            let mut options: DesktopOptions = preferences.read_json("options.json");
            options.alert_sound = sound;
            options.quiet_hours = quiet_hours;
            preferences
                .write_json("options.json", &options)
                .map_err(|err| err.to_string())?;
            app.state::<DesktopAlerts>()
                .set_enabled(enabled)
                .map_err(|err| err.to_string())?;
        }
        Action::TestAlert => {
            let app = app.clone();
            tauri::async_runtime::spawn_blocking(move || alerts::test(&app))
                .await
                .map_err(|err| err.to_string())??;
        }
        Action::CheckAlertSource => {
            let app = app.clone();
            return tauri::async_runtime::spawn_blocking(move || {
                let available = alerts::check_source(&app)?;
                Ok(json!({"available": available}))
            })
            .await
            .map_err(|err| err.to_string())?;
        }
        Action::OpenNotifications => crate::show_notifications(&app),
        Action::SaveProfile {
            previous,
            name,
            address,
        } => {
            let mut profiles: Profiles = preferences.read_json("profiles.json");
            profiles.save(previous, name, address)?;
            preferences
                .write_json("profiles.json", &profiles)
                .map_err(|err| err.to_string())?;
        }
        Action::DeleteProfile { name } => {
            let mut profiles: Profiles = preferences.read_json("profiles.json");
            profiles.entries.remove(&name);
            if profiles.startup.as_deref() == Some(&name) {
                profiles.startup = None;
            }
            preferences
                .write_json("profiles.json", &profiles)
                .map_err(|err| err.to_string())?;
        }
        Action::SetStartupProfile { name } => {
            let mut profiles: Profiles = preferences.read_json("profiles.json");
            if name
                .as_ref()
                .is_some_and(|name| !profiles.entries.contains_key(name))
            {
                return Err("Select a saved profile".into());
            }
            profiles.startup = name;
            preferences
                .write_json("profiles.json", &profiles)
                .map_err(|err| err.to_string())?;
        }
        Action::Connect { name } => {
            let url = profile_url(&preferences, &name)?;
            verify_profile(url.clone(), preferences.language()).await?;
            connections::open_remote_page(&app, url, &preferences)
                .map_err(|err| err.to_string())?;
        }
        Action::UseLocal => crate::open_local(&app).map_err(|err| err.to_string())?,
        Action::Reconnect => {
            let url = app.state::<ActiveRemote>().0.lock().unwrap().clone();
            if let Some(url) = url {
                verify_profile(url.clone(), preferences.language()).await?;
                connections::open_remote_page(&app, url, &preferences)
                    .map_err(|err| err.to_string())?;
            } else {
                return Err("No remote connection is active".into());
            }
        }
        Action::CheckConnection { name } => {
            let url = profile_url(&preferences, &name)?;
            verify_profile(url, preferences.language()).await?;
            return Ok(json!({"reachable": true}));
        }
        Action::CheckForUpdates => {
            let app = app.clone();
            return tauri::async_runtime::spawn_blocking(move || updates::check(&app))
                .await
                .map_err(|err| err.to_string())?;
        }
        Action::OpenReleases => updates::open_releases()?,
    }
    Ok(read(&app, &preferences))
}
