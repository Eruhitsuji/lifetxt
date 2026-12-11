use tauri::menu::{CheckMenuItem, Menu, Submenu};
use tauri::{AppHandle, Manager};

use crate::preferences::{Preferences, StartupPage};

const TOP_LABEL: &str = "Always on Top";
const STARTUP_LABEL: &str = "Startup Page (Next Launch)";

pub fn install(
    app: &AppHandle,
    preferences: Preferences,
    startup_page: Option<StartupPage>,
    always_on_top: bool,
) -> tauri::Result<()> {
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
        always_on_top,
        None::<&str>,
    )?;
    desktop.append(&top)?;
    let startup = Submenu::new(app, STARTUP_LABEL, true)?;
    let mut page_items = Vec::new();
    if let Some(selected_page) = startup_page {
        for page in StartupPage::ALL {
            let item = CheckMenuItem::with_id(
                app,
                format!("desktop-startup-{}", page.key()),
                page.label(),
                true,
                page == selected_page,
                None::<&str>,
            )?;
            startup.append(&item)?;
            page_items.push((page, item));
        }
        desktop.append(&startup)?;
    }
    menu.append(&desktop)?;
    app.set_menu(menu)?;

    app.on_menu_event(move |app, event| {
        if event.id() == top.id() {
            let window = app
                .get_webview_window("main")
                .or_else(|| app.get_webview_window("remote"));
            if let (Some(window), Ok(enabled)) = (window, top.is_checked()) {
                if let Err(error) = window.set_always_on_top(enabled) {
                    eprintln!("Could not change always-on-top: {error}");
                    let _ = top.set_checked(!enabled);
                    let _ = top.set_text("Always on Top (Unavailable)");
                    return;
                }
                let label = match preferences.set_always_on_top(enabled) {
                    Ok(()) => TOP_LABEL,
                    Err(error) => {
                        eprintln!("Could not save always-on-top: {error}");
                        "Always on Top (Not Saved)"
                    }
                };
                let _ = top.set_text(label);
            }
        } else if let Some((selected, _)) =
            page_items.iter().find(|(_, item)| event.id() == item.id())
        {
            let (selected, label) = match preferences.set_startup_page(*selected) {
                Ok(()) => (*selected, STARTUP_LABEL),
                Err(error) => {
                    eprintln!("Could not save startup page: {error}");
                    (preferences.startup_page(), "Startup Page (Not Saved)")
                }
            };
            for (page, item) in &page_items {
                let _ = item.set_checked(*page == selected);
            }
            let _ = startup.set_text(label);
        }
    });

    Ok(())
}
