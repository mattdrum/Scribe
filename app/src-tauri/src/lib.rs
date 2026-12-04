use std::fs;
use std::path::PathBuf;

fn launched_file() -> Option<PathBuf> {
    std::env::args().skip(1).find_map(|a| {
        let p = PathBuf::from(&a);
        if p.extension().and_then(|e| e.to_str()) == Some("sbrd") && p.is_file() {
            Some(p)
        } else {
            None
        }
    })
}

#[tauri::command]
fn opened_file() -> Option<String> {
    launched_file().and_then(|p| fs::read(p).ok()).map(base64_encode)
}

fn base64_encode(bytes: Vec<u8>) -> String {
    use base64::Engine;
    base64::engine::general_purpose::STANDARD.encode(bytes)
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let builder = tauri::Builder::default().plugin(tauri_plugin_scribefm::init());
    #[cfg(target_os = "android")]
    let builder = builder.plugin(documents::init()).invoke_handler(tauri::generate_handler![
        opened_file, documents::open_document, documents::save_document
    ]);
    #[cfg(not(target_os = "android"))]
    let builder = builder.invoke_handler(tauri::generate_handler![opened_file]);
    builder
        .run(tauri::generate_context!())
        .expect("SCRIBE viewer");
}

#[cfg(target_os = "android")]
mod jni_fm;

#[cfg(target_os = "android")]
mod documents;
