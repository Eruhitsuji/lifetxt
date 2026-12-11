use std::collections::BTreeMap;
use std::sync::Mutex;

use serde::{Deserialize, Serialize};
use tauri::{AppHandle, Manager, Url, WebviewUrl, WebviewWindow, WebviewWindowBuilder};

use crate::{preferences::Preferences, server_url, window_state};

#[derive(Default)]
pub struct ActiveRemote(pub Mutex<Option<Url>>);

#[derive(Default, Deserialize, Serialize)]
#[serde(default)]
pub struct Profiles {
    pub entries: BTreeMap<String, String>,
    pub startup: Option<String>,
}

impl Profiles {
    pub fn startup_url(&self) -> Option<Url> {
        let address = self.entries.get(self.startup.as_ref()?)?;
        server_url::validate(address).ok()
    }

    pub fn save(
        &mut self,
        previous: Option<String>,
        name: String,
        address: String,
    ) -> Result<(), String> {
        let name = name.trim().to_string();
        if name.is_empty() || name.chars().count() > 80 {
            return Err("Enter a profile name of 1–80 characters".into());
        }
        if address.len() > 4096 {
            return Err("The server address is too long".into());
        }
        let url = server_url::validate(address.trim())?;
        if self.entries.contains_key(&name) && previous.as_deref() != Some(&name) {
            return Err("A profile with that name already exists".into());
        }
        if let Some(previous) = previous {
            if self.entries.remove(&previous).is_none() {
                return Err("The original profile no longer exists".into());
            }
            if self.startup.as_deref() == Some(&previous) {
                self.startup = Some(name.clone());
            }
        } else if self.entries.len() >= 30 {
            return Err("You can save up to 30 profiles".into());
        }
        self.entries.insert(name, url.to_string());
        Ok(())
    }
}

pub fn main_window(app: &AppHandle) -> Option<WebviewWindow> {
    let remote = app.state::<ActiveRemote>();
    let label = if remote.0.lock().unwrap().is_some() {
        "remote"
    } else {
        "main"
    };
    app.get_webview_window(label)
}

pub fn open_remote(app: &AppHandle, url: Url, preferences: &Preferences) -> tauri::Result<()> {
    let window = if let Some(window) = app.get_webview_window("remote") {
        window.navigate(url.clone())?;
        window
    } else {
        let mut config = app.config().app.windows[0].clone();
        config.label = "remote".into();
        config.url = WebviewUrl::External(url.clone());
        let window = WebviewWindowBuilder::from_config(app, &config)?
            .always_on_top(preferences.always_on_top())
            .visible(false)
            .build()?;
        window_state::restore(&window, preferences);
        window
    };
    window.show()?;
    *app.state::<ActiveRemote>().0.lock().unwrap() = Some(url);
    if let Some(local) = app.get_webview_window("main") {
        let _ = local.hide();
    }
    let _ = window.set_focus();
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn renaming_updates_startup_and_invalid_edits_leave_profiles_unchanged() {
        let mut profiles = Profiles::default();
        profiles
            .save(None, "Home".into(), "http://office:8765/desk".into())
            .unwrap();
        profiles.startup = Some("Home".into());
        assert!(
            profiles
                .save(Some("Home".into()), "Office".into(), "file:///tmp/a".into())
                .is_err()
        );
        assert!(profiles.entries.contains_key("Home"));
        profiles
            .save(
                Some("Home".into()),
                "Office".into(),
                "https://office/capture".into(),
            )
            .unwrap();
        assert_eq!(profiles.startup.as_deref(), Some("Office"));
        assert_eq!(
            profiles.startup_url().unwrap().as_str(),
            "https://office/capture"
        );
        assert!(!profiles.entries.contains_key("Home"));
    }
}
