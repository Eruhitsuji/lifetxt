use tauri::menu::{CheckMenuItem, Menu, MenuItem, PredefinedMenuItem, Submenu};
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Manager};

use crate::{
    connections,
    preferences::{Preferences, StartupPage},
    settings,
};

const TOP_LABEL: &str = "Always on Top";
const STARTUP_LABEL: &str = "Startup Page (Next Launch)";

struct MenuState {
    top: CheckMenuItem<tauri::Wry>,
    pages: Vec<(StartupPage, CheckMenuItem<tauri::Wry>)>,
}

pub fn set_always_on_top(
    app: &AppHandle,
    preferences: &Preferences,
    enabled: bool,
) -> Result<(), String> {
    for label in ["main", "remote", "desktop-settings"] {
        if let Some(window) = app.get_webview_window(label) {
            window
                .set_always_on_top(enabled)
                .map_err(|err| err.to_string())?;
        }
    }
    preferences
        .set_always_on_top(enabled)
        .map_err(|err| err.to_string())
}

pub fn refresh(app: &AppHandle, preferences: &Preferences) {
    if let Some(state) = app.try_state::<MenuState>() {
        let _ = state.top.set_checked(preferences.always_on_top());
        let startup = preferences.startup_page();
        for (page, item) in &state.pages {
            let _ = item.set_checked(*page == startup);
        }
    }
}

pub fn show_main(app: &AppHandle) {
    #[cfg(target_os = "linux")]
    app.state::<crate::tray_host::TrayHost>().shown();
    if let Some(window) = connections::main_window(app) {
        let _ = window.show();
        let _ = window.unminimize();
        let _ = window.set_focus();
    }
}

#[cfg(target_os = "linux")]
fn tray_supported() -> bool {
    if std::env::var_os("DBUS_SESSION_BUS_ADDRESS").is_none() {
        return false;
    }
    // tray-icon delegates to libappindicator, which panics when none of
    // these platform libraries can be loaded. Probe the same fixed names
    // so older Linux desktop installations can still open the main window.
    [
        "libayatana-appindicator3.so.1",
        "libappindicator3.so.1",
        "libayatana-appindicator3.so",
        "libappindicator3.so",
    ]
    .iter()
    .any(|name| unsafe { libloading::Library::new(name) }.is_ok())
}

#[cfg(not(target_os = "linux"))]
fn tray_supported() -> bool {
    true
}

pub fn tray_available(app: &AppHandle) -> bool {
    if app.tray_by_id("lifetxt").is_none() {
        return false;
    }
    #[cfg(target_os = "linux")]
    return app.state::<crate::tray_host::TrayHost>().available();
    #[cfg(not(target_os = "linux"))]
    true
}

pub fn hide_to_tray(window: &tauri::Window) -> bool {
    if !tray_available(window.app_handle()) {
        return false;
    }
    #[cfg(target_os = "linux")]
    return window
        .app_handle()
        .state::<crate::tray_host::TrayHost>()
        .hide(window);
    #[cfg(not(target_os = "linux"))]
    window.hide().is_ok()
}

pub fn install(app: &AppHandle, preferences: &Preferences) -> tauri::Result<()> {
    let menu = match app.menu() {
        Some(menu) => menu,
        None => Menu::new(app)?,
    };
    let desktop = Submenu::new(app, "Desktop", true)?;
    let top = CheckMenuItem::with_id(
        app,
        "desktop-always-on-top",
        TOP_LABEL,
        true,
        preferences.always_on_top(),
        None::<&str>,
    )?;
    desktop.append(&top)?;
    let startup = Submenu::new(app, STARTUP_LABEL, true)?;
    let mut pages = Vec::new();
    for page in StartupPage::ALL {
        let item = CheckMenuItem::with_id(
            app,
            format!("desktop-startup-{}", page.key()),
            page.label(),
            true,
            page == preferences.startup_page(),
            None::<&str>,
        )?;
        startup.append(&item)?;
        pages.push((page, item));
    }
    desktop.append(&startup)?;
    let settings_item =
        MenuItem::with_id(app, "desktop-settings", "Settings…", true, None::<&str>)?;
    let quit = MenuItem::with_id(app, "desktop-quit", "Quit lifetxt", true, None::<&str>)?;
    let show = MenuItem::with_id(app, "desktop-show", "Show lifetxt", true, None::<&str>)?;
    let notifications = MenuItem::with_id(
        app,
        "desktop-notifications",
        "Notifications",
        true,
        None::<&str>,
    )?;
    desktop.append_items(&[
        &PredefinedMenuItem::separator(app)?,
        &settings_item,
        &notifications,
        &quit,
    ])?;
    menu.append(&desktop)?;
    app.set_menu(menu)?;
    app.manage(MenuState { top, pages });

    if let Some(icon) = app.default_window_icon().filter(|_| tray_supported()) {
        let tray_menu = Menu::with_items(app, &[&show, &settings_item, &notifications, &quit])?;
        if let Err(error) = TrayIconBuilder::with_id("lifetxt")
            .menu(&tray_menu)
            .icon(icon.clone())
            .tooltip("lifetxt Desktop")
            .show_menu_on_left_click(false)
            .on_tray_icon_event(|icon, event| {
                if matches!(
                    event,
                    TrayIconEvent::Click {
                        button: MouseButton::Left,
                        button_state: MouseButtonState::Up,
                        ..
                    }
                ) {
                    show_main(icon.app_handle());
                }
            })
            .build(app)
        {
            eprintln!("Could not create the lifetxt tray icon: {error}");
        } else {
            #[cfg(target_os = "linux")]
            crate::tray_host::monitor(app.clone());
        }
    }

    app.on_menu_event(|app, event| {
        if event.id() == "desktop-settings" {
            let app = app.clone();
            tauri::async_runtime::spawn(async move {
                if let Err(error) = settings::show(&app) {
                    eprintln!("Could not open settings: {error}");
                }
            });
            return;
        }
        if event.id() == "desktop-show" {
            show_main(app);
            return;
        }
        if event.id() == "desktop-notifications" {
            crate::show_notifications(app);
            return;
        }
        if event.id() == "desktop-quit" {
            app.exit(0);
            return;
        }

        let preferences = app.state::<Preferences>();
        let state = app.state::<MenuState>();
        if event.id() == state.top.id() {
            if let Ok(enabled) = state.top.is_checked() {
                let result = set_always_on_top(app, &preferences, enabled);
                let _ = state.top.set_text(if result.is_ok() {
                    TOP_LABEL
                } else {
                    "Always on Top (Not Saved)"
                });
            }
            refresh(app, &preferences);
        } else if let Some((page, _)) = state.pages.iter().find(|(_, item)| event.id() == item.id())
        {
            if let Err(error) = preferences.set_startup_page(*page) {
                eprintln!("Could not save the local startup page: {error}");
            }
            refresh(app, &preferences);
        }
    });
    Ok(())
}
