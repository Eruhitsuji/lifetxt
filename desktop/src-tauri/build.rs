fn main() {
    tauri_build::try_build(tauri_build::Attributes::new().app_manifest(
        tauri_build::AppManifest::new().commands(&[
            "desktop_alerts_enabled",
            "set_desktop_alerts_enabled",
            "send_desktop_alert",
            "load_desktop_desk_design",
            "save_desktop_desk_design",
            "desktop_settings_action",
            "desktop_window_action",
        ]),
    ))
    .expect("could not build desktop app manifest");
}
