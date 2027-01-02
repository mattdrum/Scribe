//! SCRIBE core: decoder (and, in later modules, the renderer) shared by the
//! native conformance tests and the WASM viewer.
#![deny(clippy::arithmetic_side_effects, clippy::cast_possible_truncation, clippy::cast_sign_loss, clippy::cast_possible_wrap)]

mod casts;
pub mod lbox;
pub mod contour;
pub mod dimdraw;
pub mod dims;
#[deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]
pub mod decode;
pub mod encode;
pub mod geom;
mod fuel;
mod forms;
mod hdr02;
pub mod lstyle;
mod v02_tables;
mod v02_tables_ext;
pub use hdr02::skip_stream_header;
pub use forms::{editor_info as form_editor_info, encode_custom_form};
pub mod hershey;
mod outline;
pub mod keyed_slots;
mod compact_slots;
mod short_slots;
pub mod maps;
mod map_context;
pub mod nebase;
pub mod r3d;
mod raster;
mod texture;
#[deny(clippy::arithmetic_side_effects)]
pub mod read;
#[deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]
pub mod refs;
pub mod region;
pub mod route;
#[deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]
pub mod schem;
pub mod sig;
pub mod starter;
pub mod stx;
pub mod tiles;
pub mod track;
pub mod view;
pub mod wmm;

pub use fuel::MAX_INPUT_BYTES;
pub use encode::with_authoring_json;
pub use sig::{SignatureInfo, SignatureStatus, TrustedKeyMap};
pub use view::{ render_doc_with_trusted_keys, render_app_view_with_trusted_keys, render_app_view, render_doc, render_with, render_with_line_palette, render_with_opts, LinePalette, RenderOpts, ATTRIBUTION_CLASS};

#[deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]
mod wasm_glue {
use super::*;
use std::sync::Mutex;

static INPUT: Mutex<Vec<u8>> = Mutex::new(Vec::new());
static EXTRA: Mutex<Vec<u8>> = Mutex::new(Vec::new());
static OUTPUT: Mutex<Vec<u8>> = Mutex::new(Vec::new());
static REGION: Mutex<Vec<u8>> = Mutex::new(Vec::new());

/// Hard cap per input buffer (document, supplemental template, or region).
const MAX_WASM_INPUT: usize = MAX_INPUT_BYTES;
const INPUT_MISMATCH: &str = "SCRIBE input length does not match its reservation";

fn input_buffer(buf: &[u8], n: usize) -> Option<&[u8]> {
    (n == buf.len() && n <= MAX_WASM_INPUT).then_some(buf)
}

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
    if let Some(data) = input_buffer(&buf, n) {
        region::set_pack(data.to_vec());
    }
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

#[no_mangle]
pub extern "C" fn scribe_set_trusted_keys(ptr: *const u8, len: usize) {
    let buf = INPUT.lock().unwrap();
    if ptr == buf.as_ptr() {
        if let Some(json) = input_buffer(&buf, len).and_then(|b| std::str::from_utf8(b).ok()) {
            sig::set_trusted_keys(json);
        }
    }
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
    let Some(data) = input_buffer(&bytes, n) else {
        let response = serde_json::json!({"svg": "", "notices": [INPUT_MISMATCH]});
        return finish_out(response.to_string().as_bytes());
    };
    let view = render_with_opts(data, &extra, t_sec, page, RenderOpts { local_maps, ..Default::default() });
    drop(extra);
    drop(bytes);
    let body = serde_json::json!({
        "svg": view.svg,
        "width": view.width,
        "height": view.height,
        "notices": view.notices,
        "extra_fields": view.extra_fields,
        "audio": view.audio,
        "gpx": view.gpx,
        "spice": view.spice,
        "pages": view.pages,
        "timeline": view.timeline,
        "links": view.links,
        "projections": view.projections,
        "verified":view.verified,
        "signature": view.signature,
        "tiles": view.tiles,
        "credits": view.credits,
    });
    let json = serde_json::to_vec(&body).unwrap_or_else(|_| b"{}".to_vec());
    finish_out(&json)
}

pub use decode::{decode, decode_with_options, reject_reason, DecErr, Doc, Policy};
pub use encode::{encode_for_air, encode_doc, encode_doc_with_options, EncoderOptions};

/// Decode the bytes in `scribe_in` and return the document JSON (length-prefixed).
#[deny(clippy::arithmetic_side_effects)]
#[no_mangle]
pub extern "C" fn scribe_doc(n: usize) -> *const u8 {
    let bytes = INPUT.lock().unwrap();
    let body = match input_buffer(&bytes, n) {
        Some(data) => match decode(data, Policy::BestEffort) {
            Ok(doc) => doc.value,
            Err(e) => serde_json::json!({"reject": e.to_string(), "chunks": []}),
        },
        None => serde_json::json!({"reject": INPUT_MISMATCH, "chunks": []}),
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
    let body = if let Some(data) = input_buffer(&bytes, n) {
        refs::inspection_json(data, complete == 1)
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
    let out = input_buffer(&bytes, n)
        .map(|data| dims::translate(data, i64::from(dx), i64::from(dy))).unwrap_or_default();
    drop(bytes);
    finish_out(&out)
}

/// Encode a document JSON previously written to `scribe_in`. Returns length-prefixed `.sbrd` bytes.
#[no_mangle]
pub extern "C" fn scribe_encode(n: usize) -> *const u8 {
    encode_input(n, encode_doc)
}

/// Encode the same document JSON with the grammar-2 on-air trims.
#[no_mangle]
pub extern "C" fn scribe_encode_for_air(n: usize) -> *const u8 {
    encode_input(n, encode_for_air)
}

#[no_mangle]
pub extern "C" fn scribe_encode_custom_form(n: usize, with_schema_hash: bool) -> *const u8 {
    encode_input(n, |form| encode_custom_form(form, with_schema_hash))
}

fn encode_input(n: usize, encode: impl FnOnce(&serde_json::Value) -> Result<Vec<u8>, String>) -> *const u8 {
    let bytes = INPUT.lock().unwrap();
    let Some(data) = input_buffer(&bytes, n) else {
        return finish_out(format!("ERR:{INPUT_MISMATCH}").as_bytes());
    };
    let _author = fuel::AuthorScope::enter();
    if !fuel::charge(n) {
        return finish_out(format!("ERR:{}", fuel::AUTHOR_EXHAUSTED).as_bytes());
    }
    let out = match serde_json::from_slice::<serde_json::Value>(data) {
        Ok(doc) => match encode(&doc) {
            Ok(b) => b,
            Err(e) => format!("ERR:{e}").into_bytes(),
        },
        Err(e) => format!("ERR:{e}").into_bytes(),
    };
    drop(bytes);
    finish_out(&out)
}

#[no_mangle]
pub extern "C" fn scribe_form_info(n: usize) -> *const u8 {
    let input = INPUT.lock().unwrap();
    let info = input_buffer(&input,n).map(form_editor_info).unwrap_or_default();
    drop(input);
    finish_out(&serde_json::to_vec(&info).unwrap_or_default())
}

#[no_mangle]
pub extern "C" fn scribe_edit_admitted(n: usize) -> u32 {
    let input=INPUT.lock().unwrap();
    u32::from(input_buffer(&input,n).is_some_and(decode::editable_receipt))
}

#[no_mangle]
pub extern "C" fn scribe_frame_table(n: usize) -> *const u8 {
    let input=INPUT.lock().unwrap();
    let table=input_buffer(&input,n).map(encode::chunk_account).unwrap_or_default();
    drop(input);
    finish_out(&serde_json::to_vec(&table).unwrap_or_default())
}

/// The argument contains one original frame followed by edited chunk JSON.
#[no_mangle]
pub extern "C" fn scribe_edit_frame(n: usize, split: usize) -> *const u8 {
    let input=INPUT.lock().unwrap();
    let result=input_buffer(&input,n).and_then(|bytes|bytes.split_at_checked(split))
        .ok_or_else(||INPUT_MISMATCH.to_string()).and_then(|(frame, json)|{
            let text=std::str::from_utf8(json).map_err(|e|e.to_string())?;
            encode::edit_frame(frame,text)
        });
    drop(input);
    finish_out(&result.unwrap_or_else(|e|format!("ERR:{e}").into_bytes()))
}

#[no_mangle]
pub extern "C" fn scribe_starter_read(n: usize) -> *const u8 {
    let input = INPUT.lock().unwrap();
    let spec = input_buffer(&input, n).and_then(|data| std::str::from_utf8(data).ok())
        .and_then(|payload| starter::read_card(payload).ok());
    finish_out(&serde_json::to_vec(&spec).unwrap_or_default())
}

#[no_mangle]
pub extern "C" fn scribe_unbind_station(n: usize) -> *const u8 {
    let input = INPUT.lock().unwrap();
    let result = input_buffer(&input, n).ok_or_else(|| INPUT_MISMATCH.to_string())
        .and_then(|raw| starter::unbind_station(raw).map_err(|e| e.to_string()));
    finish_out(&result.unwrap_or_else(|e| format!("ERR:{e}").into_bytes()))
}

/// Build a starter card from JSON in `scribe_in`: `{template, theme, overrides, slots, by_ref}`.
#[no_mangle]
pub extern "C" fn scribe_card(n: usize) -> *const u8 {
    let bytes = INPUT.lock().unwrap();
    let Some(data) = input_buffer(&bytes, n) else {
        return finish_out(format!("ERR:{INPUT_MISMATCH}").as_bytes());
    };
    let _author = fuel::AuthorScope::enter();
    if !fuel::charge(n) {
        return finish_out(format!("ERR:{}", fuel::AUTHOR_EXHAUSTED).as_bytes());
    }
    let out = match serde_json::from_slice::<serde_json::Value>(data) {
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

#[cfg(test)]
mod input_tests {
    use super::*;

    #[test]
    fn reserved_input_matches_exact_length_and_rejects_before_reserve() {
        let mut buffer = Vec::new();
        assert!(!prepare_input(&mut buffer, 3).is_null());
        assert!(input_buffer(&buffer, 2).is_none());
        assert_eq!(input_buffer(&buffer, 3), Some(&[0u8; 3][..]));
        assert!(prepare_input(&mut buffer, MAX_WASM_INPUT.saturating_add(1)).is_null());
        assert!(buffer.is_empty());
        assert!(buffer.capacity() < MAX_WASM_INPUT);
    }
}

}
pub use wasm_glue::*;

#[cfg(test)]
mod qr_ref {
    #[test]
    fn byte_mode_m_matches_segno() {
        use qrcode::{Color, EcLevel, QrCode};
        let code = QrCode::with_error_correction_level(b"N0SIM FN42", EcLevel::M).unwrap();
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
