//! Write a native raster (or the SVG) for the parity check against the WASM build.
//! RGBA files are `u32le width`, `u32le height`, then straight RGBA bytes.

use scribe_preview::{render_rgba, render_svg};
use std::env;
use std::fs;
use std::io::{self, Read};
use std::process::ExitCode;

fn read_input(path: &str) -> io::Result<Vec<u8>> {
    let limit = scribe_core::MAX_INPUT_BYTES;
    let file = fs::File::open(path)?;
    if file.metadata()?.len() > limit as u64 {
        return Err(io::Error::new(io::ErrorKind::InvalidData, "preview input exceeds the receive limit"));
    }
    let mut bytes = Vec::new();
    file.take((limit as u64).saturating_add(1)).read_to_end(&mut bytes)?;
    if bytes.len() > limit {
        return Err(io::Error::new(io::ErrorKind::InvalidData, "preview input exceeds the receive limit"));
    }
    Ok(bytes)
}

fn main() -> ExitCode {
    let mut args: Vec<String> = env::args().skip(1).collect();
    let svg = args.first().map(|s| s == "--svg").unwrap_or(false);
    if svg {
        args.remove(0);
    }
    if args.len() != 2 {
        eprintln!("usage: dump_rgba [--svg] <in.sbrd> <out>");
        return ExitCode::from(2);
    }
    let bytes = match read_input(&args[0]) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("{}: {e}", args[0]);
            return ExitCode::from(1);
        }
    };
    if svg {
        if let Err(e) = fs::write(&args[1], render_svg(&bytes)) {
            eprintln!("{e}");
            return ExitCode::from(1);
        }
        return ExitCode::SUCCESS;
    }
    let pic = match render_rgba(&bytes) {
        Ok(p) => p,
        Err(e) => {
            eprintln!("{e}");
            return ExitCode::from(1);
        }
    };
    let mut out = Vec::with_capacity(8 + pic.pixels.len());
    out.extend_from_slice(&pic.width.to_le_bytes());
    out.extend_from_slice(&pic.height.to_le_bytes());
    out.extend_from_slice(&pic.pixels);
    if let Err(e) = fs::write(&args[1], out) {
        eprintln!("{e}");
        return ExitCode::from(1);
    }
    eprintln!(
        "{} {}x{} {}",
        args[0],
        pic.width,
        pic.height,
        pic.pixels.len()
    );
    ExitCode::SUCCESS
}
