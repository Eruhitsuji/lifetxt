use serde::{Deserialize, Serialize};
use tauri::{PhysicalPosition, PhysicalSize, WebviewWindow};

use crate::preferences::Preferences;

#[derive(Deserialize, Serialize)]
struct Geometry {
    x: i32,
    y: i32,
    width: u32,
    height: u32,
}

pub fn save(window: &WebviewWindow, preferences: &Preferences) {
    if window.is_minimized().unwrap_or(false)
        || window.is_maximized().unwrap_or(false)
        || window.is_fullscreen().unwrap_or(false)
    {
        return;
    }
    if let (Ok(position), Ok(size)) = (window.outer_position(), window.inner_size()) {
        let geometry = Geometry {
            x: position.x,
            y: position.y,
            width: size.width,
            height: size.height,
        };
        let _ = preferences.write_json("window-geometry.json", &geometry);
    }
}

pub fn restore(window: &WebviewWindow, preferences: &Preferences) {
    let Some(geometry): Option<Geometry> = preferences.read_json("window-geometry.json") else {
        return;
    };
    let monitors = window.available_monitors().unwrap_or_default();
    // Window coordinates are physical pixels, including monitors left of or
    // above the primary display.
    let contains = |monitor: &tauri::Monitor| {
        let area = monitor.work_area();
        let x = i64::from(area.position.x);
        let y = i64::from(area.position.y);
        (x..x + i64::from(area.size.width)).contains(&i64::from(geometry.x))
            && (y..y + i64::from(area.size.height)).contains(&i64::from(geometry.y))
    };
    let monitor = monitors
        .iter()
        .find(|monitor| contains(monitor))
        .cloned()
        .or_else(|| window.primary_monitor().ok().flatten())
        .or_else(|| monitors.into_iter().next());
    let Some(monitor) = monitor else {
        return;
    };
    let area = monitor.work_area();
    let size = PhysicalSize::new(
        geometry
            .width
            .max(320)
            .min(area.size.width.saturating_sub(24).max(1)),
        geometry
            .height
            .max(240)
            .min(area.size.height.saturating_sub(56).max(1)),
    );
    let _ = window.set_size(size);
    if contains(&monitor) {
        let right = area
            .position
            .x
            .saturating_add((area.size.width - size.width).saturating_sub(24) as i32);
        let bottom = area
            .position
            .y
            .saturating_add((area.size.height - size.height).saturating_sub(56) as i32);
        let _ = window.set_position(PhysicalPosition::new(
            geometry.x.clamp(area.position.x, right),
            geometry.y.clamp(area.position.y, bottom),
        ));
    } else {
        let _ = window.center();
    }
}
