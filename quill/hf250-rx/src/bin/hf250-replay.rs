//! File-only input. Each record contains LE u32 sample count, u16 wire length,
//! two u16 binding IDs and complex f64 LE samples. One result row per record.
use quill_hf250_rx::{receive, Policy, C, MAX_SAMPLES};
use std::{
    env,
    fs::File,
    io::{self, BufReader, Read},
    time::Instant,
};
fn cpu_ns() -> Option<u64> {
    std::fs::read_to_string("/proc/thread-self/schedstat")
        .ok()?
        .split_whitespace()
        .next()?
        .parse()
        .ok()
}
fn peak_kib() -> Option<u64> {
    let status = std::fs::read_to_string("/proc/self/status").ok()?;
    status
        .lines()
        .find_map(|line| line.strip_prefix("VmHWM:"))?
        .split_whitespace()
        .next()?
        .parse()
        .ok()
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = env::args().skip(1);
    let path = args
        .next()
        .ok_or("usage: hf250-replay FILE [stock|marker|dd|cascade]")?;
    let policy = match args.next().as_deref() {
        None | Some("cascade") => Policy::Cascade,
        Some("marker") => Policy::Marker,
        Some("dd") => Policy::Tracking,
        Some("stock") => Policy::Stock,
        _ => return Err("unknown policy".into()),
    };
    let timing = match args.next().as_deref() {
        Some("--timing") => true,
        None => false,
        _ => return Err("unknown option".into()),
    };
    let reader: Box<dyn Read> = if path == "-" {
        Box::new(io::stdin())
    } else {
        Box::new(File::open(path)?)
    };
    let mut r = BufReader::new(reader);
    loop {
        let mut h = [0u8; 10];
        if r.read(&mut h[..1])? == 0 {
            break;
        }
        r.read_exact(&mut h[1..])?;
        let n = u32::from_le_bytes(h[..4].try_into()?) as usize;
        if n > MAX_SAMPLES {
            return Err("capture exceeds the 26 s limit".into());
        }
        let wire = u16::from_le_bytes([h[4], h[5]]);
        let binding = [
            u16::from_le_bytes([h[6], h[7]]),
            u16::from_le_bytes([h[8], h[9]]),
        ];
        let mut buf = vec![0; n * 16];
        r.read_exact(&mut buf)?;
        let iq: Vec<_> = buf
            .chunks_exact(16)
            .map(|b| {
                C::new(
                    f64::from_le_bytes(b[..8].try_into().unwrap()),
                    f64::from_le_bytes(b[8..].try_into().unwrap()),
                )
            })
            .collect();
        let before = if timing { cpu_ns() } else { None };
        let start = Instant::now();
        let out = receive(&iq, usize::from(wire), binding, policy);
        let us = start.elapsed().as_micros();
        let cpu = before.and_then(|b| cpu_ns()?.checked_sub(b));
        let hex = out
            .bytes
            .as_deref()
            .unwrap_or_default()
            .iter()
            .map(|b| format!("{b:02x}"))
            .collect::<String>();
        print!(
            "{:?},{},{},{},{}",
            out.stage,
            out.attempts,
            out.onset.map_or(-1, |x| x as i64),
            us,
            hex
        );
        if timing {
            print!(
                ",{},{}",
                cpu.map(|n| n.to_string()).unwrap_or_default(),
                peak_kib().map(|n| n.to_string()).unwrap_or_default()
            );
        }
        println!();
    }
    Ok(())
}
