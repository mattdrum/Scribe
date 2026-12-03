use serde_json::{json, Value};
use tauri::{
    plugin::{Builder, PluginHandle, TauriPlugin},
    AppHandle, Manager, Runtime,
};

pub struct Documents<R: Runtime>(PluginHandle<R>);

pub fn init<R: Runtime>() -> TauriPlugin<R> {
    Builder::new("documents")
        .setup(|app, api| {
            let handle = api.register_android_plugin("org.scribe.fm", "DocumentPlugin")?;
            app.manage(Documents(handle));
            Ok(())
        })
        .build()
}

#[tauri::command]
pub async fn save_document<R: Runtime>(
    app: AppHandle<R>,
    name: String,
    mime: String,
    data: String,
) -> Result<Value, String> {
    app.state::<Documents<R>>()
        .0
        .run_mobile_plugin_async(
            "saveDocument",
            json!({ "name": name, "mime": mime, "data": data }),
        )
        .await
        .map_err(|e| e.to_string())
}

#[tauri::command]
pub async fn open_document<R: Runtime>(app: AppHandle<R>) -> Result<Value, String> {
    app.state::<Documents<R>>()
        .0
        .run_mobile_plugin_async("openDocument", ())
        .await
        .map_err(|e| e.to_string())
}
