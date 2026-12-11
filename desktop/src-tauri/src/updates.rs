use std::time::Duration;

use serde_json::{Value, json};
use tauri::AppHandle;

const RELEASES: &str = "https://github.com/Eruhitsuji/lifetxt/releases";
const LATEST_API: &str = "https://api.github.com/repos/Eruhitsuji/lifetxt/releases/latest";

pub fn json_response(url: &str, limit: u64, redirect_count: u32) -> Result<Value, String> {
    let target: ureq::http::Uri = url.parse().map_err(|_| "Invalid connection URL")?;
    let mut proxy = ureq::Proxy::try_from_env();
    let loopback = target.host().is_some_and(|host| {
        host.eq_ignore_ascii_case("localhost")
            || host
                .trim_matches(['[', ']'])
                .parse::<std::net::IpAddr>()
                .is_ok_and(|ip| ip.is_loopback())
    });
    if loopback
        || proxy
            .as_ref()
            .is_some_and(|proxy| proxy.is_no_proxy(&target))
    {
        proxy = None;
    } else if target.scheme_str() == Some("https") {
        // Use a protocol-specific HTTPS proxy before a generic ALL_PROXY.
        proxy = ["https_proxy", "HTTPS_PROXY"]
            .into_iter()
            .filter_map(|name| std::env::var(name).ok())
            .find_map(|value| ureq::Proxy::new(&value).ok())
            .or(proxy);
    }
    let tls = ureq::tls::TlsConfig::builder()
        .root_certs(ureq::tls::RootCerts::PlatformVerifier)
        .build();
    let agent: ureq::Agent = ureq::Agent::config_builder()
        .proxy(proxy)
        .tls_config(tls)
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
            "windows" => "MSI / setup.exe",
            "macos" => "DMG",
            "linux" => "DEB / RPM / AppImage",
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
