use std::collections::BTreeMap;
use std::path::Path;
use std::sync::Mutex;

use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use tauri::{State, WebviewWindow};

use crate::preferences::Preferences;

type Design = BTreeMap<String, String>;
type Changes = BTreeMap<String, Option<String>>;
const MAX_DESIGN_BYTES: usize = 1024 * 1024;
const DESIGN_KEYS: &[&str] = &[
    "desk-layout",
    "desk-theme",
    "desk-display-mode",
    "desk-named-layouts",
    "desk-startup-layouts",
    "desk-folded-widgets",
    "desk-layout-editor",
    "desk-preview-guides",
    "desk-refresh-interval",
];

#[derive(Default)]
pub struct DeskDesign(pub Mutex<Option<String>>);

pub fn workspace_file(health: &Value, directory: &Path) -> Option<String> {
    let source_paths = health["paths"].as_array()?;
    if source_paths.is_empty() {
        return None;
    }
    let absolute = |value: &str| {
        let path = directory.join(value);
        path.canonicalize().unwrap_or(path)
    };
    let paths: Vec<_> = source_paths
        .iter()
        .map(|path| path.as_str().map(absolute))
        .collect::<Option<_>>()?;
    let writable = health["writable_path"].as_str().map(absolute);
    let config = health["config_path"].as_str().map(absolute);
    // Only the hash is stored on disk. Paths come from the child, never
    // from the WebView's IPC arguments. Relative paths use the child's cwd.
    let identity = json!([paths, writable, config, health["user"]]);
    let digest = Sha256::digest(identity.to_string());
    Some(format!("desk-design-{digest:x}.json"))
}

fn validate(window: &WebviewWindow) -> Result<(), String> {
    if window.label() != "main" || window.url().map_err(|err| err.to_string())?.path() != "/desk" {
        return Err("Desk design storage is available only in local Desk".into());
    }
    Ok(())
}

#[tauri::command]
pub fn load_desktop_desk_design(
    window: WebviewWindow,
    design: State<'_, DeskDesign>,
    preferences: State<'_, Preferences>,
) -> Result<Option<Design>, String> {
    validate(&window)?;
    Ok(design.0.lock().unwrap().as_deref().map(|name| {
        let mut values: Design = preferences.read_json(name);
        values.retain(|key, _| DESIGN_KEYS.contains(&key.as_str()));
        values
    }))
}

#[tauri::command]
pub fn save_desktop_desk_design(
    window: WebviewWindow,
    design: State<'_, DeskDesign>,
    preferences: State<'_, Preferences>,
    changes: Changes,
) -> Result<(), String> {
    validate(&window)?;
    if changes
        .keys()
        .any(|key| !DESIGN_KEYS.contains(&key.as_str()))
    {
        return Err("Unsupported Desk preference".into());
    }
    let file = design.0.lock().unwrap();
    let name = file.as_deref().ok_or("Workspace has no stable identity")?;
    let mut values: Design = preferences.read_json(name);
    for (key, value) in changes {
        match value {
            Some(value) => {
                values.insert(key, value);
            }
            None => {
                values.remove(&key);
            }
        }
    }
    if serde_json::to_vec(&values)
        .map_err(|err| err.to_string())?
        .len()
        > MAX_DESIGN_BYTES
    {
        return Err("Desk design exceeds the desktop storage limit".into());
    }
    preferences
        .write_json(name, &values)
        .map_err(|err| err.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn scope_is_independent_of_port_and_revision_but_not_workspace_or_user() {
        let first = json!({"paths":["/one/life.txt"],"user":"self","source_revision":"1"});
        let later =
            json!({"paths":["/one/life.txt"],"user":"self","source_revision":"2","port":123});
        let other = json!({"paths":["/two/life.txt"],"user":"self"});
        let other_user = json!({"paths":["/one/life.txt"],"user":"another"});
        assert_eq!(
            workspace_file(&first, Path::new("/")),
            workspace_file(&later, Path::new("/"))
        );
        assert_ne!(
            workspace_file(&first, Path::new("/")),
            workspace_file(&other, Path::new("/"))
        );
        assert_ne!(
            workspace_file(&first, Path::new("/")),
            workspace_file(&other_user, Path::new("/"))
        );
        assert!(workspace_file(&json!({"ok":true}), Path::new("/")).is_none());
        let relative = json!({"paths":["life.txt"]});
        assert_ne!(
            workspace_file(&relative, Path::new("/one")),
            workspace_file(&relative, Path::new("/two"))
        );
    }
}
