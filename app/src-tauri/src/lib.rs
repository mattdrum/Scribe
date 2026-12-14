use std::fs::File;
use std::io::{self, Read};
use std::path::{Path, PathBuf};

fn has_extension(path: &Path, extension: &str) -> bool {
    path.extension()
        .and_then(|ext| ext.to_str())
        .is_some_and(|ext| ext.eq_ignore_ascii_case(extension))
}

fn launched_file() -> Option<PathBuf> {
    std::env::args().skip(1).find_map(|a| {
        let p = PathBuf::from(&a);
        if (has_extension(&p, "sbrd") || has_extension(&p, "scribe-bundle")) && p.is_file() {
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
    // Matches the ZIP envelope limit in card-bundle.mjs.
    let limit = if has_extension(&path, "scribe-bundle") {
        35 * 1024 * 1024
    } else {
        MAX_INPUT_BYTES
    };
    let file = File::open(path).map_err(|e| e.to_string())?;
    if file.metadata().map_err(|e| e.to_string())?.len() > limit {
        return Err("Input exceeds the SCRIBE receive limit.".into());
    }
    read_limited(file, limit).map(base64_encode).map(Some).map_err(|e| e.to_string())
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
}

fn base64_encode(bytes: Vec<u8>) -> String {
    use base64::Engine;
    base64::engine::general_purpose::STANDARD.encode(bytes)
}

#[tauri::command]
async fn save_android_document(app: tauri::AppHandle, name: String, bytes: String) -> Result<bool, String> {
    #[cfg(target_os = "android")]
    {
        const MAX_FILE: usize = 4_194_304;
        if bytes.is_empty() || bytes.len() > 4 * MAX_FILE.div_ceil(3) {
            return Err("Document exceeds the export size limit.".into());
        }
        tauri::async_runtime::spawn_blocking(move || tauri_plugin_scribefm::export_document(&app, name, bytes))
            .await.map_err(|e| e.to_string())?
    }
    #[cfg(not(target_os = "android"))]
    {
        let _ = (app, name, bytes);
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
