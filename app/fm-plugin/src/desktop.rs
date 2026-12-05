//! cpal output and input. The modem stays at 8 kHz; other device rates are resampled.

use std::sync::{mpsc, Arc, Mutex, OnceLock};
use std::time::Duration;

use cpal::traits::{DeviceTrait, HostTrait, StreamTrait};
use cpal::{SampleFormat, Stream, StreamConfig};
use scribe_fm::upsample;

use crate::{feed_capture, lock, play_pending, play_read, DevOut};

enum Cmd {
    Play,
    StartInput(Option<String>),
    StopInput,
}

static TX: OnceLock<Mutex<mpsc::Sender<Cmd>>> = OnceLock::new();

struct Pending {
    samples: Vec<f32>,
    pos: usize,
}

pub fn ensure() {
    static ONCE: OnceLock<()> = OnceLock::new();
    ONCE.get_or_init(|| {
        let (send, recv) = mpsc::channel();
        TX.set(Mutex::new(send)).ok();
        std::thread::spawn(move || audio_loop(recv));
    });
}

fn sender() -> &'static Mutex<mpsc::Sender<Cmd>> {
    TX.get().expect("audio thread")
}

pub fn nudge() {
    ensure();
    let _ = sender().lock().unwrap().send(Cmd::Play);
}

pub fn start_input(device: Option<String>) -> Result<(), String> {
    ensure();
    sender().lock().unwrap().send(Cmd::StartInput(device)).map_err(|e| e.to_string())
}

pub fn stop_input() {
    if TX.get().is_some() {
        let _ = sender().lock().unwrap().send(Cmd::StopInput);
    }
}

pub fn devices() -> DevOut {
    DevOut { inputs: device_names(true), outputs: device_names(false) }
}

fn device_names(input: bool) -> Vec<String> {
    let host = cpal::default_host();
    let list = if input { host.input_devices() } else { host.output_devices() };
    match list {
        Ok(iter) => iter.filter_map(|d| d.name().ok()).collect(),
        Err(_) => Vec::new(),
    }
}

fn audio_loop(recv: mpsc::Receiver<Cmd>) {
    let host = cpal::default_host();
    let pending = Arc::new(Mutex::new(Pending { samples: Vec::new(), pos: 0 }));
    let mut output: Option<(Stream, u32, u16)> = None;
    let mut input: Option<Stream> = None;
    loop {
        let cmd = recv.recv_timeout(Duration::from_millis(30));
        match cmd {
            Ok(Cmd::StartInput(device)) => match open_input(&host, device.as_deref()) {
                Ok(s) => input = Some(s),
                Err(e) => {
                    let mut state = lock();
                    state.stop_listen();
                    state.note(format!("Microphone: {e}"));
                }
            },
            Ok(Cmd::StopInput) => input = None,
            Ok(Cmd::Play) | Err(mpsc::RecvTimeoutError::Timeout) => {}
            Err(mpsc::RecvTimeoutError::Disconnected) => break,
        }
        let _ = &input;
        if !play_pending() && output.is_none() {
            continue;
        }
        if output.is_none() {
            match open_output(&host, pending.clone()) {
                Ok(o) => output = Some(o),
                Err(e) => {
                    lock().note(format!("Speaker: {e}"));
                    let mut dump = vec![0i16; 4096];
                    while play_read(&mut dump) > 0 {}
                    continue;
                }
            }
        }
        let Some((_, rate, _)) = &output else { continue };
        let rate = *rate;
        let mut chunk = vec![0i16; 1440];
        let n = play_read(&mut chunk);
        if n == 0 {
            continue;
        }
        let up = if rate == 8000 {
            chunk[..n].iter().map(|s| *s as f32 / 32768.0).collect::<Vec<_>>()
        } else {
            upsample(&chunk[..n], 8000, rate)
        };
        if let Ok(mut p) = pending.lock() {
            if p.pos > 0 && p.pos >= p.samples.len() {
                p.samples.clear();
                p.pos = 0;
            }
            p.samples.extend(up);
        }
    }
}

fn open_output(host: &cpal::Host, pending: Arc<Mutex<Pending>>) -> Result<(Stream, u32, u16), String> {
    let device = host.default_output_device().ok_or("No speaker. For a Digirig, select that USB sound device as the system output.")?;
    let supported = device.default_output_config().map_err(|e| e.to_string())?;
    let channels = supported.channels();
    let rate = supported.sample_rate().0;
    let config = StreamConfig {
        channels,
        sample_rate: supported.sample_rate(),
        buffer_size: cpal::BufferSize::Default,
    };
    let err = |e| eprintln!("SCRIBE FM output: {e}");
    let ch = channels.max(1) as usize;
    let stream = match supported.sample_format() {
        SampleFormat::F32 => {
            let pending = pending.clone();
            device.build_output_stream(
                &config,
                move |data: &mut [f32], _| fill(&pending, data, ch),
                err,
                None,
            )
        }
        SampleFormat::I16 => {
            let pending = pending.clone();
            device.build_output_stream(
                &config,
                move |data: &mut [i16], _| {
                    let mut tmp = vec![0f32; data.len()];
                    fill(&pending, &mut tmp, ch);
                    for (d, s) in data.iter_mut().zip(tmp) {
                        *d = (s * 32767.0) as i16;
                    }
                },
                err,
                None,
            )
        }
        SampleFormat::U16 => {
            let pending = pending.clone();
            device.build_output_stream(
                &config,
                move |data: &mut [u16], _| {
                    let mut tmp = vec![0f32; data.len()];
                    fill(&pending, &mut tmp, ch);
                    for (d, s) in data.iter_mut().zip(tmp) {
                        *d = (s * 32767.0 + 32768.0) as u16;
                    }
                },
                err,
                None,
            )
        }
        other => return Err(format!("unsupported output format {other:?}")),
    }
    .map_err(|e| e.to_string())?;
    stream.play().map_err(|e| e.to_string())?;
    Ok((stream, rate, channels))
}

fn fill(pending: &Mutex<Pending>, data: &mut [f32], channels: usize) {
    let Ok(mut p) = pending.lock() else { return };
    for frame in data.chunks_mut(channels) {
        let s = if p.pos < p.samples.len() {
            let v = p.samples[p.pos];
            p.pos += 1;
            v
        } else {
            0.0
        };
        for c in frame {
            *c = s;
        }
    }
}

fn open_input(host: &cpal::Host, name: Option<&str>) -> Result<Stream, String> {
    let device = match name.filter(|name| !name.is_empty()) {
        Some(name) => host.input_devices().map_err(|e| e.to_string())?
            .find(|device| device.name().ok().as_deref() == Some(name))
            .ok_or_else(|| format!("Audio input {name} is no longer available."))?,
        None => host.default_input_device().ok_or("No system audio input is available.")?,
    };
    let supported = device.default_input_config().map_err(|e| e.to_string())?;
    let channels = supported.channels().max(1);
    let rate = supported.sample_rate().0;
    let config = StreamConfig {
        channels,
        sample_rate: supported.sample_rate(),
        buffer_size: cpal::BufferSize::Default,
    };
    let err = |e| {
        let mut state = lock();
        state.stop_listen();
        state.note(format!("Audio input interrupted: {e}"));
    };
    let stream = match supported.sample_format() {
        SampleFormat::F32 => device.build_input_stream(
            &config,
            move |data: &[f32], _| capture_f32(data, channels, rate),
            err,
            None,
        ),
        SampleFormat::I16 => device.build_input_stream(
            &config,
            move |data: &[i16], _| {
                let mono: Vec<i16> = data.iter().step_by(channels as usize).copied().collect();
                feed_capture(&mono, rate as i32);
            },
            err,
            None,
        ),
        SampleFormat::U16 => device.build_input_stream(
            &config,
            move |data: &[u16], _| {
                let mono: Vec<i16> = data
                    .iter()
                    .step_by(channels as usize)
                    .map(|s| (*s as i32 - 32768) as i16)
                    .collect();
                feed_capture(&mono, rate as i32);
            },
            err,
            None,
        ),
        other => return Err(format!("unsupported input format {other:?}")),
    }
    .map_err(|e| e.to_string())?;
    stream.play().map_err(|e| e.to_string())?;
    Ok(stream)
}

fn capture_f32(data: &[f32], channels: u16, rate: u32) {
    let step = channels.max(1) as usize;
    let mono: Vec<i16> = data
        .iter()
        .step_by(step)
        .map(|s| (s.clamp(-1.0, 1.0) * 32767.0) as i16)
        .collect();
    feed_capture(&mono, rate as i32);
}
