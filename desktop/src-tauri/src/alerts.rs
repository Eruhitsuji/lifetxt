use std::collections::VecDeque;
use std::fs;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::time::Duration;

use chrono::Timelike;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use tauri::{AppHandle, Manager, State, Url, ipc::CapabilityBuilder};

use crate::{
    CompanionOrigin,
    connections::{self, ActiveRemote},
    preferences::{DesktopOptions, Preferences},
    updates,
};

pub struct DesktopAlerts {
    preference_path: Option<PathBuf>,
    delivery: Mutex<Delivery>,
    pub stopped: AtomicBool,
    active_actions: AtomicUsize,
}

struct Delivery {
    enabled: bool,
    seen: VecDeque<String>,
}

impl DesktopAlerts {
    pub fn new(preference_path: Option<PathBuf>) -> Self {
        let enabled = preference_path.as_ref().is_some_and(|path| path.is_file());
        Self {
            preference_path,
            delivery: Mutex::new(Delivery {
                enabled,
                seen: VecDeque::new(),
            }),
            stopped: AtomicBool::new(false),
            active_actions: AtomicUsize::new(0),
        }
    }

    pub fn enabled(&self) -> bool {
        self.delivery.lock().unwrap().enabled
    }

    pub fn set_enabled(&self, enabled: bool) -> io::Result<()> {
        let mut delivery = self.delivery.lock().unwrap();
        if delivery.enabled == enabled {
            return Ok(());
        }
        let path = self.preference_path.as_deref().ok_or_else(|| {
            io::Error::new(
                io::ErrorKind::NotFound,
                "desktop settings directory unavailable",
            )
        })?;
        update_preference(path, enabled)?;
        delivery.enabled = enabled;
        Ok(())
    }
}

fn update_preference(path: &Path, enabled: bool) -> io::Result<()> {
    if enabled {
        fs::create_dir_all(path.parent().expect("alert preference has a directory"))?;
        fs::OpenOptions::new()
            .create(true)
            .write(true)
            .truncate(false)
            .open(path)?;
    } else if let Err(error) = fs::remove_file(path) {
        if error.kind() != io::ErrorKind::NotFound {
            return Err(error);
        }
    }
    Ok(())
}

pub fn grant_webview_access(app: &AppHandle, origin: &str, verified: bool) -> tauri::Result<()> {
    let mut capability = CapabilityBuilder::new("lifetxt-desktop-companion")
        .local(false)
        .remote(format!("{origin}/*"))
        .webview("main")
        .permission("allow-desktop-alerts-enabled")
        .permission("allow-set-desktop-alerts-enabled")
        .permission("allow-send-desktop-alert");
    if verified {
        capability = capability
            .permission("allow-load-desktop-desk-design")
            .permission("allow-save-desktop-desk-design");
    }
    app.add_capability(capability)
}

#[tauri::command]
pub fn desktop_alerts_enabled(alerts: State<'_, DesktopAlerts>) -> bool {
    alerts.enabled()
}

#[tauri::command]
pub fn set_desktop_alerts_enabled(
    alerts: State<'_, DesktopAlerts>,
    enabled: bool,
) -> Result<(), String> {
    alerts
        .set_enabled(enabled)
        .map_err(|error| error.to_string())
}

#[tauri::command]
pub async fn send_desktop_alert(
    app: AppHandle,
    test: bool,
    manual: bool,
    japanese: bool,
    occurrence: Option<String>,
) -> Result<(), String> {
    tauri::async_runtime::spawn_blocking(move || {
        deliver(&app, test, manual, japanese, occurrence.as_deref(), None)
    })
    .await
    .map_err(|error| error.to_string())?
}

fn deliver(
    app: &AppHandle,
    test: bool,
    manual: bool,
    japanese: bool,
    occurrence: Option<&str>,
    remote: Option<&Url>,
) -> Result<(), String> {
    let alerts = app.state::<DesktopAlerts>();
    let mut delivery = alerts.delivery.lock().unwrap();
    let options: DesktopOptions = app.state::<Preferences>().read_json("options.json");
    let now = chrono::Local::now();
    let minute = (now.hour() * 60 + now.minute()) as u16;
    if !test && !manual {
        if !delivery.enabled || alerts.stopped.load(Ordering::Acquire) {
            return Err("Automatic alerts are disabled".into());
        }
        if options
            .quiet_hours
            .as_ref()
            .is_some_and(|hours| hours.contains(minute))
        {
            return Err("Automatic alerts are paused during quiet hours".into());
        }
        if occurrence.is_some_and(|id| delivery.seen.iter().any(|seen| seen == id)) {
            return Ok(());
        }
        // A poll can finish after the user switches to another server or to local mode.
        if app.state::<ActiveRemote>().0.lock().unwrap().as_ref() != remote {
            return Err("The active notification source changed".into());
        }
    }

    let body = match (test, japanese) {
        (true, true) => "テスト通知です。",
        (true, false) => "This is a test notification.",
        (false, true) => "通知の詳細は life.txt で確認できます。",
        (false, false) => "Open life.txt to view the notification.",
    };
    let mut notification = notify_rust::Notification::new();
    notification.summary("lifetxt Desktop").body(body);
    #[cfg(target_os = "windows")]
    notification
        .app_id(&app.config().identifier)
        .sound_name(if options.alert_sound {
            "Default"
        } else {
            "Silent"
        });
    #[cfg(target_os = "macos")]
    {
        notify_rust::set_application(&app.config().identifier)
            .map_err(|error| error.to_string())?;
        if options.alert_sound {
            notification.sound_name("default");
        }
    }
    #[cfg(all(unix, not(target_os = "macos")))]
    {
        if options.alert_sound {
            notification.sound_name("message-new-instant");
        } else {
            notification.hint(notify_rust::Hint::SuppressSound(true));
        }
        notification.action(
            "default",
            if japanese {
                "通知を開く"
            } else {
                "Open notifications"
            },
        );
    }

    let handle = notification.show().map_err(|error| error.to_string())?;
    #[cfg(windows)]
    if !test && !manual {
        let desktop = app.clone();
        let expected = remote.cloned();
        let _ = app.run_on_main_thread(move || {
            let remote = desktop.state::<ActiveRemote>();
            let current = remote.0.lock().unwrap().as_ref() == expected.as_ref();
            if current && !desktop.state::<DesktopAlerts>().stopped.load(Ordering::Acquire) {
                crate::desktop_menu::set_notification_badge(&desktop, true);
            }
        });
    }
    if let Some(key) = occurrence.filter(|key| key.len() <= 4096) {
        if !delivery.seen.iter().any(|seen| seen == key) {
            delivery.seen.push_back(key.into());
            if delivery.seen.len() > 512 {
                delivery.seen.pop_front();
            }
        }
    }
    // A notification manager can keep an unread banner alive indefinitely.
    // Bound the number of waiting activation handlers.
    let waiting = alerts.active_actions.fetch_add(1, Ordering::AcqRel);
    if waiting >= 16 {
        alerts.active_actions.fetch_sub(1, Ordering::Release);
    } else {
        let app = app.clone();
        let remote = remote.cloned();
        std::thread::spawn(move || {
            let activate = || {
                let main = app.clone();
                let remote = remote.clone();
                let _ = app.run_on_main_thread(move || {
                    if let Some(server) = remote {
                        let current = main.state::<ActiveRemote>();
                        let is_active = current.0.lock().unwrap().as_ref() == Some(&server);
                        if is_active {
                            crate::show_notifications(&main);
                        }
                    } else {
                        crate::show_local_notifications(&main);
                    }
                });
            };
            #[cfg(target_os = "windows")]
            let _ = handle.wait_for_response(|response: &notify_rust::NotificationResponse| {
                if matches!(
                    response,
                    notify_rust::NotificationResponse::Default
                        | notify_rust::NotificationResponse::Action(_)
                ) {
                    activate();
                }
            });
            #[cfg(not(target_os = "windows"))]
            handle.wait_for_action(|action| {
                if action == "default" {
                    activate();
                }
            });
            app.state::<DesktopAlerts>()
                .active_actions
                .fetch_sub(1, Ordering::Release);
        });
    }

    Ok(())
}

pub fn test(app: &AppHandle) -> Result<(), String> {
    let remote = app.state::<ActiveRemote>().0.lock().unwrap().clone();
    deliver(
        app,
        true,
        false,
        app.state::<Preferences>().language().japanese(),
        None,
        remote.as_ref(),
    )
}

fn occurrence(record: &Value) -> Option<String> {
    let id = record["notification_id"]
        .as_str()
        .or_else(|| record["id"].as_str())?;
    let snooze = record["details"]["snooze_until"]
        .as_array()
        .cloned()
        .unwrap_or_default();
    Some(json!([id, snooze]).to_string())
}

struct Source {
    base: Url,
    remote: Option<Url>,
}

impl Source {
    fn current(app: &AppHandle) -> Option<Self> {
        let active = app.state::<ActiveRemote>().0.lock().unwrap().clone();
        if let Some(server) = active {
            return Some(Self {
                base: connections::notification_base(&server),
                remote: Some(server),
            });
        }
        let companion = app.state::<CompanionOrigin>();
        let origin = companion.url.lock().unwrap();
        if !companion.verified.load(Ordering::Acquire) {
            return None;
        }
        Some(Self {
            base: origin.clone()?,
            remote: None,
        })
    }

    fn key(&self, occurrence: String) -> String {
        if self.remote.is_some() {
            let key = json!([self.base.as_str(), occurrence]).to_string();
            format!("{:x}", Sha256::digest(key.as_bytes()))
        } else {
            occurrence
        }
    }
}

pub fn check_source(app: &AppHandle) -> Result<bool, String> {
    let source =
        Source::current(app).ok_or("The local notification source is not available.")?;
    Ok(fetch_records(&source.base)?.is_some())
}

pub fn poll(app: AppHandle) {
    std::thread::spawn(move || {
        let alerts = app.state::<DesktopAlerts>();
        while !alerts.stopped.load(Ordering::Acquire) {
            if alerts.enabled() {
                if let Some(source) = Source::current(&app) {
                    poll_once(&app, &source);
                }
            }
            std::thread::sleep(Duration::from_secs(10));
        }
    });
}

fn fetch_records(base: &Url) -> Result<Option<Vec<Value>>, String> {
    let config_url = base.join("api/config").map_err(|error| error.to_string())?;
    let config = updates::json_response(config_url.as_str(), 1_048_576, 3)?;
    if config["notifications"]["enabled"] == false || config["notifications"]["web"] == false {
        return Ok(None);
    }
    let mut url = base
        .join("api/notifications")
        .map_err(|error| error.to_string())?;
    let lookahead = config["web"]["notification_lookahead"]
        .as_str()
        .or_else(|| config["notifications"]["lookahead"].as_str());
    if let Some(lookahead) = lookahead {
        url.query_pairs_mut().append_pair("lookahead", lookahead);
    }
    url.query_pairs_mut().append_pair("limit", "100");
    let response = updates::json_response(url.as_str(), 1_048_576, 3)?;
    let Value::Object(mut body) = response else {
        return Err("The server did not return a lifetxt notification list.".into());
    };
    match body.remove("records") {
        Some(Value::Array(records)) => Ok(Some(records)),
        _ => Err("The server did not return a lifetxt notification list.".into()),
    }
}

fn poll_once(app: &AppHandle, source: &Source) {
    let Ok(Some(records)) = fetch_records(&source.base) else {
        return;
    };
    let japanese = app.state::<Preferences>().language().japanese();
    for record in records {
        if let Some(key) = occurrence(&record) {
            let key = source.key(key);
            // A failed delivery stays eligible for a later poll.
            let _ = deliver(app, false, false, japanese, Some(&key), source.remote.as_ref());
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn occurrence_key_matches_the_browser_and_snooze_creates_a_new_occurrence() {
        assert_eq!(
            occurrence(&json!({"notification_id":"A:1","details":{"snooze_until":["later"]}})),
            Some(r#"["A:1",["later"]]"#.into())
        );
        assert_ne!(
            occurrence(&json!({"notification_id":"A:1"})),
            occurrence(&json!({"notification_id":"A:1","details":{"snooze_until":["later"]}}))
        );
    }

    #[test]
    fn remote_servers_and_deployments_have_independent_occurrences() {
        let key = occurrence(&json!({"notification_id":"A:1"})).unwrap();
        let source = |url| {
            let url = Url::parse(url).unwrap();
            Source {
                base: connections::notification_base(&url),
                remote: Some(url),
            }
        };
        let home = source("https://home/life/");
        assert_eq!(
            home.key(key.clone()),
            source("https://home/life/desk?lang=ja").key(key.clone())
        );
        assert_ne!(
            home.key(key.clone()),
            source("https://home/work/").key(key.clone())
        );
        assert_ne!(
            home.key(key.clone()),
            source("https://office/life/").key(key.clone())
        );
        assert_ne!(home.key(key.clone()), key);
    }
}
