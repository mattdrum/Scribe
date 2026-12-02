//! SCRIBE core: decoder (and, in later modules, the renderer) shared by the
//! native conformance tests and the WASM viewer.
pub mod decode;
pub mod geom;
pub mod hershey;
pub mod maps;
pub mod r3d;
pub mod read;
pub mod schem;
pub mod stx;
pub mod view;

pub use view::{render_doc, render_with};

use std::sync::Mutex;

static INPUT: Mutex<Vec<u8>> = Mutex::new(Vec::new());
static EXTRA: Mutex<Vec<u8>> = Mutex::new(Vec::new());
static OUTPUT: Mutex<Vec<u8>> = Mutex::new(Vec::new());

/// Optional cached-template document. `n == 0` clears it.
#[no_mangle]
pub extern "C" fn scribe_extra(n: usize) -> *mut u8 {
    let mut buf = EXTRA.lock().unwrap();
    buf.clear();
    buf.resize(n, 0);
    buf.as_mut_ptr()
}

/// Reserve `n` bytes in the input buffer. The pointer stays valid until the next `scribe_in`.
#[no_mangle]
pub extern "C" fn scribe_in(n: usize) -> *mut u8 {
    let mut buf = INPUT.lock().unwrap();
    buf.clear();
    buf.resize(n, 0);
    buf.as_mut_ptr()
}

/// Decode and render the bytes previously written to `scribe_in`. Returns a pointer to
/// `u32` little-endian length followed by a UTF-8 JSON document. Valid until the next call.
#[no_mangle]
pub extern "C" fn scribe_view(n: usize, t_sec: f64, page: u32) -> *const u8 {
    let bytes = INPUT.lock().unwrap();
    let extra = EXTRA.lock().unwrap();
    let n = n.min(bytes.len());
    let view = render_with(&bytes[..n], &extra, t_sec, page);
    drop(extra);
    drop(bytes);
    let body = serde_json::json!({
        "svg": view.svg,
        "width": view.width,
        "height": view.height,
        "notices": view.notices,
        "audio": view.audio,
        "gpx": view.gpx,
        "spice": view.spice,
        "pages": view.pages,
        "timeline": view.timeline,
        "links": view.links,
    });
    let json = serde_json::to_vec(&body).unwrap_or_else(|_| b"{}".to_vec());
    let mut out = OUTPUT.lock().unwrap();
    out.clear();
    out.extend_from_slice(&(json.len() as u32).to_le_bytes());
    out.extend_from_slice(&json);
    out.as_ptr()
}

pub use decode::{decode, reject_reason, DecErr, Doc, Policy};
