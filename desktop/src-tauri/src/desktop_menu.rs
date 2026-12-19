use tauri::menu::{CheckMenuItem, Menu, MenuItem, PredefinedMenuItem, Submenu};
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Manager};

use crate::{
    connections,
    language::Language,
    preferences::{Preferences, StartupPage},
    settings,
};

const TOP_LABEL: &str = "Always on Top";
const STARTUP_LABEL: &str = "Startup Page (Next Launch)";

struct MenuState {
    desktop: Submenu<tauri::Wry>,
    startup: Submenu<tauri::Wry>,
    settings: MenuItem<tauri::Wry>,
    quit: MenuItem<tauri::Wry>,
    show: MenuItem<tauri::Wry>,
    notifications: MenuItem<tauri::Wry>,
    capture: MenuItem<tauri::Wry>,
    quick: MenuItem<tauri::Wry>,
    kiosk: MenuItem<tauri::Wry>,
    #[cfg(windows)]
    notification_list: MenuItem<tauri::Wry>,
    top: CheckMenuItem<tauri::Wry>,
    pages: Vec<(StartupPage, CheckMenuItem<tauri::Wry>)>,
}

pub fn set_always_on_top(
    app: &AppHandle,
    preferences: &Preferences,
    enabled: bool,
) -> Result<(), String> {
    for label in [
        "main",
        "remote",
        "desktop-settings",
        "desktop-quick-capture",
        "desktop-kiosk",
    ] {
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

pub fn relabel(app: &AppHandle, language: Language) {
    let state = app.state::<MenuState>();
    let _ = state
        .desktop
        .set_text(language.label("Desktop", "デスクトップ"));
    let _ = state
        .startup
        .set_text(language.label(STARTUP_LABEL, "起動画面（次回から）"));
    let _ = state
        .top
        .set_text(language.label(TOP_LABEL, "常に手前に表示"));
    let _ = state
        .settings
        .set_text(language.label("Settings…", "設定…"));
    let _ = state
        .quit
        .set_text(language.label("Quit lifetxt", "lifetxt を終了"));
    let _ = state
        .show
        .set_text(language.label("Show lifetxt", "lifetxt を表示"));
    let _ = state
        .notifications
        .set_text(language.label("Notification settings…", "通知設定…"));
    let _ = state
        .quick
        .set_text(language.label("Quick add", "クイック追加"));
    let _ = state
        .kiosk
        .set_text(language.label("Kiosk display", "キオスク表示"));
    let _ = state
        .capture
        .set_text(language.label("Open Capture", "入力画面を開く"));
    #[cfg(windows)]
    let _ = state
        .notification_list
        .set_text(language.label("Open notifications", "通知一覧を開く"));
    for (page, item) in &state.pages {
        let label = match page {
            StartupPage::Home => language.label("Home", "ホーム"),
            StartupPage::Capture => language.label("Capture", "入力"),
            _ => page.label(),
        };
        let _ = item.set_text(label);
    }
    if let Some(window) = app.get_webview_window("desktop-settings") {
        let _ = window.set_title(crate::settings::title(language));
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
    #[cfg(windows)]
    return app
        .tray_by_id("lifetxt")
        .is_some_and(|tray| tray.rect().ok().flatten().is_some());
    #[cfg(not(windows))]
    if app.tray_by_id("lifetxt").is_none() {
        return false;
    }
    #[cfg(target_os = "linux")]
    return app.state::<crate::tray_host::TrayHost>().available();
    #[cfg(not(any(target_os = "linux", windows)))]
    true
}

pub fn hide_to_tray(window: &tauri::WebviewWindow) -> bool {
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

#[cfg(windows)]
pub fn set_notification_badge(app: &AppHandle, has_new: bool) {
    let Some(tray) = app.tray_by_id("lifetxt") else {
        return;
    };
    let Some(icon) = app.default_window_icon() else {
        return;
    };
    let image = if has_new {
        let (width, height) = (icon.width(), icon.height());
        tauri::image::Image::new_owned(
            notification_badge(icon.rgba(), width, height),
            width,
            height,
        )
    } else {
        icon.clone()
    };
    let _ = tray.set_icon(Some(image));
    let language = app.state::<Preferences>().language();
    let tooltip = if has_new {
        language.label(
            "lifetxt Desktop — new notifications",
            "lifetxt Desktop — 新着通知あり",
        )
    } else {
        "lifetxt Desktop"
    };
    let _ = tray.set_tooltip(Some(tooltip));
}

#[cfg(any(windows, test))]
fn notification_badge(rgba: &[u8], width: u32, height: u32) -> Vec<u8> {
    let mut image = rgba.to_vec();
    let radius = (width.min(height) / 5).max(1);
    let center_x = width.saturating_sub(radius + 1);
    let center_y = height.saturating_sub(radius + 1);
    let inner_radius = radius.saturating_sub((radius / 4).max(1));
    for y in center_y.saturating_sub(radius)..height {
        for x in center_x.saturating_sub(radius)..width {
            let distance = x.abs_diff(center_x).pow(2) + y.abs_diff(center_y).pow(2);
            let color = if distance <= inner_radius.pow(2) {
                [190, 35, 30, 255]
            } else if distance <= radius.pow(2) {
                [255, 255, 255, 255]
            } else {
                continue;
            };
            let offset = ((y * width + x) * 4) as usize;
            image[offset..offset + 4].copy_from_slice(&color);
        }
    }
    image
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
    let capture = MenuItem::with_id(app, "desktop-capture", "Open Capture", true, None::<&str>)?;
    let quick = MenuItem::with_id(app, "desktop-quick", "Quick add", true, None::<&str>)?;
    let kiosk = MenuItem::with_id(app, "desktop-kiosk", "Kiosk display", true, None::<&str>)?;
    let notifications = MenuItem::with_id(
        app,
        "desktop-notifications",
        "Notification settings…",
        true,
        None::<&str>,
    )?;
    #[cfg(windows)]
    let notification_list = MenuItem::with_id(
        app,
        "desktop-notification-list",
        "Open notifications",
        true,
        None::<&str>,
    )?;
    desktop.append_items(&[
        &PredefinedMenuItem::separator(app)?,
        &capture,
        &quick,
        &kiosk,
        &settings_item,
        &notifications,
        &quit,
    ])?;
    menu.append(&desktop)?;
    app.set_menu(menu)?;

    if let Some(icon) = app.default_window_icon().filter(|_| tray_supported()) {
        let tray_menu = Menu::with_items(app, &[&show, &capture, &quick, &kiosk])?;
        #[cfg(windows)]
        tray_menu.append(&notification_list)?;
        tray_menu.append_items(&[&settings_item, &notifications, &quit])?;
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

    app.manage(MenuState {
        desktop,
        startup,
        settings: settings_item,
        quit,
        show,
        notifications,
        capture,
        quick,
        kiosk,
        #[cfg(windows)]
        notification_list,
        top,
        pages,
    });
    relabel(app, preferences.language());

    app.on_menu_event(|app, event| {
        if event.id() == "desktop-settings" || event.id() == "desktop-notifications" {
            let focus_notifications = event.id() == "desktop-notifications";
            let app = app.clone();
            tauri::async_runtime::spawn(async move {
                if let Err(error) = settings::show(&app, focus_notifications) {
                    eprintln!("Could not open settings: {error}");
                }
            });
            return;
        }
        if event.id() == "desktop-capture" {
            crate::show_capture(app);
            return;
        }
        if event.id() == "desktop-quick" || event.id() == "desktop-kiosk" {
            let view = if event.id() == "desktop-quick" {
                crate::desktop_windows::DisplayWindow::Capture
            } else {
                crate::desktop_windows::DisplayWindow::Kiosk
            };
            crate::open_display_window(app, view);
            return;
        }
        if event.id() == "desktop-show" {
            show_main(app);
            return;
        }
        #[cfg(windows)]
        if event.id() == "desktop-notification-list" {
            crate::show_notifications(app);
            return;
        }
        if event.id() == "desktop-quit" {
            crate::desktop_windows::request_quit(app);
            return;
        }

        let preferences = app.state::<Preferences>();
        let state = app.state::<MenuState>();
        if event.id() == state.top.id() {
            if let Ok(enabled) = state.top.is_checked() {
                let result = set_always_on_top(app, &preferences, enabled);
                let language = preferences.language();
                let _ = state.top.set_text(if result.is_ok() {
                    language.label(TOP_LABEL, "常に手前に表示")
                } else {
                    language.label(
                        "Always on Top (Not Saved)",
                        "常に手前に表示（保存できませんでした）",
                    )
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

#[cfg(test)]
mod tests {
    use super::notification_badge;

    #[test]
    fn tray_badge_marks_the_lower_right_without_changing_the_rest_of_the_icon() {
        let width = 32;
        let original = vec![0; (width * width * 4) as usize];
        let badged = notification_badge(&original, width, width);
        let pixel = |x, y| {
            let offset = ((y * width + x) * 4) as usize;
            &badged[offset..offset + 4]
        };
        assert_eq!(badged.len(), original.len());
        assert_eq!(pixel(0, 0), [0, 0, 0, 0]);
        assert_eq!(pixel(25, 25), [190, 35, 30, 255]);
        assert_eq!(pixel(31, 25), [255, 255, 255, 255]);
        assert_eq!(pixel(31, 31), [0, 0, 0, 0]);
    }
}
