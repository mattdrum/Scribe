//! Android plugin handle. Audio I/O is the Kotlin service; this only starts and stops it.

use tauri::{AppHandle, Manager, Runtime};
use tauri::plugin::PluginHandle;

pub struct Handle<R: Runtime>(pub PluginHandle<R>);

fn with_handle<R: Runtime, T>(app: &AppHandle<R>, f: impl FnOnce(&PluginHandle<R>) -> Result<T, String>) -> Result<T, String> {
    let state = app.try_state::<Handle<R>>().ok_or("The Android FM plugin is not registered.")?;
    f(&state.0)
}

pub fn play<R: Runtime>(app: &AppHandle<R>) -> Result<(), String> {
    with_handle(app, |h| h.run_mobile_plugin::<serde_json::Value>("play", ()).map(|_| ()).map_err(|e| e.to_string()))
}

pub fn start<R: Runtime>(app: &AppHandle<R>) -> Result<(), String> {
    with_handle(app, |h| h.run_mobile_plugin::<serde_json::Value>("startListen", ()).map(|_| ()).map_err(|e| e.to_string()))
}

pub fn stop<R: Runtime>(app: &AppHandle<R>) -> Result<(), String> {
    with_handle(app, |h| h.run_mobile_plugin::<serde_json::Value>("stopListen", ()).map(|_| ()).map_err(|e| e.to_string()))
}

pub fn export_document<R: Runtime>(app: &AppHandle<R>, name: String, bytes: String, mime: Option<String>) -> Result<bool, String> {
    #[derive(serde::Deserialize)]
    struct ExportResult { saved: bool }
    let mut payload = serde_json::json!({ "name": name, "bytes": bytes });
    if let Some(mime) = mime {
        payload["mime"] = serde_json::Value::String(mime);
    }
    with_handle(app, |h| {
        h.run_mobile_plugin::<ExportResult>("exportDocument", payload)
            .map(|result| result.saved).map_err(|e| e.to_string())
    })
}
