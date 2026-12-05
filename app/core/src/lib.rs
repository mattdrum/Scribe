//! SCRIBE core: decoder (and, in later modules, the renderer) shared by the
//! native conformance tests and the WASM viewer.
#![deny(clippy::cast_possible_truncation, clippy::cast_sign_loss, clippy::cast_possible_wrap)]

mod casts;
pub mod contour;
pub mod dimdraw;
pub mod dims;
#[deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]
pub mod decode;
pub mod encode;
pub mod geom;
mod fuel;
pub mod hershey;
pub mod keyed_slots;
mod compact_slots;
mod short_slots;
pub mod maps;
mod map_context;
pub mod nebase;
pub mod r3d;
mod raster;
#[deny(clippy::arithmetic_side_effects)]
pub mod read;
#[deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]
pub mod refs;
pub mod region;
pub mod route;
#[deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]
pub mod schem;
#[deny(clippy::arithmetic_side_effects)]
pub mod sig;
pub mod starter;
pub mod stx;
pub mod tiles;
pub mod track;
pub mod view;
pub mod wmm;

pub use view::{render_doc, render_with, render_with_opts, RenderOpts, ATTRIBUTION_CLASS};

#[deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]
mod wasm_glue {
use super::*;
use std::sync::Mutex;

static INPUT: Mutex<Vec<u8>> = Mutex::new(Vec::new());
static EXTRA: Mutex<Vec<u8>> = Mutex::new(Vec::new());
static OUTPUT: Mutex<Vec<u8>> = Mutex::new(Vec::new());
static REGION: Mutex<Vec<u8>> = Mutex::new(Vec::new());

/// Hard cap per input buffer (document, supplemental template, or region).
const MAX_WASM_INPUT: usize = 4_194_304;

#[deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]
fn prepare_input(buffer: &mut Vec<u8>, n: usize) -> *mut u8 {
    buffer.clear();
    if n > MAX_WASM_INPUT || buffer.try_reserve_exact(n).is_err() {
        return std::ptr::null_mut();
    }
    buffer.resize(n, 0);
    buffer.as_mut_ptr()
}

/// Host callers can screen lengths before copying or allocating.
#[no_mangle]
pub extern "C" fn scribe_input_max() -> usize {
    MAX_WASM_INPUT
}

/// Reserve `n` bytes for an optional REB1 regional pack. `n == 0` clears it.
/// Write the bytes, then call `scribe_region_commit`.
#[deny(clippy::arithmetic_side_effects)]
#[no_mangle]
pub extern "C" fn scribe_region(n: usize) -> *mut u8 {
    let mut buf = REGION.lock().unwrap();
    let ptr = prepare_input(&mut buf, n);
    if n == 0 { region::clear_pack(); }
    ptr
}

#[deny(clippy::arithmetic_side_effects)]
#[no_mangle]
pub extern "C" fn scribe_region_commit(n: usize) {
    let buf = REGION.lock().unwrap();
    let n = n.min(buf.len());
    region::set_pack(buf.get(..n).unwrap_or(&[]).to_vec());
}
#[deny(clippy::arithmetic_side_effects)]
#[no_mangle]
pub extern "C" fn scribe_extra(n: usize) -> *mut u8 {
    let mut buf = EXTRA.lock().unwrap();
    prepare_input(&mut buf, n)
}

/// Reserve `n` bytes in the input buffer. The pointer stays valid until the next `scribe_in`.
#[deny(clippy::arithmetic_side_effects)]
#[no_mangle]
pub extern "C" fn scribe_in(n: usize) -> *mut u8 {
    let mut buf = INPUT.lock().unwrap();
    prepare_input(&mut buf, n)
}

/// Decode and render the bytes previously written to `scribe_in`. Returns a pointer to
/// `u32` little-endian length followed by a UTF-8 JSON document. Valid until the next call.
#[deny(clippy::arithmetic_side_effects)]
#[no_mangle]
pub extern "C" fn scribe_view(n: usize, t_sec: f64, page: u32) -> *const u8 {
    app_view(n, t_sec, page, false)
}

/// Local map presentation for the interactive apps. The canonical renderer is
/// also used for exports and conformance, independently of network access.
#[deny(clippy::arithmetic_side_effects)]
#[no_mangle]
pub extern "C" fn scribe_app_view(n: usize, t_sec: f64, page: u32) -> *const u8 {
    app_view(n, t_sec, page, true)
}

#[deny(clippy::arithmetic_side_effects)]
fn app_view(n: usize, t_sec: f64, page: u32, local_maps: bool) -> *const u8 {
    let bytes = INPUT.lock().unwrap();
    let extra = EXTRA.lock().unwrap();
    let n = n.min(bytes.len());
    let view = render_with_opts(bytes.get(..n).unwrap_or(&[]), &extra, t_sec, page, RenderOpts { local_maps, ..Default::default() });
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
        "tiles": view.tiles,
        "credits": view.credits,
    });
    let json = serde_json::to_vec(&body).unwrap_or_else(|_| b"{}".to_vec());
    finish_out(&json)
}

pub use decode::{decode, reject_reason, DecErr, Doc, Policy};
pub use encode::encode_doc;

/// Decode the bytes in `scribe_in` and return the document JSON (length-prefixed).
#[deny(clippy::arithmetic_side_effects)]
#[no_mangle]
pub extern "C" fn scribe_doc(n: usize) -> *const u8 {
    let bytes = INPUT.lock().unwrap();
    let n = n.min(bytes.len());
    let body = match decode(bytes.get(..n).unwrap_or(&[]), Policy::BestEffort) {
        Ok(doc) => doc.value,
        Err(e) => serde_json::json!({"reject": e.to_string(), "chunks": []}),
    };
    drop(bytes);
    finish_out(&serde_json::to_vec(&body).unwrap_or_else(|_| b"{}".to_vec()))
}

/// Inspect a fully received object for its exact SCRIBE-ID1 and inert reference labels.
/// Uses the same length-prefixed JSON output as `scribe_doc`; a partial or invalid
/// input produces no digest, so it cannot be used as an authoring reference target.
#[deny(clippy::arithmetic_side_effects)]
#[no_mangle]
pub extern "C" fn scribe_refs(n: usize, complete: u32) -> *const u8 {
    let bytes = INPUT.lock().unwrap();
    let body = if n == bytes.len() {
        refs::inspection_json(&bytes, complete == 1)
    } else {
        refs::inspection_json(&[], false)
    };
    drop(bytes);
    finish_out(&serde_json::to_vec(&body).unwrap_or_else(|_| b"{}".to_vec()))
}

/// Translate an XOP 64 payload in `scribe_in` by `(dx, dy)` canvas units. Length-prefixed bytes.
#[no_mangle]
pub extern "C" fn scribe_dim_move(n: usize, dx: i32, dy: i32) -> *const u8 {
    let bytes = INPUT.lock().unwrap();
    let n = n.min(bytes.len());
    let out = dims::translate(bytes.get(..n).unwrap_or(&[]), dx as i64, dy as i64);
    drop(bytes);
    finish_out(&out)
}

/// Encode a document JSON previously written to `scribe_in`. Returns length-prefixed `.sbrd` bytes.
#[no_mangle]
pub extern "C" fn scribe_encode(n: usize) -> *const u8 {
    let bytes = INPUT.lock().unwrap();
    let n = n.min(bytes.len());
    let out = match serde_json::from_slice::<serde_json::Value>(bytes.get(..n).unwrap_or(&[])) {
        Ok(doc) => match encode_doc(&doc) {
            Ok(b) => b,
            Err(e) => format!("ERR:{e}").into_bytes(),
        },
        Err(e) => format!("ERR:{e}").into_bytes(),
    };
    drop(bytes);
    finish_out(&out)
}

/// Build a starter card from JSON in `scribe_in`: `{template, theme, overrides, slots, by_ref}`.
#[no_mangle]
pub extern "C" fn scribe_card(n: usize) -> *const u8 {
    let bytes = INPUT.lock().unwrap();
    let n = n.min(bytes.len());
    let out = match serde_json::from_slice::<serde_json::Value>(bytes.get(..n).unwrap_or(&[])) {
        Ok(spec) => match starter::card(&spec) {
            Ok(b) => b,
            Err(e) => format!("ERR:{e}").into_bytes(),
        },
        Err(e) => format!("ERR:{e}").into_bytes(),
    };
    drop(bytes);
    finish_out(&out)
}

#[deny(clippy::arithmetic_side_effects)]
fn finish_out(payload: &[u8]) -> *const u8 {
    let mut out = OUTPUT.lock().unwrap();
    out.clear();
    // The ABI has a fixed u32 length prefix. Do not publish a wrapped size.
    if let Ok(len) = u32::try_from(payload.len()) {
        out.extend_from_slice(&len.to_le_bytes());
        out.extend_from_slice(payload);
    } else {
        out.extend_from_slice(&0u32.to_le_bytes());
    }
    out.as_ptr()
}

}
pub use wasm_glue::*;

#[cfg(test)]
mod qr_ref {
    #[test]
    fn byte_mode_m_matches_segno() {
        use qrcode::{Color, EcLevel, QrCode};
        let code = QrCode::with_error_correction_level(b"K4MBD EM86", EcLevel::M).unwrap();
        let n = code.width();
        assert_eq!(n, 21);
        let dark = |x, y| code[(x, y)] == Color::Dark;
        // Finder patterns in the three corners: a real QR matrix, not a labelled box.
        for (ox, oy) in [(0, 0), (n - 7, 0), (0, n - 7)] {
            for y in 0..7 {
                for x in 0..7 {
                    let border = x == 0 || y == 0 || x == 6 || y == 6;
                    let core = (2..5).contains(&x) && (2..5).contains(&y);
                    assert_eq!(dark(ox + x, oy + y), border || core);
                }
            }
        }
    }
}
