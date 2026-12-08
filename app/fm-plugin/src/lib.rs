//! Desktop and Android glue for the SCRIBE FM bulletin.
//! The modem itself is `scribe-fm`. Android audio is the Kotlin service under `android/`.

use std::sync::{Mutex, OnceLock};

use base64::Engine;
use scribe_fm::{Event, Radio};
use serde::Serialize;
use tauri::{
    plugin::{Builder, TauriPlugin},
    Runtime,
};
#[cfg(target_os = "android")]
use tauri::Manager;

#[cfg(not(target_os = "android"))]
mod desktop;
#[cfg(target_os = "android")]
mod mobile;
#[cfg(target_os = "android")]
pub use mobile::export_document;

fn radio() -> &'static Mutex<Radio> {
    static R: OnceLock<Mutex<Radio>> = OnceLock::new();
    R.get_or_init(|| Mutex::new(Radio::new().expect("SCRIBE FM modem")))
}

fn lock() -> std::sync::MutexGuard<'static, Radio> {
    radio().lock().unwrap_or_else(|e| e.into_inner())
}

struct PlayQ {
    items: std::collections::VecDeque<i16>,
}

fn play_q() -> &'static Mutex<PlayQ> {
    static Q: OnceLock<Mutex<PlayQ>> = OnceLock::new();
    Q.get_or_init(|| Mutex::new(PlayQ { items: std::collections::VecDeque::new() }))
}

fn enqueue(pcm: Vec<i16>) {
    let mut q = play_q().lock().unwrap_or_else(|e| e.into_inner());
    q.items.extend(pcm);
}

/// Copy queued samples into `dst`. Returns how many were copied.
pub fn play_read(dst: &mut [i16]) -> usize {
    let mut q = play_q().lock().unwrap_or_else(|e| e.into_inner());
    let n = dst.len().min(q.items.len());
    for slot in dst.iter_mut().take(n) {
        *slot = q.items.pop_front().unwrap_or(0);
    }
    n
}

pub fn play_pending() -> bool {
    !play_q().lock().unwrap_or_else(|e| e.into_inner()).items.is_empty()
}

pub fn feed_capture(samples: &[i16], rate: i32) {
    let mut g = lock();
    g.feed(samples, rate.max(0) as u32);
    if let Some(pcm) = g.cw_if_due() {
        drop(g);
        enqueue(pcm);
        #[cfg(not(target_os = "android"))]
        desktop::nudge();
    }
}

#[cfg(target_os = "android")]
pub fn jni_feed(samples: &[i16], n: i32, rate: i32) {
    let n = n.max(0) as usize;
    let n = n.min(samples.len());
    feed_capture(&samples[..n], rate);
}

fn b64_decode(s: &str) -> Result<Vec<u8>, String> {
    base64::engine::general_purpose::STANDARD
        .decode(s.trim())
        .map_err(|e| format!("document is not base64: {e}"))
}

fn apply_opts(callsign: &str, cw: bool) {
    let mut g = lock();
    g.set_callsign(callsign);
    g.set_cw(cw);
}

#[derive(Serialize)]
struct AirOut {
    seconds: f64,
    frames: usize,
    data_frames: usize,
    parity_frames: usize,
    lead_symbols: u32,
}

#[tauri::command]
fn airtime(callsign: String, document_b64: String, mode: u8, parity: u8, lead_s: f64) -> Result<AirOut, String> {
    apply_opts(&callsign, true);
    let doc = if document_b64.is_empty() { Vec::new() } else { b64_decode(&document_b64)? };
    if doc.is_empty() {
        return Err("Open or draw a message first.".into());
    }
    let a = lock().airtime(&doc, mode, parity, lead_s)?;
    Ok(AirOut {
        seconds: a.seconds,
        frames: a.frames,
        data_frames: a.data_frames,
        parity_frames: a.parity_frames,
        lead_symbols: a.lead_symbols,
    })
}

#[tauri::command]
fn transmit<R: Runtime>(
    app: tauri::AppHandle<R>,
    callsign: String,
    document_b64: String,
    mode: u8,
    parity: u8,
    lead_s: f64,
    cw: bool,
) -> Result<String, String> {
    apply_opts(&callsign, cw);
    let doc = b64_decode(&document_b64)?;
    if doc.is_empty() {
        return Err("Open or draw a message first.".into());
    }
    let pcm = lock().bulletin_pcm(&doc, mode, parity, lead_s)?;
    let secs = pcm.len() as f64 / 8000.0;
    kick(&app, pcm)?;
    Ok(format!("On the air for {secs:.1} s. Hold the phone in place until it finishes."))
}

#[tauri::command]
fn transmit_text<R: Runtime>(app: tauri::AppHandle<R>, callsign: String, text: String, lead_s: f64, cw: bool) -> Result<String, String> {
    apply_opts(&callsign, cw);
    let pcm = lock().text_pcm(&text, lead_s)?;
    kick(&app, pcm)?;
    Ok("Rattlegram text is on the air.".into())
}

#[tauri::command]
fn level_test<R: Runtime>(app: tauri::AppHandle<R>, lead_s: f64) -> Result<String, String> {
    let pcm = lock().level_pcm(lead_s);
    kick(&app, pcm)?;
    Ok("Playing a 1500 Hz level-test tone. Adjust the radio until it is loud and clean, not splattering.".into())
}

#[tauri::command]
fn start_listen<R: Runtime>(app: tauri::AppHandle<R>, callsign: String, cw: bool) -> Result<String, String> {
    apply_opts(&callsign, cw);
    lock().start_listen()?;
    #[cfg(target_os = "android")]
    {
        if let Err(error) = mobile::start(&app) {
            lock().stop_listen();
            return Err(error);
        }
    }
    #[cfg(not(target_os = "android"))]
    {
        let _ = &app;
        desktop::start_input()?;
    }
    Ok("Listening.".into())
}

#[tauri::command]
fn stop_listen<R: Runtime>(app: tauri::AppHandle<R>) -> Result<(), String> {
    lock().stop_listen();
    #[cfg(target_os = "android")]
    mobile::stop(&app)?;
    #[cfg(not(target_os = "android"))]
    {
        let _ = &app;
        desktop::stop_input();
    }
    Ok(())
}

#[tauri::command]
fn end_session<R: Runtime>(app: tauri::AppHandle<R>) -> Result<String, String> {
    let cw = lock().end_session_pcm();
    #[cfg(target_os = "android")]
    mobile::stop(&app)?;
    #[cfg(not(target_os = "android"))]
    {
        desktop::stop_input();
    }
    if let Some(pcm) = cw {
        kick(&app, pcm)?;
        Ok("Session ended. Sending the CW identification.".into())
    } else {
        let _ = &app;
        Ok("Session ended.".into())
    }
}

#[derive(Serialize)]
struct ProgressOut {
    state: String,
    needed: usize,
    received: usize,
    rebuilt: usize,
    have: usize,
    slots: Vec<String>,
}

fn progress_out(p: &scribe_fm::ListenProgress) -> ProgressOut {
    ProgressOut {
        state: p.state.into(),
        needed: p.needed,
        received: p.received,
        rebuilt: p.rebuilt,
        have: p.have,
        slots: p.slots.iter().map(|s| s.to_string()).collect(),
    }
}

#[derive(Serialize)]
struct ListenOut {
    seq: u64,
    kind: String,
    text: String,
}

#[derive(Serialize)]
struct PollEvent {
    kind: String,
    call: String,
    text: String,
    #[serde(rename = "msgId")]
    msg_id: u8,
    b64: String,
    frames: String,
}

#[derive(Serialize)]
struct PollOut {
    listening: bool,
    level: f32,
    waterfall: Vec<u8>,
    frames: String,
    events: Vec<PollEvent>,
    playing: bool,
    listen: Vec<ListenOut>,
    #[serde(rename = "listenStatus")]
    listen_status: String,
    #[serde(rename = "listenProgress")]
    listen_progress: ProgressOut,
}

#[tauri::command]
fn poll() -> PollOut {
    let mut g = lock();
    if let Some(pcm) = g.cw_if_due() {
        drop(g);
        enqueue(pcm);
        #[cfg(not(target_os = "android"))]
        desktop::nudge();
        g = lock();
    }
    let events = g.take_events().into_iter().map(|e| match e {
        Event::Text { call, text } => PollEvent { kind: "text".into(), call, text, msg_id: 0, b64: String::new(), frames: String::new() },
        Event::Bulletin { call, msg_id, document, frames } => PollEvent {
            kind: "bulletin".into(),
            call,
            text: String::new(),
            msg_id,
            b64: base64::engine::general_purpose::STANDARD.encode(document),
            frames,
        },
        Event::Status { text } => PollEvent { kind: "status".into(), call: String::new(), text, msg_id: 0, b64: String::new(), frames: String::new() },
    }).collect();
    let listen = g.take_listen().into_iter().map(|e| ListenOut { seq: e.seq, kind: e.kind.into(), text: e.text }).collect();
    PollOut {
        listen,
        listen_status: g.listen_status().to_string(),
        listen_progress: progress_out(g.listen_progress()),
        listening: g.listening(),
        level: g.level(),
        waterfall: g.waterfall().to_vec(),
        frames: g.frame_line().to_string(),
        events,
        playing: play_pending(),
    }
}

#[derive(Serialize)]
struct DevOut {
    inputs: Vec<String>,
    outputs: Vec<String>,
}

#[tauri::command]
fn devices() -> DevOut {
    #[cfg(not(target_os = "android"))]
    {
        desktop::devices()
    }
    #[cfg(target_os = "android")]
    {
        DevOut { inputs: vec!["Phone microphone".into()], outputs: vec!["Phone speaker".into()] }
    }
}

fn kick<R: Runtime>(app: &tauri::AppHandle<R>, pcm: Vec<i16>) -> Result<(), String> {
    enqueue(pcm);
    #[cfg(target_os = "android")]
    {
        mobile::play(app)?;
    }
    #[cfg(not(target_os = "android"))]
    {
        let _ = app;
        desktop::nudge();
    }
    Ok(())
}

pub fn init<R: Runtime>() -> TauriPlugin<R> {
    Builder::new("scribefm")
        .invoke_handler(tauri::generate_handler![
            airtime,
            transmit,
            transmit_text,
            level_test,
            start_listen,
            stop_listen,
            end_session,
            poll,
            devices
        ])
        .setup(|app, api| {
            #[cfg(target_os = "android")]
            {
                let handle = api.register_android_plugin("org.scribe.fm", "FmPlugin")?;
                app.manage(mobile::Handle(handle));
            }
            #[cfg(not(target_os = "android"))]
            {
                let _ = (app, api);
                desktop::ensure();
            }
            Ok(())
        })
        .build()
}

/// The plain-English listen status line, for the Android foreground notification.
pub fn listen_status() -> String {
    lock().listen_status().to_string()
}
