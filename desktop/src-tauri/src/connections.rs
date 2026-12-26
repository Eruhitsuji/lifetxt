use std::collections::BTreeMap;
use std::sync::Mutex;

use serde::{Deserialize, Serialize};
use tauri::{AppHandle, Manager, Url, WebviewUrl, WebviewWindow, WebviewWindowBuilder};

use crate::{
    preferences::{Preferences, StartupPage},
    server_url, updates, window_state,
};

#[derive(Default)]
pub struct ActiveRemote(pub Mutex<Option<Url>>);

pub fn set_active_remote(app: &AppHandle, url: Option<Url>) {
    let remote = app.state::<ActiveRemote>();
    let mut active = remote.0.lock().unwrap();
    if *active != url {
        *active = url;
        drop(active);
        #[cfg(windows)]
        crate::desktop_menu::set_notification_badge(app, false);
    }
}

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

pub fn notification_base(server: &Url) -> Url {
    let mut target = server.clone();
    // Keep a deployment prefix, e.g. /life/desk becomes /life/.
    let path = server.path();
    let trimmed = path.trim_end_matches('/');
    let (parent, page) = trimmed.rsplit_once('/').unwrap_or(("", trimmed));
    let base = if matches!(page, "desk" | "planner" | "capture" | "state") {
        format!("{parent}/")
    } else {
        format!("{trimmed}/")
    };
    target.set_path(&base);
    target.set_fragment(None);
    target.set_query(None);
    target
}

/// Apply the desktop startup page to a saved server, keeping its deployment prefix.
pub fn startup_url(server: &Url, page: StartupPage) -> Url {
    let base = notification_base(server);
    let target = base
        .join(page.path().trim_start_matches('/'))
        .expect("valid startup page");
    if server.path().trim_end_matches('/') == target.path().trim_end_matches('/') {
        return server.clone();
    }
    let mut target = target;
    let language: Vec<_> = server
        .query_pairs()
        .filter(|(key, _)| key == "lang")
        .collect();
    if !language.is_empty() {
        target.query_pairs_mut().extend_pairs(language);
    }
    target
}

pub fn open_remote_page(app: &AppHandle, url: Url, preferences: &Preferences) -> tauri::Result<()> {
    let target = startup_url(&url, preferences.startup_page());
    open_remote(app, target, preferences)
}

pub fn capture_url(server: &Url) -> Url {
    let mut target = notification_base(server);
    let path = format!("{}capture", target.path());
    target.set_path(&path);
    let query: Vec<_> = server
        .query_pairs()
        .filter(|(key, _)| key == "lang")
        .collect();
    if !query.is_empty() {
        target.query_pairs_mut().extend_pairs(query);
    }
    target
}

pub fn notification_url(server: &Url) -> Url {
    let mut target = notification_base(server);
    let query: Vec<_> = server
        .query_pairs()
        .filter(|(key, _)| key == "lang")
        .collect();
    target
        .query_pairs_mut()
        .extend_pairs(query)
        .append_pair("workspace", "notifications");
    target
}

/// Return the health endpoint under the selected lifetxt deployment prefix.
pub fn health_url(server: &Url) -> Url {
    notification_base(server)
        .join("api/health")
        .expect("valid lifetxt health path")
}

/// Accept only the existing lifetxt health contract. Keep network details out
/// of the caller's UI so URLs and query values are never echoed to users.
pub fn verify_lifetxt_server(server: &Url) -> Result<(), ()> {
    let url = health_url(server);
    let health = updates::json_response(url.as_str(), 1_048_576, 8).map_err(|_| ())?;
    if health["ok"] == true {
        Ok(())
    } else {
        Err(())
    }
}

pub fn open_remote(app: &AppHandle, url: Url, preferences: &Preferences) -> tauri::Result<()> {
    // Navigation callbacks consult the selected origin, including on reconnect.
    let previous = app.state::<ActiveRemote>().0.lock().unwrap().clone();
    set_active_remote(app, Some(url.clone()));
    let result = (|| -> tauri::Result<WebviewWindow> {
        if let Some(window) = app.get_webview_window("remote") {
            window.navigate(url.clone())?;
            Ok(window)
        } else {
            let mut config = app.config().app.windows[0].clone();
            config.label = "remote".into();
            config.url = WebviewUrl::External(url.clone());
            let navigation_app = app.clone();
            let window = WebviewWindowBuilder::from_config(app, &config)?
                .on_navigation(move |destination| {
                    let active = navigation_app.state::<ActiveRemote>();
                    let selected = active.0.lock().unwrap();
                    selected
                        .as_ref()
                        .is_some_and(|server| server_url::same_server(server, destination))
                })
                .always_on_top(preferences.always_on_top())
                .visible(false)
                .build()?;
            window_state::restore(&window, preferences);
            Ok(window)
        }
    })();
    let window = match result {
        Ok(window) => window,
        Err(error) => {
            set_active_remote(app, previous);
            return Err(error);
        }
    };
    window.show()?;
    set_active_remote(app, Some(url));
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
    fn startup_page_applies_to_saved_servers() {
        let server = Url::parse("https://office/life/?lang=ja&other=value#top").unwrap();
        assert_eq!(startup_url(&server, StartupPage::Home), server);
        for (page, path) in [
            (StartupPage::Desk, "desk"),
            (StartupPage::Planner, "planner"),
            (StartupPage::Capture, "capture"),
        ] {
            assert_eq!(
                startup_url(&server, page).as_str(),
                format!("https://office/life/{path}?lang=ja")
            );
        }
        let server = Url::parse("http://office:8080/life/planner?lang=en#section").unwrap();
        assert_eq!(
            startup_url(&server, StartupPage::Desk).as_str(),
            "http://office:8080/life/desk?lang=en"
        );
        let desk = Url::parse("https://office/desk?preset=work#top").unwrap();
        assert_eq!(startup_url(&desk, StartupPage::Desk), desk);
        assert_eq!(
            startup_url(&desk, StartupPage::Home).as_str(),
            "https://office/"
        );
    }

    #[test]
    fn capture_keeps_origin_prefix_and_language_only() {
        for (server, expected) in [
            ("https://office/", "https://office/capture"),
            (
                "https://office/life/desk?lang=ja&token=secret#top",
                "https://office/life/capture?lang=ja",
            ),
            (
                "http://office:8080/life/capture?lang=en",
                "http://office:8080/life/capture?lang=en",
            ),
        ] {
            assert_eq!(capture_url(&Url::parse(server).unwrap()).as_str(), expected);
        }
    }

    #[test]
    fn notifications_keep_the_server_and_deployment_prefix() {
        for (server, expected) in [
            ("https://office/", "https://office/?workspace=notifications"),
            (
                "http://office:8080/life/desk?lang=ja&preset=other#top",
                "http://office:8080/life/?lang=ja&workspace=notifications",
            ),
        ] {
            assert_eq!(
                notification_url(&Url::parse(server).unwrap()).as_str(),
                expected
            );
        }
    }

    #[test]
    fn health_url_keeps_the_deployment_prefix() {
        for (server, expected) in [
            ("https://office/", "https://office/api/health"),
            (
                "https://office:8443/life/desk?lang=ja&token=secret#top",
                "https://office:8443/life/api/health",
            ),
            (
                "http://office/life/planner",
                "http://office/life/api/health",
            ),
        ] {
            assert_eq!(health_url(&Url::parse(server).unwrap()).as_str(), expected);
        }
    }

    #[test]
    fn remote_server_preflight_requires_lifetxt_health_response() {
        use std::{
            io::{Read, Write},
            net::TcpListener,
            thread,
        };

        for (body, expected) in [
            (r#"{"ok":true}"#, true),
            (r#"{"ok":false}"#, false),
            (r#"{"service":"other"}"#, false),
        ] {
            let listener = TcpListener::bind("127.0.0.1:0").unwrap();
            let address = listener.local_addr().unwrap();
            let body = body.to_string();
            let response_body = body.clone();
            let server = thread::spawn(move || {
                let (mut stream, _) = listener.accept().unwrap();
                let mut request = [0; 2048];
                let _ = stream.read(&mut request);
                write!(
                    stream,
                    "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                    response_body.len(),
                    response_body
                )
                .unwrap();
            });
            let url = Url::parse(&format!("http://{address}/")).unwrap();
            assert_eq!(verify_lifetxt_server(&url).is_ok(), expected, "{body}");
            server.join().unwrap();
        }
    }

    #[test]
    fn notification_api_stays_under_the_configured_https_deployment() {
        let url = Url::parse("https://office:8443/life/planner?lang=ja&token=secret#top").unwrap();
        let base = notification_base(&url);
        assert_eq!(
            base.join("api/notifications").unwrap().as_str(),
            "https://office:8443/life/api/notifications"
        );
        assert_eq!(
            base.join("api/config").unwrap().as_str(),
            "https://office:8443/life/api/config"
        );
    }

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
