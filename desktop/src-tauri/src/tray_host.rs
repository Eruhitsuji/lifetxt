use std::sync::{
    Mutex,
    atomic::{AtomicBool, Ordering},
};
use std::time::Duration;

use tauri::{AppHandle, Manager, WebviewWindow};
use zbus::connection::Builder;

#[derive(Default)]
pub struct TrayHost {
    state: Mutex<TrayState>,
    stopped: AtomicBool,
}

#[derive(Default)]
struct TrayState {
    available: bool,
    hidden: bool,
}

impl TrayState {
    fn observe(&mut self, available: bool) -> bool {
        self.available = available;
        !available && std::mem::take(&mut self.hidden)
    }
}

impl TrayHost {
    pub fn available(&self) -> bool {
        self.state.lock().unwrap().available
    }

    pub fn hide(&self, window: &WebviewWindow) -> bool {
        let mut state = self.state.lock().unwrap();
        if !state.available || window.hide().is_err() {
            return false;
        }
        state.hidden = true;
        true
    }

    pub fn shown(&self) {
        self.state.lock().unwrap().hidden = false;
    }

    pub fn stop(&self) {
        self.stopped.store(true, Ordering::Release);
    }
}

async fn probe(connection: &zbus::Connection) -> zbus::Result<bool> {
    let reply = connection
        .call_method(
            Some("org.kde.StatusNotifierWatcher"),
            "/StatusNotifierWatcher",
            Some("org.freedesktop.DBus.Properties"),
            "Get",
            &(
                "org.kde.StatusNotifierWatcher",
                "IsStatusNotifierHostRegistered",
            ),
        )
        .await?;
    let value: zbus::OwnedVariant = reply.body().deserialize()?;
    Ok(bool::try_from(value)?)
}

pub fn monitor(app: AppHandle) {
    std::thread::spawn(move || {
        let host = app.state::<TrayHost>();
        let mut connection = None;
        while !host.stopped.load(Ordering::Acquire) {
            let available = tauri::async_runtime::block_on(async {
                if connection.is_none() {
                    connection = Builder::session()
                        .method_timeout(Duration::from_secs(1))
                        .build()
                        .await
                        .ok();
                }
                match connection.as_ref() {
                    Some(bus) => probe(bus).await.unwrap_or_else(|error| {
                        // A missing watcher is normal. Reconnect if the bus
                        // itself closes so a session restart is recoverable.
                        if matches!(error, zbus::Error::InputOutput(_)) {
                            connection = None;
                        }
                        false
                    }),
                    None => false,
                }
            });
            if host.state.lock().unwrap().observe(available) {
                let restore_app = app.clone();
                let _ =
                    app.run_on_main_thread(move || crate::desktop_menu::show_main(&restore_app));
            }
            std::thread::sleep(Duration::from_secs(2));
        }
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn losing_the_host_restores_only_a_window_hidden_to_the_tray() {
        let mut tray = TrayState::default();
        assert!(!tray.observe(false));
        assert!(!tray.observe(true));
        assert!(tray.available);
        tray.hidden = true;
        assert!(!tray.observe(true));
        assert!(tray.hidden);
        assert!(tray.observe(false));
        assert!(!tray.hidden);
        assert!(!tray.available);
        assert!(!tray.observe(false));
    }
}
