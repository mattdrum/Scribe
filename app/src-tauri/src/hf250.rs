//! File-buffer receive command for the native shell. No device or transmit API.
use base64::Engine;
use quill_hf250_rx::{receive_pcm16, Outcome, MAX_SAMPLES};
use serde::Serialize;

#[derive(Serialize)]
pub(crate) struct Reception {
    frame_base64: Option<String>,
    onset_sample: Option<usize>,
    attempts: u8,
    stage: String,
}

#[tauri::command]
pub(crate) async fn receive_hf250(
    iq_pcm16_base64: String,
    wire_bytes: u16,
    session: u16,
    source: u16,
) -> Result<Reception, String> {
    if !matches!(wire_bytes, 15 | 124) || iq_pcm16_base64.len() > (MAX_SAMPLES * 4).div_ceil(3) * 4
    {
        return Err("unsupported frame length or capture exceeds 26 seconds".into());
    }
    tauri::async_runtime::spawn_blocking(move || {
        let codec = base64::engine::general_purpose::STANDARD;
        let iq = codec
            .decode(iq_pcm16_base64)
            .map_err(|_| "invalid capture base64".to_owned())?;
        let Outcome {
            bytes,
            onset,
            stage,
            attempts,
        } = receive_pcm16(&iq, usize::from(wire_bytes), [session, source]);
        Ok(Reception {
            frame_base64: bytes.map(|v| codec.encode(v)),
            onset_sample: onset,
            attempts,
            stage: format!("{stage:?}"),
        })
    })
    .await
    .map_err(|e| e.to_string())?
}
