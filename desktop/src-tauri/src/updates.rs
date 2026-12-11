use std::time::Duration;

use serde_json::{Value, json};
use tauri::AppHandle;

const RELEASES: &str = "https://github.com/Eruhitsuji/lifetxt/releases";
const LATEST_API: &str = "https://api.github.com/repos/Eruhitsuji/lifetxt/releases/latest";

pub fn json_response(url: &str, limit: u64, redirect_count: u32) -> Result<Value, String> {
    let agent: ureq::Agent = ureq::Agent::config_builder()
        .timeout_global(Some(Duration::from_secs(5)))
        .max_redirects(redirect_count)
        .build()
        .into();
    let mut response = agent
        .get(url)
        .header("User-Agent", "lifetxt-desktop")
        .call()
        .map_err(|err| err.to_string())?;
    response
        .body_mut()
        .with_config()
        .limit(limit)
        .read_json()
        .map_err(|err| err.to_string())
}

pub fn check(app: &AppHandle) -> Result<Value, String> {
    let current = app.package_info().version.to_string();
    let latest = json_response(LATEST_API, 1_048_576, 0)?;
    let tag = latest["tag_name"]
        .as_str()
        .ok_or("The release has no version tag")?;
    let installed = version(&current).ok_or("The application version cannot be compared")?;
    let published = version(tag).ok_or("The published release version cannot be compared")?;
    Ok(json!({
        "current": current,
        "latest": tag,
        "available": published > installed,
        "installer": match std::env::consts::OS {
            "windows" => "MSI / NSIS",
            "macos" => "DMG",
            "linux" => "DEB / AppImage",
            _ => "Desktop installer",
        },
    }))
}

pub fn open_releases() -> Result<(), String> {
    open::that_detached(format!("{RELEASES}/latest")).map_err(|err| err.to_string())
}

fn version(value: &str) -> Option<[u64; 4]> {
    // Release tooling writes vX.Y.Z.N to GitHub and X.Y.Z+N to Tauri.
    let value = value.strip_prefix('v').unwrap_or(value).replace('+', ".");
    let mut version = [0; 4];
    let parts: Vec<_> = value.split('.').collect();
    if !(3..=4).contains(&parts.len()) {
        return None;
    }
    for (index, part) in parts.into_iter().enumerate() {
        if part.is_empty() || !part.bytes().all(|byte| byte.is_ascii_digit()) {
            return None;
        }
        version[index] = part.parse().ok()?;
    }
    Some(version)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn compares_lifetxt_subversions_numerically() {
        assert_eq!(version("v1.0.4.1"), version("1.0.4+1"));
        assert!(version("1.0.4.10") > version("1.0.4+2"));
        assert!(version("v1.0.5") > version("1.0.4+99"));
        assert!(version("v1.0.5-beta.1").is_none());
    }
}
