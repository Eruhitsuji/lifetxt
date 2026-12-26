use std::sync::Mutex;

use serde_json::{Value, json};
use tauri::{AppHandle, Manager, Url, WebviewUrl, WebviewWindow, WebviewWindowBuilder};

use crate::{
    connections, desktop_menu,
    preferences::{DesktopOptions, Preferences},
    server_url,
};

#[derive(Clone)]
enum CloseIntent {
    Window(String),
    Quit,
}

#[derive(Default)]
pub struct CloseRequest(Mutex<Option<CloseIntent>>);

pub fn grant(app: &AppHandle) -> tauri::Result<()> {
    app.add_capability(
        tauri::ipc::CapabilityBuilder::new("lifetxt-close-confirm")
            .webview("desktop-close-confirm")
            .permission("allow-desktop-window-action"),
    )
}

fn can_keep_in_tray(window_close: bool, enabled: bool, available: bool) -> bool {
    window_close && enabled && available
}

fn tray_allowed(app: &AppHandle, intent: &CloseIntent) -> bool {
    can_keep_in_tray(
        matches!(intent, CloseIntent::Window(_)),
        app.state::<Preferences>()
            .read_json::<DesktopOptions>("options.json")
            .keep_in_tray,
        desktop_menu::tray_available(app),
    )
}

fn request(app: &AppHandle, intent: CloseIntent) {
    *app.state::<CloseRequest>().0.lock().unwrap() = Some(intent);
    let app = app.clone();
    tauri::async_runtime::spawn(async move {
        let language = app.state::<Preferences>().language();
        if let Some(window) = app.get_webview_window("desktop-close-confirm") {
            let _ = window.eval("window.dispatchEvent(new Event('lifetxt:close-refresh'))");
            let _ = window.show();
            let _ = window.set_focus();
            return;
        }
        match WebviewWindowBuilder::new(
            &app,
            "desktop-close-confirm",
            WebviewUrl::App("close-confirm.html".into()),
        )
        .title(language.label("Close lifetxt", "lifetxt を閉じる"))
        .inner_size(500.0, 300.0)
        .resizable(false)
        .always_on_top(true)
        .build()
        {
            Ok(window) => {
                let _ = window.center();
            }
            Err(error) => {
                eprintln!("Could not show close confirmation: {error}");
                *app.state::<CloseRequest>().0.lock().unwrap() = None;
                desktop_menu::show_main(&app);
            }
        }
    });
}

pub fn request_window_close(app: &AppHandle, label: &str) {
    request(app, CloseIntent::Window(label.to_owned()));
}

pub fn request_quit(app: &AppHandle) {
    request(app, CloseIntent::Quit);
}

pub fn cancel_request(app: &AppHandle) {
    *app.state::<CloseRequest>().0.lock().unwrap() = None;
}

#[tauri::command]
pub fn desktop_window_action(
    app: AppHandle,
    window: WebviewWindow,
    action: String,
) -> Result<Value, String> {
    if window.label() != "desktop-close-confirm" {
        return Err("Invalid window".into());
    }
    let request = app.state::<CloseRequest>();
    let intent = request
        .0
        .lock()
        .unwrap()
        .clone()
        .ok_or("No close request")?;
    match action.as_str() {
        "read" => {
            let options = app
                .state::<Preferences>()
                .read_json::<DesktopOptions>("options.json");
            let available = desktop_menu::tray_available(&app);
            return Ok(json!({
                "tray": can_keep_in_tray(
                    matches!(intent, CloseIntent::Window(_)),
                    options.keep_in_tray,
                    available,
                ),
                "tray_enabled": options.keep_in_tray,
                "tray_available": available,
                "window_close": matches!(intent, CloseIntent::Window(_)),
                "japanese": app.state::<Preferences>().language().japanese(),
            }));
        }
        "hide" => {
            if !tray_allowed(&app, &intent) {
                return Err("The system tray is unavailable".into());
            }
            let CloseIntent::Window(label) = intent else {
                return Err("No window to hide".into());
            };
            let target = app.get_webview_window(&label).ok_or("Window unavailable")?;
            if !desktop_menu::hide_to_tray(&target) {
                return Err("Could not hide the window to the tray".into());
            }
        }
        "quit" => {
            cancel_request(&app);
            crate::stop_desktop(&app);
            app.exit(0);
            return Ok(json!({}));
        }
        "cancel" => {}
        _ => return Err("Unknown action".into()),
    }
    cancel_request(&app);
    let _ = window.close();
    Ok(json!({}))
}

#[derive(Clone, Copy)]
pub enum DisplayWindow {
    Capture,
    Kiosk,
}

fn view_url(server: &Url, view: DisplayWindow) -> Url {
    let mut url = connections::notification_base(server);
    let language: Vec<_> = server
        .query_pairs()
        .filter(|(key, _)| key == "lang")
        .collect();
    match view {
        DisplayWindow::Capture => {
            url = url.join("capture").expect("valid capture path");
            if !language.is_empty() {
                url.query_pairs_mut().extend_pairs(language);
            }
        }
        DisplayWindow::Kiosk => {
            url.query_pairs_mut()
                .extend_pairs(language)
                .append_pair("mode", "kiosk");
        }
    }
    url
}

pub fn open_view(app: &AppHandle, server: Url, view: DisplayWindow) -> tauri::Result<()> {
    let (label, title) = match view {
        DisplayWindow::Capture => (
            "desktop-quick-capture",
            app.state::<Preferences>()
                .language()
                .label("Quick add", "クイック追加"),
        ),
        DisplayWindow::Kiosk => (
            "desktop-kiosk",
            app.state::<Preferences>()
                .language()
                .label("Kiosk display", "キオスク表示"),
        ),
    };
    if let Some(window) = app.get_webview_window(label) {
        window.show()?;
        let _ = window.unminimize();
        return window.set_focus();
    }
    let url = view_url(&server, view);
    let allowed = url.clone();
    let pinned = app.state::<Preferences>().always_on_top();
    let mut builder = WebviewWindowBuilder::new(app, label, WebviewUrl::External(url))
        .title(title)
        .always_on_top(pinned)
        .on_navigation(move |destination| server_url::same_server(&allowed, destination));
    builder = match view {
        DisplayWindow::Capture => builder.inner_size(720.0, 650.0),
        DisplayWindow::Kiosk => builder.maximized(true),
    };
    builder.build()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn tray_choice_requires_enabled_available_window_close() {
        assert!(can_keep_in_tray(true, true, true));
        assert!(!can_keep_in_tray(false, true, true));
        assert!(!can_keep_in_tray(true, false, true));
        assert!(!can_keep_in_tray(true, true, false));
    }

    #[test]
    fn display_urls_keep_the_selected_server_and_prefix() {
        let server = Url::parse("https://office:8443/life/desk?lang=ja&token=secret#top").unwrap();
        assert_eq!(
            view_url(&server, DisplayWindow::Capture).as_str(),
            "https://office:8443/life/capture?lang=ja"
        );
        assert_eq!(
            view_url(&server, DisplayWindow::Kiosk).as_str(),
            "https://office:8443/life/?lang=ja&mode=kiosk"
        );
    }
}
