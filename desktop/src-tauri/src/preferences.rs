use std::fs;
use std::io;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};

use serde::{Deserialize, Serialize, de::DeserializeOwned};

#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub enum StartupPage {
    #[default]
    Home,
    Desk,
    Planner,
    Capture,
}

impl StartupPage {
    pub const ALL: [Self; 4] = [Self::Home, Self::Desk, Self::Planner, Self::Capture];

    pub fn key(self) -> &'static str {
        match self {
            Self::Home => "home",
            Self::Desk => "desk",
            Self::Planner => "planner",
            Self::Capture => "capture",
        }
    }

    pub fn label(self) -> &'static str {
        match self {
            Self::Home => "Home",
            Self::Desk => "Desk",
            Self::Planner => "Planner",
            Self::Capture => "Capture",
        }
    }

    pub fn path(self) -> &'static str {
        match self {
            Self::Home => "/",
            Self::Desk => "/desk",
            Self::Planner => "/planner",
            Self::Capture => "/capture",
        }
    }
}

#[derive(Clone)]
pub struct Preferences {
    directory: Option<PathBuf>,
    writes: Arc<Mutex<()>>,
}

impl Preferences {
    pub fn new(directory: Option<PathBuf>) -> Self {
        Self {
            directory,
            writes: Arc::default(),
        }
    }

    pub fn language(&self) -> crate::language::Language {
        self.read_json("language.json")
    }

    pub fn set_language(&self, language: crate::language::Language) -> io::Result<()> {
        self.write_json("language.json", &language)
    }

    pub fn startup_page(&self) -> StartupPage {
        let key = self.read("startup-page");
        StartupPage::ALL
            .into_iter()
            .find(|page| page.key() == key.trim())
            .unwrap_or_default()
    }

    pub fn set_startup_page(&self, page: StartupPage) -> io::Result<()> {
        self.write("startup-page", page.key())
    }

    pub fn always_on_top(&self) -> bool {
        self.read("always-on-top").trim() == "true"
    }

    pub fn set_always_on_top(&self, enabled: bool) -> io::Result<()> {
        self.write("always-on-top", if enabled { "true" } else { "false" })
    }

    pub fn read_json<T: DeserializeOwned + Default>(&self, name: &str) -> T {
        serde_json::from_str(&self.read(name)).unwrap_or_default()
    }

    pub fn write_json(&self, name: &str, value: &impl Serialize) -> io::Result<()> {
        self.write(name, &serde_json::to_string(value)?)
    }

    pub fn reset_window_geometry(&self) -> io::Result<()> {
        self.write("window-geometry.json", "null")
    }

    fn read(&self, name: &str) -> String {
        self.directory
            .as_ref()
            .and_then(|directory| fs::read_to_string(directory.join(name)).ok())
            .unwrap_or_default()
    }

    fn write(&self, name: &str, value: &str) -> io::Result<()> {
        let _write = self.writes.lock().unwrap();
        let directory = self.directory.as_ref().ok_or_else(|| {
            io::Error::new(
                io::ErrorKind::NotFound,
                "desktop settings directory unavailable",
            )
        })?;
        fs::create_dir_all(directory)?;
        let path = directory.join(name);
        // Stage beside the destination so a failed write leaves its old value intact.
        let staged = path.with_extension(format!("{}.tmp", std::process::id()));
        let result = fs::write(&staged, value).and_then(|()| fs::rename(&staged, &path));
        if result.is_err() {
            let _ = fs::remove_file(staged);
        }
        result
    }
}

#[derive(Clone, Debug, Default, Deserialize, Serialize)]
#[serde(default)]
pub struct DesktopOptions {
    pub keep_in_tray: bool,
    pub alert_sound: bool,
    pub quiet_hours: Option<QuietHours>,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct QuietHours {
    pub start: u16,
    pub end: u16,
}

impl QuietHours {
    pub fn valid(&self) -> bool {
        self.start < 1440 && self.end < 1440 && self.start != self.end
    }

    pub fn contains(&self, minute: u16) -> bool {
        self.valid()
            && if self.start < self.end {
                (self.start..self.end).contains(&minute)
            } else {
                minute >= self.start || minute < self.end
            }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    #[test]
    fn quiet_hours_include_start_and_support_midnight() {
        let overnight = QuietHours {
            start: 1320,
            end: 420,
        };
        assert!(overnight.contains(0));
        assert!(overnight.contains(1320));
        assert!(!overnight.contains(420));
        assert!(!overnight.contains(600));
        let daytime = QuietHours {
            start: 480,
            end: 540,
        };
        assert!(daytime.contains(480));
        assert!(!daytime.contains(540));
        assert!(
            !QuietHours {
                start: 600,
                end: 600
            }
            .valid()
        );
    }

    #[test]
    fn defaults_when_the_settings_directory_is_unavailable() {
        let preferences = Preferences::new(None);
        assert_eq!(preferences.startup_page(), StartupPage::Home);
        assert!(!preferences.always_on_top());
        assert!(preferences.set_startup_page(StartupPage::Desk).is_err());
        assert!(preferences.set_always_on_top(true).is_err());
    }

    #[test]
    fn persists_independent_settings_and_defaults_for_invalid_values() -> io::Result<()> {
        let stamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let directory = std::env::temp_dir().join(format!(
            "lifetxt-desktop-preferences-{}-{stamp}",
            std::process::id()
        ));
        let preferences = Preferences::new(Some(directory.clone()));
        assert_eq!(preferences.startup_page(), StartupPage::Home);
        assert!(!preferences.always_on_top());

        preferences.set_always_on_top(true)?;
        for page in StartupPage::ALL {
            preferences.set_startup_page(page)?;
            let reopened = Preferences::new(Some(directory.clone()));
            assert_eq!(reopened.startup_page(), page);
            assert!(reopened.always_on_top());
        }

        preferences.set_always_on_top(false)?;
        assert!(!preferences.always_on_top());
        assert_eq!(preferences.startup_page(), StartupPage::Capture);
        fs::write(directory.join("startup-page"), "https://example.com/")?;
        assert_eq!(preferences.startup_page().path(), "/");
        assert_eq!(StartupPage::Desk.path(), "/desk");
        assert_eq!(StartupPage::Planner.path(), "/planner");
        assert_eq!(StartupPage::Capture.path(), "/capture");
        fs::remove_dir_all(directory)
    }
}
