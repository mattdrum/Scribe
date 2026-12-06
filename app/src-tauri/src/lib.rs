use std::fs::File;
use std::io::{self, Read};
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
fn desktop_workspace() -> bool {
    cfg!(not(any(target_os = "ios", target_os = "android")))
}

#[tauri::command]
fn opened_file() -> Result<Option<String>, String> {
    // Mirrors the receiver ABI cap. The WebView screens the resulting base64
    // again before decoding it; no complete over-limit file reaches either.
    const MAX_INPUT_BYTES: u64 = 4_194_304;
    let Some(path) = launched_file() else { return Ok(None) };
    let file = File::open(path).map_err(|e| e.to_string())?;
    if file.metadata().map_err(|e| e.to_string())?.len() > MAX_INPUT_BYTES {
        return Err("Input exceeds the SCRIBE receive limit.".into());
    }
    read_limited(file, MAX_INPUT_BYTES).map(base64_encode).map(Some).map_err(|e| e.to_string())
}

fn read_limited(mut reader: impl Read, max: u64) -> io::Result<Vec<u8>> {
    let max_size = usize::try_from(max).map_err(|_| io::Error::new(io::ErrorKind::InvalidInput, "Invalid receive limit"))?;
    let mut bytes = Vec::new();
    let mut window = [0u8; 8192];
    let mut admitted = reader.by_ref().take(max);
    loop {
        let n = match admitted.read(&mut window) {
            Ok(0) => break,
            Ok(n) => n,
            Err(e) if e.kind() == io::ErrorKind::Interrupted => continue,
            Err(e) => return Err(e),
        };
        let needed = bytes.len().saturating_add(n);
        if needed > bytes.capacity() {
            let cap = needed.max(bytes.capacity().saturating_mul(2)).min(max_size);
            bytes.try_reserve_exact(cap.saturating_sub(bytes.len())).map_err(io::Error::other)?;
        }
        bytes.extend_from_slice(&window[..n]);
    }
    // Probe for changes after the metadata check without extending the
    // allocation past the limit (e.g. if the file grew during the read).
    match reader.read_exact(&mut window[..1]) {
        Ok(()) => Err(io::Error::new(io::ErrorKind::InvalidData, "Input exceeds the SCRIBE receive limit.")),
        Err(e) if e.kind() == io::ErrorKind::UnexpectedEof => Ok(bytes),
        Err(e) => Err(e),
    }
}

#[cfg(test)]
mod handoff_tests {
    use super::*;

    #[test]
    fn bounded_reader_checks_exact_limit_and_one_past() {
        assert_eq!(read_limited(&b"abc"[..], 3).unwrap(), b"abc");
        assert_eq!(read_limited(&b"abcd"[..], 3).unwrap_err().kind(), io::ErrorKind::InvalidData);
    }

    #[test]
    fn android_export_keeps_scribe_documents_and_allows_local_form_json() {
        assert_eq!(android_export_mime(None).unwrap(), None);
        assert_eq!(android_export_mime(Some("application/vnd.scribe".into())).unwrap().as_deref(), Some("application/vnd.scribe"));
        assert_eq!(android_export_mime(Some("application/json".into())).unwrap().as_deref(), Some("application/json"));
        assert!(android_export_mime(Some("text/html".into())).is_err());
    }
}

fn base64_encode(bytes: Vec<u8>) -> String {
    use base64::Engine;
    base64::engine::general_purpose::STANDARD.encode(bytes)
}

fn android_export_mime(mime: Option<String>) -> Result<Option<String>, String> {
    match mime.as_deref() {
        None => Ok(None),
        Some("application/vnd.scribe") => Ok(Some("application/vnd.scribe".into())),
        Some("application/json") => Ok(Some("application/json".into())),
        Some(_) => Err("Unsupported document type.".into()),
    }
}

#[tauri::command]
async fn save_android_document(app: tauri::AppHandle, name: String, bytes: String, mime: Option<String>) -> Result<bool, String> {
    let mime = android_export_mime(mime)?;
    #[cfg(target_os = "android")]
    {
        const MAX_FILE: usize = 4_194_304;
        if bytes.is_empty() || bytes.len() > 4 * MAX_FILE.div_ceil(3) {
            return Err("Document exceeds the export size limit.".into());
        }
        tauri::async_runtime::spawn_blocking(move || tauri_plugin_scribefm::export_document(&app, name, bytes, mime))
            .await.map_err(|e| e.to_string())?
    }
    #[cfg(not(target_os = "android"))]
    {
        let _ = (app, name, bytes, mime);
        Err("The Android document provider is only available on Android.".into())
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_scribefm::init())
        .invoke_handler(tauri::generate_handler![opened_file, desktop_workspace, save_android_document])
        .run(tauri::generate_context!())
        .expect("SCRIBE viewer");
}

#[cfg(target_os = "android")]
mod jni_fm;
