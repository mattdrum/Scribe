//! Starter-pack template references (SPEC §31, ext 67).
//! A receiver with the pack expands the reference into the compiled template and its
//! field values. Without the pack the slot values are listed as text.

#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

use crate::keyed_slots::{self, Field, Value as WireValue};
use crate::encode::W;
use crate::decode::{self, Policy};
use crate::read::{crc16, R, ReadError};
use serde_json::{json, Value};
use std::collections::HashMap;
use std::io::Read;
use std::sync::OnceLock;

#[cfg(feature = "bundled-art")]
mod art;
#[cfg(test)]
#[path = "../build_support/python.rs"]
mod python;

const ROLES: [&str; 12] = [
    "bg", "paper", "ink", "muted", "accent", "accent2", "head", "headink", "line", "panel", "hilite", "shade",
];
const ROLE_SLOT0: u64 = 16;

const BANDS: [&str; 24] = [
    "2200 m", "630 m", "160 m", "80 m", "60 m", "40 m", "30 m", "20 m", "17 m", "15 m", "12 m", "10 m", "6 m", "4 m",
    "2 m", "1.25 m", "70 cm", "33 cm", "23 cm", "13 cm", "9 cm", "5 cm", "3 cm", "other",
];
const MODES: [&str; 36] = [
    "", "SSB", "CW", "FM", "AM", "FT8", "FT4", "RTTY", "PSK31", "JS8", "VARA HF", "VARA FM", "Packet", "APRS", "DMR",
    "D-STAR", "C4FM", "Olivia", "SSTV", "Hell", "Q65", "MSK144", "JT65", "WSPR", "Meshtastic", "LoRa", "Winlink",
    "Pactor", "FreeDV", "Digital", "USB", "LSB", "Echolink", "AllStar", "ARDOP", "Contestia",
];
const QSL_REQ: [&str; 8] = [
    "", "PSE QSL", "TNX QSL", "QSL via bureau", "QSL via LoTW", "eQSL", "QSL direct", "QSL via M0OXO",
];

struct Slot {
    id: u8,
    name: &'static str,
    typ: &'static str,
    label: &'static str,
}

const SLOTS: &[Slot] = &[
    Slot { id: 1, name: "call", typ: "str", label: "Call" },
    Slot { id: 2, name: "name", typ: "str", label: "Name" },
    Slot { id: 3, name: "qth", typ: "str", label: "QTH" },
    Slot { id: 4, name: "grid", typ: "grid", label: "Grid" },
    Slot { id: 5, name: "date", typ: "date", label: "Date" },
    Slot { id: 6, name: "utc", typ: "utc", label: "UTC" },
    Slot { id: 7, name: "band", typ: "band", label: "Band" },
    Slot { id: 8, name: "mode", typ: "mode", label: "Mode" },
    Slot { id: 9, name: "rst_s", typ: "rst", label: "RST sent" },
    Slot { id: 10, name: "rst_r", typ: "rst", label: "RST rcvd" },
    Slot { id: 11, name: "freq", typ: "freq", label: "Frequency MHz" },
    Slot { id: 12, name: "their_call", typ: "str", label: "To radio" },
    Slot { id: 13, name: "their_grid", typ: "grid", label: "Their grid" },
    Slot { id: 14, name: "their_name", typ: "str", label: "Their name" },
    Slot { id: 15, name: "park_ref", typ: "str", label: "Park" },
    Slot { id: 16, name: "summit_ref", typ: "str", label: "Summit" },
    Slot { id: 17, name: "iota_ref", typ: "str", label: "IOTA" },
    Slot { id: 18, name: "satellite", typ: "str", label: "Satellite" },
    Slot { id: 19, name: "power_w", typ: "uint", label: "Power W" },
    Slot { id: 20, name: "snr", typ: "snr", label: "SNR dB" },
    Slot { id: 21, name: "qsl_via", typ: "str", label: "QSL via" },
    Slot { id: 22, name: "greeting", typ: "str", label: "Greeting" },
    Slot { id: 23, name: "message", typ: "str", label: "Message" },
    Slot { id: 24, name: "event", typ: "str", label: "Event" },
    Slot { id: 25, name: "venue", typ: "str", label: "Venue" },
    Slot { id: 26, name: "contest", typ: "str", label: "Contest" },
    Slot { id: 27, name: "exch_s", typ: "str", label: "Exchange sent" },
    Slot { id: 28, name: "exch_r", typ: "str", label: "Exchange rcvd" },
    Slot { id: 29, name: "dxcc", typ: "str", label: "Country" },
    Slot { id: 30, name: "operator", typ: "str", label: "Operator" },
    Slot { id: 31, name: "year", typ: "uint", label: "Year" },
    Slot { id: 32, name: "rig_text", typ: "str", label: "Rig" },
    Slot { id: 33, name: "ant_text", typ: "str", label: "Antenna" },
    Slot { id: 34, name: "qsos", typ: "qsos", label: "QSOs" },
    Slot { id: 35, name: "max_el", typ: "uint", label: "Max elevation" },
    Slot { id: 36, name: "sat_mode", typ: "str", label: "Sat mode" },
    Slot { id: 37, name: "uplink", typ: "freq", label: "Uplink MHz" },
    Slot { id: 38, name: "downlink", typ: "freq", label: "Downlink MHz" },
    Slot { id: 39, name: "score", typ: "uint", label: "Score" },
    Slot { id: 40, name: "qso_num", typ: "uint", label: "QSO number" },
    Slot { id: 41, name: "url", typ: "str", label: "URL" },
    Slot { id: 42, name: "sota_pts", typ: "uint", label: "SOTA points" },
    Slot { id: 43, name: "elev_m", typ: "uint", label: "Elevation m" },
    Slot { id: 44, name: "qsl_req", typ: "qslreq", label: "QSL request" },
    Slot { id: 45, name: "tagline", typ: "str", label: "Tagline" },
    Slot { id: 46, name: "club", typ: "str", label: "Club" },
    Slot { id: 47, name: "heard", typ: "str", label: "Heard" },
    Slot { id: 48, name: "pass_utc", typ: "utc", label: "Pass UTC" },
];

fn slot_of(id: u8) -> Option<&'static Slot> {
    SLOTS.iter().find(|s| s.id == id)
}

fn registry() -> &'static Value {
    static REGISTRY: OnceLock<Value> = OnceLock::new();
    REGISTRY.get_or_init(|| serde_json::from_str(include_str!("../../../spec/library/slot-registry-v1.json"))
        .expect("slot registry v1"))
}

fn registry_slots() -> &'static [Value] {
    registry()["slots"].as_array().expect("slot list")
}

fn enum_type(typ: &str) -> Option<u64> {
    match typ {
        "band" => Some(5),
        "mode" => Some(6),
        "enum" => Some(15),
        "section" => Some(26),
        "equip" => Some(32),
        _ => None,
    }
}

fn valid_call(s: &str) -> bool {
    !s.is_empty() && s.bytes().all(|b| b.is_ascii_uppercase() || b.is_ascii_digit() || b == b'/')
}

fn read_text(r: &mut R, keyed: bool) -> Result<String, ReadError> {
    if !keyed {
        let bytes = crate::compact_slots::tagged_bytes(r)?;
        return match utf8(&bytes) {
            Err(e) if e.0 == "invalid UTF-8 slot" => Ok(hex(&bytes)),
            text => text,
        };
    }
    let size = usize::try_from(r.u()?).map_err(|_| ReadError("string length".into()))?;
    utf8(r.raw(size)?)
}

fn utf8(data: &[u8]) -> Result<String, ReadError> {
    if !crate::fuel::charge(data.len().saturating_mul(2)) {
        return Err(ReadError(crate::fuel::EXHAUSTED.into()));
    }
    std::str::from_utf8(data).map(str::to_owned).map_err(|_| ReadError("invalid UTF-8 slot".into()))
}

#[derive(Clone, PartialEq)]
enum SlotVal {
    Index(u64),
    Text(String),
    Qsos(Vec<Qso>),
}

#[derive(Clone, PartialEq)]
struct Qso {
    call: String,
    utc: String,
    band: String,
    mode: String,
    rst_s: String,
    rst_r: String,
}

struct TplRef {
    template: u64,
    received: Vec<(u64, String, bool)>,
    style: Option<u64>,
    switches: Vec<(u64, u64)>,
    lib_version: Option<u64>,
    header_ext: Vec<(u64, String)>,
    theme: Option<u64>,
    overrides: Vec<(usize, u8, u8, u8)>,
    slots: HashMap<String, SlotVal>,
    pack_id: u64,
}

struct Pack {
    compiled: HashMap<(u64, u64), Value>,
    templates: HashMap<u64, Template>,
}

struct Template {
    default_theme: u64,
    fields: Vec<String>,
    places: Vec<String>,
}

fn manifest() -> &'static Value {
    static M: OnceLock<Value> = OnceLock::new();
    M.get_or_init(|| serde_json::from_str(include_str!("../../../spec/starter/starter-pack-v1.json")).expect("starter manifest"))
}

fn pack() -> Result<&'static Pack, &'static str> {
    static P: OnceLock<Result<Pack, String>> = OnceLock::new();
    pack_cached(&P)
}

fn pack_cached(cache: &OnceLock<Result<Pack, String>>) -> Result<&Pack, &str> {
    cache.get_or_init(|| crate::fuel::with_bundled_assets(load_bundled_pack))
        .as_ref().map_err(String::as_str)
}

fn load_bundled_pack() -> Result<Pack, String> {
    // This path can read only the immutable asset compiled into this executable.
    const RAW: &[u8] = include_bytes!("../../../spec/starter/starter-pack-v1.sbtp");
    const MAX_BODY: usize = 512 * 1024; // current body: 265,120 bytes
    const MAX_PLUS_ONE: u64 = 512 * 1024 + 1;
    const MAX_ENTRIES: usize = 512; // current asset: 364 entries
    let raw = RAW.strip_prefix(b"SBTP\x01").ok_or("invalid bundled starter pack magic")?;
    let mut r = R::new(raw);
    if r.u().map_err(|e| e.0)? != 1 { return Err("unexpected bundled starter pack id".into()); }
    let compressed = raw.get(r.p..).ok_or("invalid bundled starter pack offset")?;
    let mut stream = brotli::Decompressor::new(compressed, 4096).take(MAX_PLUS_ONE);
    let mut body = Vec::new();
    stream.read_to_end(&mut body).map_err(|e| e.to_string())?;
    if body.len() > MAX_BODY { return Err("bundled starter pack exceeds its build asset cap".into()); }
    let mut r = R::new(&body);
    let n = r.size().map_err(|e| e.0)?;
    if n == 0 || n > MAX_ENTRIES { return Err("invalid bundled starter pack count".into()); }
    let mut compiled = HashMap::new();
    for _ in 0..n {
        let tid = r.u().map_err(|e| e.0)?;
        let thid = r.u().map_err(|e| e.0)?;
        let len = r.size().map_err(|e| e.0)?;
        let chunk = r.raw(len).map_err(|e| e.0)?;
        // The generic decoder may recover a good prefix; a cached entry may not.
        let mut frame = R::new(chunk);
        if frame.u8().map_err(|e| e.0)? & 0x7f != b'T' {
            return Err(format!("wrong bundled chunk for {tid} theme {thid}"));
        }
        let payload_len = frame.size().map_err(|e| e.0)?;
        frame.raw(payload_len).map_err(|e| e.0)?;
        frame.raw(2).map_err(|e| e.0)?;
        if frame.more() { return Err(format!("trailing bundled chunk for {tid} theme {thid}")); }
        let mut wrapped = vec![1, 0, 1];
        wrapped.extend_from_slice(chunk);
        let doc = decode::decode(&wrapped, Policy::Reject).map_err(|e| e.to_string())?.value;
        let empty = |key| doc.get(key).and_then(Value::as_array).is_some_and(Vec::is_empty);
        if !empty("warnings") || !empty("undecodable") {
            return Err(format!("incomplete bundled template {tid} theme {thid}"));
        }
        let t = doc.get("chunks").and_then(Value::as_array).and_then(|cs| match cs.as_slice() {
            [t] if t.get("type").and_then(Value::as_str) == Some("T") => Some(t),
            _ => None,
        }).ok_or_else(|| format!("missing bundled template {tid} theme {thid}"))?;
        if compiled.insert((tid, thid), t.clone()).is_some() {
            return Err(format!("duplicate bundled template {tid} theme {thid}"));
        }
    }
    if r.more() { return Err("trailing data in bundled starter pack".into()); }

    let mf = manifest();
    let mut templates = HashMap::new();
    for t in mf.get("templates").and_then(Value::as_array).ok_or("missing bundled templates")? {
        let id = t.get("id").and_then(Value::as_u64).ok_or("missing bundled template id")?;
        let fields = t.get("fields").and_then(Value::as_array).ok_or("missing bundled template fields")?
            .iter().map(|f| f.as_str().map(str::to_owned).ok_or("invalid bundled template field"))
            .collect::<Result<Vec<_>, _>>()?;
        let places = t.get("slots").and_then(Value::as_array).ok_or("missing template slots")?
            .iter().filter_map(Value::as_str).map(str::to_owned).collect();
        let default_theme = t.get("default_theme").and_then(Value::as_u64).unwrap_or(1);
        if !compiled.contains_key(&(id, default_theme)) || templates.insert(id, Template { default_theme, fields, places }).is_some() {
            return Err(format!("missing default theme or duplicate bundled template {id}"));
        }
    }
    if templates.is_empty() || compiled.keys().any(|(id, _)| !templates.contains_key(id)) {
        return Err("bundled template manifest does not match pack".into());
    }
    Ok(Pack { compiled, templates })
}

fn dec_rst(n: u64) -> Result<String, ReadError> {
    if n >= 2000 {
        let v = i128::from(n).checked_sub(2099).ok_or_else(|| ReadError("RST outside range".into()))?;
        Ok(format!("{v:+03}"))
    } else if n < 1000 {
        Ok(format!("{n:03}"))
    } else {
        Ok(format!("{:02}", n.checked_sub(1000).ok_or_else(|| ReadError("RST outside range".into()))?))
    }
}

fn date_from_days(mut days: i64) -> Result<String, ReadError> {
    let bad = || ReadError("template date outside range".into());
    let mut y = days.div_euclid(146097).checked_mul(400)
        .and_then(|years| years.checked_add(2020)).ok_or_else(bad)?;
    days = days.rem_euclid(146097);
    loop {
        let diy = if y % 4 == 0 && (y % 100 != 0 || y % 400 == 0) { 366 } else { 365 };
        if days < diy { break; }
        days = days.checked_sub(diy).ok_or_else(bad)?;
        y = y.checked_add(1).ok_or_else(bad)?;
    }
    let leap = y % 4 == 0 && (y % 100 != 0 || y % 400 == 0);
    let md = [31, if leap { 29 } else { 28 }, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    let mut m = 1u8;
    for dim in md {
        if days < dim { break; }
        days = days.checked_sub(dim).ok_or_else(bad)?;
        m = m.checked_add(1).ok_or_else(bad)?;
    }
    let d = days.checked_add(1).ok_or_else(bad)?;
    Ok(format!("{y:04}-{m:02}-{d:02}"))
}

const GRID4_COUNT: u64 = 18 * 18 * 10 * 10;
const GRID_SUB_COUNT: u64 = 24 * 24;
const GRID6_COUNT: u64 = GRID4_COUNT * GRID_SUB_COUNT;
const GRID8_START: u64 = GRID4_COUNT + GRID6_COUNT;
const GRID_LIMIT: u64 = GRID8_START + GRID6_COUNT * 100;

fn grid_to_int(g: &str) -> Option<u64> {
    let offset = match g.len() {
        4 => 0,
        6 => GRID4_COUNT,
        8 => GRID8_START,
        _ => return None,
    };
    let digits = [(b'A', 18), (b'A', 18), (b'0', 10), (b'0', 10),
                  (b'A', 24), (b'A', 24), (b'0', 10), (b'0', 10)];
    let mut n = 0u64;
    for (byte, (base, radix)) in g.bytes().zip(digits) {
        let digit = byte.to_ascii_uppercase().checked_sub(base)?;
        if digit >= radix { return None; }
        n = n.checked_mul(u64::from(radix))?.checked_add(u64::from(digit))?;
    }
    offset.checked_add(n)
}

fn int_to_grid(n: u64) -> Result<String, ReadError> {
    if n >= GRID_LIMIT {
        return Err(ReadError("template grid is outside its defined range".into()));
    }
    let (g6, fine) = if let Some(g8) = n.checked_sub(GRID8_START) {
        (Some(g8 / 100), Some(g8 % 100))
    } else {
        (n.checked_sub(GRID4_COUNT), None)
    };
    let (n4, sub) = match g6 {
        Some(g6) => (g6 / GRID_SUB_COUNT, Some(g6 % GRID_SUB_COUNT)),
        None => (n, None),
    };
    let letter = |base: u8, n: u64| {
        u8::try_from(n).ok().and_then(|n| base.checked_add(n))
            .map(char::from).ok_or_else(|| ReadError("template grid letter does not fit".into()))
    };
    let s2 = n4 % 10;
    let n4 = n4 / 10;
    let s1 = n4 % 10;
    let n4 = n4 / 10;
    let f2 = n4 % 18;
    let f1 = n4 / 18;
    let mut out = format!("{}{}{s1}{s2}", letter(b'A', f1)?, letter(b'A', f2)?);
    if let Some(sub) = sub {
        out.push(letter(b'a', sub / 24)?);
        out.push(letter(b'a', sub % 24)?);
    }
    if let Some(fine) = fine {
        out.push_str(&format!("{fine:02}"));
    }
    Ok(out)
}

fn freq_text(n: u64) -> String {
    let mut s = format!("{:.4}", n as f64 / 10000.0);
    if s.ends_with('0') { s.pop(); }
    s
}

const BAND_OTHER: usize = BANDS.len() - 1;

fn dec_value(r: &mut R, typ: &str, keyed: bool) -> Result<SlotVal, ReadError> {
    Ok(match typ {
        "str" => SlotVal::Text(read_text(r, keyed)?),
        "grid" => SlotVal::Text(int_to_grid(r.u()?)?),
        "date" => SlotVal::Text(date_from_days(r.i()?)?),
        "utc" => {
            let n = r.u()?;
            SlotVal::Text(format!("{:02}{:02}", n / 60, n % 60))
        }
        "band" => {
            let i = r.size()?;
            if i == BAND_OTHER { SlotVal::Text(read_text(r, keyed)?) } else { SlotVal::Text(BANDS.get(i).copied().unwrap_or("other").into()) }
        }
        "mode" => {
            let i = r.size()?;
            if i == 0 { SlotVal::Text(read_text(r, keyed)?) } else { SlotVal::Text(MODES.get(i).copied().unwrap_or("").into()) }
        }
        "rst" => SlotVal::Text(dec_rst(r.u()?)?),
        "snr" => SlotVal::Text(format!("{:+03}", r.s()?)),
        "freq" => SlotVal::Text(freq_text(r.u()?)),
        "uint" => SlotVal::Text(r.u()?.to_string()),
        "qslreq" => {
            let i = r.size()?;
            SlotVal::Text(QSL_REQ.get(i).copied().unwrap_or("").into())
        }
        "qsos" => {
            let n = r.size()?;
            let mut rows = Vec::new();
            for _ in 0..n {
                let call = read_text(r, keyed)?;
                let utc = match dec_value(r, "utc", keyed)? { SlotVal::Text(s) => s, _ => String::new() };
                let band = match dec_value(r, "band", keyed)? { SlotVal::Text(s) => s, _ => String::new() };
                let mode = match dec_value(r, "mode", keyed)? { SlotVal::Text(s) => s, _ => String::new() };
                rows.push(Qso { call, utc, band, mode, rst_s: dec_rst(r.u()?)?, rst_r: dec_rst(r.u()?)? });
            }
            SlotVal::Qsos(rows)
        }
        _ => return Err(ReadError(format!("slot {typ}"))),
    })
}

const IMAGE_KINDS: [&str; 4] = ["symbol", "SYMDEF", "IMAGE", "hash"];

fn decode_keyed_value(slot: &Value, value: WireValue) -> Result<Option<SlotVal>, ReadError> {
    let typ = slot["type"].as_str().unwrap();
    let out = match (typ, value) {
        (t, WireValue::Typed { type_id, version: 0, payload }) if enum_type(t) == Some(type_id) =>
            SlotVal::Text(utf8(payload)?),
        ("str" | "call", WireValue::Bytes(bytes)) => {
            let s = utf8(bytes)?;
            if typ == "call" && !valid_call(&s) { return Err(ReadError("invalid callsign".into())); }
            SlotVal::Text(s)
        }
        ("image", WireValue::Bytes(bytes)) => {
            let mut body = R::new(bytes);
            let kind = body.size()?;
            let Some(label) = kind.checked_sub(1).and_then(|i| IMAGE_KINDS.get(i)) else { return Ok(None) };
            let arg = if kind == 4 {
                if body.u8()? != 1 { return Ok(None); }
                hex(body.raw(8)?)
            } else {
                body.u()?.to_string()
            };
            if body.more() { return Err(ReadError("trailing image reference bytes".into())); }
            SlotVal::Text(format!("{label} {arg}"))
        }
        ("qsos", WireValue::Bytes(bytes)) => {
            let mut body = R::new(bytes);
            let rows = dec_value(&mut body, typ, true)?;
            if body.more() { return Err(ReadError("trailing QSO data".into())); }
            rows
        }
        (_, WireValue::Signed(n)) if slot["wire_class"].as_u64() == Some(1) => SlotVal::Text(n.to_string()),
        ("snr", WireValue::Signed(n)) => SlotVal::Text(format!("{n:+03}")),
        ("band" | "mode", WireValue::Unsigned(n)) => {
            let (names, other): (&[&str], usize) = if typ == "band" { (&BANDS, BAND_OTHER) } else { (&MODES, 0) };
            let Some(label) = usize::try_from(n).ok().filter(|i| *i != other).and_then(|i| names.get(i)) else {
                return Ok(None)
            };
            SlotVal::Text(label.to_string())
        }
        ("enum" | "section" | "equip", WireValue::Unsigned(n)) => {
            let label = n.checked_sub(1).and_then(|i| usize::try_from(i).ok()).and_then(|i| slot["enum"].get(i)).and_then(Value::as_str);
            label.map(|s| SlotVal::Text(s.into())).unwrap_or(SlotVal::Index(n))
        }
        ("grid" | "date" | "utc" | "rst" | "freq" | "uint" | "qslreq", WireValue::Unsigned(n)) => {
            let mut w = W::new();
            w.u(n);
            dec_value(&mut R::new(&w.b), typ, true)?
        }
        _ => return Ok(None),
    };
    Ok(Some(out))
}

impl SlotVal {
    fn display(&self) -> String {
        match self {
            Self::Index(n) => n.to_string(),
            Self::Text(s) => s.clone(),
            Self::Qsos(rows) => rows.iter().map(|q|
                format!("{} {}Z {} {} {}/{}", q.call, q.utc, q.band, q.mode, q.rst_s, q.rst_r)
            ).collect::<Vec<_>>().join("\n"),
        }
    }
}

fn art_keyed_value(typ: &str, value: WireValue) -> Option<SlotVal> {
    let text = match (typ, value) {
        ("power", WireValue::Unsigned(n)) => {
            let watts = n / 10;
            if n % 10 == 0 { watts.to_string() } else { format!("{watts}.{}", n % 10) }
        }
        ("serial", WireValue::Unsigned(n)) => n.to_string(),
        ("bool", WireValue::Unsigned(n @ 0..=1)) |
        ("percent", WireValue::Unsigned(n @ 0..=100)) => n.to_string(),
        ("latlon", WireValue::Bytes(bytes)) => {
            let mut r = R::new(bytes);
            let (lat, lon) = (r.s().ok()?, r.s().ok()?);
            if r.more() || lat.unsigned_abs() > 9_000_000 || lon.unsigned_abs() > 18_000_000 {
                return None;
            }
            format!("{}, {}", crate::forms::coordinate_e5(lat), crate::forms::coordinate_e5(lon))
        }
        ("potaref", WireValue::Bytes(bytes)) => {
            let mut r = R::new(bytes);
            let prefix = match r.u().ok()? {
                0 => {
                    let literal = crate::compact_slots::tagged_bytes(&mut r).ok()?;
                    let prefix = std::str::from_utf8(&literal).ok()?;
                    if !valid_park_prefix(prefix) { return None; }
                    prefix.to_owned()
                }
                index => format!("#{index}"),
            };
            let packed = r.u().ok()?;
            let width = if packed & 1 == 0 { 4 } else { 5 };
            let number = packed >> 1;
            if r.more() || number >= 10u64.pow(width) { return None; }
            format!("{prefix}-{number:0width$}", width = width as usize)
        }
        ("sotaref", WireValue::Bytes(bytes)) => {
            let mut r = R::new(bytes);
            let (association, region, number) = (r.u().ok()?, r.u().ok()?, r.u().ok()?);
            if r.more() || region >= 26 * 26 || number > 999 { return None; }
            let letter = |n| b'A'.checked_add(u8::try_from(n).ok()?).map(char::from);
            format!("{association}/{}{}-{number:03}", letter(region / 26)?, letter(region % 26)?)
        }
        _ => return None,
    };
    Some(SlotVal::Text(text))
}

fn wire_display(value: &WireValue) -> String {
    let blob = |b: &[u8]| std::str::from_utf8(b).ok()
        .map(str::to_owned).unwrap_or_else(|| hex(b));
    match value {
        WireValue::Unsigned(n) => n.to_string(),
        WireValue::Signed(n) => n.to_string(),
        WireValue::Bytes(b) => blob(b),
        WireValue::Typed { type_id, version, payload } => {
            if *version != 0 {
                return format!("newer variant of type {type_id} (v{version}): {}", blob(payload));
            }
            let typ = registry()["types"].as_array().and_then(|ts| ts.iter().find(|t| t["id"] == *type_id));
            if let Some(typ) = typ {
                let name = typ["name"].as_str().unwrap_or("");
                let mut reader = R::new(payload);
                let decoded = match name {
                    "grid" | "date" | "utc" | "rst" | "freq" | "qslreq" => {
                        dec_value(&mut reader, name, true).ok().map(|v| v.display())
                    }
                    n if enum_type(n).is_some() => return blob(payload),
                    _ => match typ["wire_class"].as_u64() {
                        Some(0) => reader.u().ok().map(|n| n.to_string()),
                        Some(1) => reader.s().ok().map(|n| n.to_string()),
                        _ => return blob(payload),
                    },
                };
                if let Some(text) = decoded.filter(|_| !reader.more()) { return text; }
            }
            format!("{} (type {type_id})", blob(payload))
        }
    }
}

fn header_count(r: &mut R) -> Result<usize, ReadError> {
    let count = r.size()?;
    if count > r.end.saturating_sub(r.p) / 2 {
        return Err(ReadError("truncated TPLREF header list".into()));
    }
    if !crate::fuel::charge(count.saturating_mul(32)) {
        return Err(ReadError(crate::fuel::EXHAUSTED.into()));
    }
    Ok(count)
}

fn read_ref_header(r: &mut R) -> Result<(u8, TplRef), ReadError> {
    let flags = r.u8()?;
    if flags & 0xf0 != 0 && flags & 8 == 0 {
        return Err(ReadError("reserved TPLREF flag bits set".into()));
    }
    let pack_id = if flags & 4 != 0 { r.u()? } else { 1 };
    let lib_version = if flags & 64 != 0 { Some(r.u()?) } else { None };
    if lib_version == Some(0) { return Err(ReadError("invalid library version zero".into())); }
    let template = r.u()?;
    let style = if flags & 16 != 0 { Some(r.u()?) } else { None };
    let theme = if flags & 1 != 0 { Some(r.u()?) } else { None };
    let mut overrides = Vec::new();
    if flags & 2 != 0 {
        let n = r.size()?;
        for _ in 0..n {
            let role = r.u8()? as usize;
            let (rr, g, b) = (r.u8()?, r.u8()?, r.u8()?);
            if role < ROLES.len() {
                overrides.push((role, rr, g, b));
            }
        }
    }
    let mut switches = Vec::new();
    if flags & 32 != 0 {
        for _ in 0..header_count(r)? {
            switches.push((r.u()?, r.u()?));
        }
    }
    let mut header_ext = Vec::new();
    if flags & 128 != 0 {
        for _ in 0..header_count(r)? {
            let key = r.u()?;
            let length = r.size()?;
            let body = r.raw(length)?;
            if !crate::fuel::charge(length.saturating_mul(2)) {
                return Err(ReadError(crate::fuel::EXHAUSTED.into()));
            }
            header_ext.push((key, hex(body)));
        }
    }
    Ok((flags, TplRef { template, style, theme, overrides, pack_id, switches, lib_version, header_ext,
        slots: HashMap::new(), received: Vec::new() }))
}

fn decode_ref(data: &[u8]) -> Result<TplRef, ReadError> {
    decode_ref_for_display(data, false)
}

fn decode_ref_for_display(data: &[u8], art_display: bool) -> Result<TplRef, ReadError> {
    let mut r = R::new(data);
    let (flags, mut reference) = read_ref_header(&mut r)?;
    let art_display = art_display && art_fallback(&reference).is_some();
    let TplRef { received, slots, .. } = &mut reference;
    if flags & 8 != 0 {
        let expanded = crate::short_slots::decode_list(&mut r)?;
        for field in keyed_slots::decode(&mut R::new(&expanded))? {
            let id = field.slot_id;
            let def = registry_slots().iter().find(|slot| slot["id"].as_u64() == Some(id));
            let work = match &field.value {
                WireValue::Bytes(bytes) | WireValue::Typed { payload: bytes, .. } => bytes.len(),
                _ => 16,
            };
            expansion_charge(work.saturating_mul(4).saturating_add(32)).map_err(ReadError)?;
            let known = match def {
                Some(slot) => match decode_keyed_value(slot, field.value) {
                    Err(e) if e.0 == "invalid UTF-8 slot" => None,
                    result => result?.or_else(|| {
                        if art_display { art_keyed_value(slot["type"].as_str()?, field.value) } else { None }
                    }),
                },
                None => None,
            };
            if let (Some(slot), Some(value)) = (def, known) {
                received.push((id, value.display(), true));
                slots.insert(slot["name"].as_str().unwrap().into(), value);
            } else {
                let display = if def.is_some_and(|slot| slot["type"] == "image")
                    && matches!(field.value, WireValue::Bytes(_)) {
                    "Unsupported image reference".to_owned()
                } else if let WireValue::Bytes(bytes) = field.value {
                    if art_display && matches!(def.and_then(|s| s["type"].as_str()), Some("latlon" | "power" | "potaref" | "sotaref")) {
                        hex(bytes)
                    } else { wire_display(&field.value) }
                } else {
                    wire_display(&field.value)
                };
                received.push((id, display, false));
            }
        }
        if r.more() { return Err(ReadError("trailing keyed slot data".into())); }
    } else {
        for _ in 0..r.u()? {
            let id = r.u8()?;
            let Some(slot) = slot_of(id) else {
                received.push((u64::from(id), "unknown legacy slot".into(), false));
                break;
            };
            let value = dec_value(&mut r, slot.typ, false)?;
            received.push((u64::from(slot.id), value.display(), true));
            slots.insert(slot.name.into(), value);
        }
    }
    Ok(reference)
}

/// Remove station/contact bindings from a design without expanding its artwork.
pub fn unbind_station(raw: &[u8]) -> Result<Vec<u8>, ReadError> {
    if raw.len() > crate::fuel::MAX_INPUT_BYTES { return Err(ReadError("template reference exceeds the SCRIBE receive limit".into())); }
    let _request = crate::fuel::Scope::enter();
    if !crate::fuel::charge(raw.len()) { return Err(ReadError(crate::fuel::EXHAUSTED.into())); }
    let mut r = R::new(raw);
    let (flags, _) = read_ref_header(&mut r)?;
    // Frozen slot-registry-v1 station, address, location and contact identifiers.
    let station_slot = |id: u64| matches!(id, 1..=4 | 12..=14 | 21 | 29 | 30 | 34 | 41 | 46 | 47
        | 49..=61 | 74..=76 | 96 | 111 | 113..=115 | 122..=124 | 126..=128 | 140 | 144 | 188 | 189 | 191);
    let mut out = W::new();
    out.raw(raw.get(..r.p).ok_or(ReadError("invalid template header".into()))?);
    if flags & 8 != 0 {
        let block = crate::short_slots::decode_list(&mut r)?;
        let mut fields = keyed_slots::decode(&mut R::new(&block))?;
        if !fields.iter().any(|field| station_slot(field.slot_id)) { return Ok(raw.to_vec()); }
        fields.retain(|field| !station_slot(field.slot_id));
        let block = keyed_slots::encode(&fields)?;
        out.raw(&crate::short_slots::smallest(&block).unwrap_or_else(|_| crate::short_slots::keyed_count(block)));
    } else {
        let mut kept = Vec::new();
        for _ in 0..r.u()? {
            let start = r.p;
            let id = r.u8()?;
            let slot = slot_of(id).ok_or(ReadError("unknown legacy template slot".into()))?;
            dec_value(&mut r, slot.typ, false)?;
            if !station_slot(u64::from(id)) {
                kept.push(raw.get(start..r.p).ok_or(ReadError("invalid template slot".into()))?);
            }
        }
        out.u(kept.len() as u64);
        for field in kept { out.raw(field); }
    }
    if r.more() { return Err(ReadError("trailing template slot data".into())); }
    Ok(out.b)
}

// T1 is fixed by slot name. Non-callsign To entries contribute no binding.
fn header_calls(msg: &Value) -> impl Iterator<Item = (u64, &'static str, &str)> + Clone {
    let contact = msg["to"].as_array().and_then(|to| to.iter().find_map(|v| v["call"].as_str()));
    [(1, "call", msg["from"].as_str()), (12, "their_call", contact)]
        .into_iter().filter_map(|(id, name, value)| Some((id, name, value?)))
}

fn omit_header_calls(raw: &[u8], msg: &Value) -> Result<Option<Vec<u8>>, ReadError> {
    let calls = header_calls(msg);
    if calls.clone().next().is_none() { return Ok(None); }
    let mut r = R::new(raw);
    let (flags, _) = read_ref_header(&mut r)?;
    let prefix = raw.get(..r.p).ok_or_else(|| ReadError("invalid template header".into()))?;
    let mut w = W::new();
    w.raw(prefix);
    if flags & 8 != 0 {
        let ordinary = crate::short_slots::decode_list(&mut r)?;
        let mut fields = keyed_slots::decode(&mut R::new(&ordinary))?;
        let mut changed = false;
        for (id, _, call) in calls {
            let mut occurrences = fields.iter().filter(|f| f.slot_id == id);
            // The last value wins. Keep opaque entries carrying the same slot ID.
            if occurrences.next_back().is_some_and(|f| f.value == WireValue::Bytes(call.as_bytes()))
                && occurrences.all(|f| matches!(f.value, WireValue::Bytes(b) if std::str::from_utf8(b).is_ok())) {
                fields.retain(|field| field.slot_id != id);
                changed = true;
            }
        }
        if !changed { return Ok(None); }
        let ordinary = keyed_slots::encode(&fields)?;
        let block = crate::short_slots::smallest(&ordinary)
            .unwrap_or_else(|_| crate::short_slots::keyed_count(ordinary));
        w.raw(&block);
    } else {
        let count = r.u()?;
        let mut spans = Vec::new();
        let mut omit = Vec::new();
        let mut end = r.p;
        for _ in 0..count {
            let start = r.p;
            let id = r.u8()?;
            let Some(slot) = slot_of(id) else { break };
            let value = dec_value(&mut r, slot.typ, false)?;
            if let Some((_, _, call)) = calls.clone().find(|(sid, _, _)| *sid == u64::from(id)) {
                spans.push((id, start, r.p));
                omit.retain(|&sid| sid != id);
                if matches!(value, SlotVal::Text(text) if text == call) { omit.push(id); }
            }
        }
        if omit.is_empty() { return Ok(None); }
        spans.retain(|(id, _, _)| omit.contains(id));
        w.u(count.saturating_sub(spans.len() as u64));
        for (_, start, next) in spans {
            w.raw(raw.get(end..start).ok_or_else(|| ReadError("invalid slot extent".into()))?);
            end = next;
        }
        w.raw(raw.get(end..).ok_or_else(|| ReadError("invalid slot extent".into()))?);
    }
    Ok(Some(w.b))
}

/// The resolved template fixes the artwork. Only its field strings depend
/// on carried slot values. Trial omissions are cumulative, in registry order.
pub(crate) fn trim_reference(chunk: &mut Value, msg: &Value) -> Result<Option<(&'static Value, Vec<String>)>, String> {
    let mut raw = decode_received_hex(chunk.pointer("/data/$hex").and_then(Value::as_str).unwrap_or(""))?;
    if let Ok(Some(trimmed)) = omit_header_calls(&raw, msg) {
        raw = trimmed;
        chunk["data"] = json!({"$hex": hex(&raw)});
    }
    let mut r = match decode_ref(&raw) {
        Ok(r) if r.pack_id == 1 => r,
        _ => return Ok(None),
    };
    let original_size = raw.len();
    let mut reader = R::new(&raw);
    let (flags, _) = read_ref_header(&mut reader).map_err(|e| e.0)?;
    let start = reader.p;
    if flags & 8 == 0 && r.received.iter().all(|f| f.2) {
        // Frozen short tags use the legacy operand layouts. Check decoded
        // equality as keyed calls and typed fields have stricter admission.
        let count = reader.u().map_err(|e| e.0)?;
        if let Ok(count @ 0..=48) = u8::try_from(count) {
            let mut candidate = raw.get(..start).ok_or("invalid template header")?.to_vec();
            *candidate.first_mut().ok_or("missing template flags")? |= 8;
            candidate.push(if count == 0 { 0 } else { 0x40 | count });
            candidate.extend_from_slice(raw.get(reader.p..).ok_or("invalid legacy slot list")?);
            if let Ok(keyed) = decode_ref(&candidate) {
                if keyed.received.iter().all(|f| f.2) && keyed.slots == r.slots {
                    r = keyed;
                    raw = candidate;
                }
            }
        }
    }
    let pk = pack()?;
    let (alias, theme, _, notice) = resolve(&r, pk);
    let Some(alias) = alias.filter(|_| notice.is_none()) else { return Ok(None) };
    let Some(compiled) = pk.compiled.get(&(alias, theme)) else { return Ok(None) };
    let tm = pk.templates.get(&alias).ok_or("missing template")?;
    let calls: HashMap<_, _> = header_calls(msg).map(|(_, name, call)| (name, call)).collect();
    for (id, name, call) in header_calls(msg) {
        if !r.received.iter().any(|f| f.0 == id) {
            r.slots.insert(name.into(), SlotVal::Text(call.into()));
        }
    }
    let values = |slots: &HashMap<String, SlotVal>| {
        charge_slots(slots, 1)?;
        let flat = flat_slots(slots);
        tm.fields.iter().map(|f| expand_field(f, &flat)).collect::<Result<Vec<_>, String>>()
    };
    let drawn = values(&r.slots)?;
    if raw.first().is_some_and(|flags| flags & 8 != 0) {
        let mut reader = R::new(raw.get(start..).ok_or("invalid template header")?);
        let ordinary = crate::short_slots::decode_list(&mut reader).map_err(|e| e.0)?;
        let mut fields = keyed_slots::decode(&mut R::new(&ordinary)).map_err(|e| e.0)?;
        let mut omit = std::collections::HashSet::new();
        let opaque: std::collections::HashSet<_> = r.received.iter().filter(|f| !f.2).map(|f| f.0).collect();
        for slot in registry_slots() {
            let (Some(id), Some(name)) = (slot["id"].as_u64(), slot["name"].as_str()) else { continue };
            if opaque.contains(&id) { continue; }
            let Some(previous) = r.slots.remove(name) else { continue };
            if let Some(call) = calls.get(name) {
                r.slots.insert(name.into(), SlotVal::Text((*call).into()));
            }
            if values(&r.slots)? == drawn {
                omit.insert(id);
            } else {
                r.slots.insert(name.into(), previous);
            }
        }
        fields.retain(|f| !omit.contains(&f.slot_id));
        let block = keyed_slots::encode(&fields).map_err(|e| e.0)?;
        let best = crate::short_slots::smallest(&block)
            .unwrap_or_else(|_| crate::short_slots::keyed_count(block));
        if start.saturating_add(best.len()) <= original_size {
            let mut out = raw.get(..start).ok_or("invalid template header")?.to_vec();
            out.extend(best);
            chunk["data"] = json!({"$hex": hex(&out)});
        }
    }
    Ok(Some((compiled, drawn)))
}

fn qso_text_bytes(q: &Qso) -> usize {
    [&q.call, &q.utc, &q.band, &q.mode, &q.rst_s, &q.rst_r].into_iter()
        .fold(0usize, |n, text| n.saturating_add(text.len()))
}

fn charge_slots(slots: &HashMap<String, SlotVal>, copies: usize) -> Result<(), String> {
    for (key, value) in slots {
        let work = match value {
            SlotVal::Text(text) => text.len(),
            SlotVal::Index(_) => 20,
            SlotVal::Qsos(rows) => {
                for row in rows {
                    // Generated keys/labels and separators incur work even
                    // when every string in the row is empty.
                    expansion_charge(qso_text_bytes(row).saturating_add(160).saturating_mul(copies))?;
                }
                0
            }
        };
        expansion_charge(key.len().saturating_add(32).saturating_add(work).saturating_mul(copies))?;
    }
    Ok(())
}

fn charge_value_copy(value: &Value) -> Result<(), String> {
    expansion_charge(1)?;
    match value {
        Value::Array(values) => values.iter().try_for_each(charge_value_copy),
        Value::Object(values) => values.iter().try_for_each(|(key, value)| {
            expansion_charge(key.len())?;
            charge_value_copy(value)
        }),
        Value::String(text) => expansion_charge(text.len()),
        _ => Ok(()),
    }
}

fn flat_slots(slots: &HashMap<String, SlotVal>) -> HashMap<String, String> {
    let mut out = HashMap::new();
    for (k, v) in slots {
        match v {
            SlotVal::Index(n) => { out.insert(k.clone(), n.to_string()); }
            SlotVal::Text(s) => { out.insert(k.clone(), s.clone()); }
            SlotVal::Qsos(rows) => {
                for (i, q) in rows.iter().enumerate() {
                    let Some(n) = i.checked_add(1) else { break };
                    out.insert(format!("q{n}.call"), q.call.clone());
                    out.insert(format!("q{n}.utc"), q.utc.clone());
                    out.insert(format!("q{n}.band"), q.band.clone());
                    out.insert(format!("q{n}.mode"), q.mode.clone());
                    out.insert(format!("q{n}.rst"), q.rst_s.clone());
                    out.insert(format!("q{n}.rstr"), q.rst_r.clone());
                }
                out.insert("qn".into(), rows.len().to_string());
            }
        }
    }
    out
}

fn expand_one<'a>(fmt: &str, flat: &'a HashMap<String, String>, mut used: Option<&mut Vec<&'a str>>)
    -> Result<(String, bool), String> {
    // Charge scans and every substituted copy before growing the output.
    expansion_charge(fmt.len())?;
    let mut miss = false;
    let mut out = String::new();
    let b = fmt.as_bytes();
    let mut i = 0usize;
    let mut next_close = None;
    let mut no_closing_brace = false;
    while let Some(&byte) = b.get(i) {
        if byte == b'{' {
            let rest_at = i.saturating_add(1);
            if let Some(rest) = fmt.get(rest_at..) {
                if !no_closing_brace && next_close.is_none_or(|close| close < rest_at) {
                    // Searches never overlap: cache the closest closing brace.
                    next_close = rest.bytes().position(|b| b == b'}')
                        .and_then(|end| rest_at.checked_add(end));
                    no_closing_brace = next_close.is_none();
                }
                if let Some(end) = next_close.and_then(|close| close.checked_sub(rest_at)) {
                    let body = &rest[..end];
                    let (name, default) = match body.split_once('|') {
                        Some((n, d)) => (n, Some(d)),
                        None => (body, None),
                    };
                    if name.chars().all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '.') {
                        if let Some((key, v)) = flat.get_key_value(name) {
                            expansion_charge(v.len())?;
                            out.push_str(v);
                            if let Some(used) = used.as_deref_mut() { used.push(key); }
                        } else if let Some(d) = default {
                            expansion_charge(d.len())?;
                            out.push_str(d);
                        } else {
                            miss = true;
                        }
                        i = rest_at.saturating_add(end).saturating_add(1);
                        continue;
                    }
                }
            }
        }
        out.push(char::from(byte));
        i = i.saturating_add(1);
    }
    Ok((out, miss))
}

fn expansion_charge(units: usize) -> Result<(), String> {
    if crate::fuel::charge(units) { Ok(()) } else { Err(crate::fuel::active_exhausted().into()) }
}

fn expand_field(fmt: &str, flat: &HashMap<String, String>) -> Result<String, String> {
    expand_field_with_placements(fmt, flat, None)
}

fn expand_field_with_placements<'a>(fmt: &str, flat: &'a HashMap<String, String>, mut placed: Option<&mut Vec<&'a str>>)
    -> Result<String, String> {
    expansion_charge(fmt.len())?;
    let mut out = String::new();
    let b = fmt.as_bytes();
    let mut i = 0usize;
    while let Some(&byte) = b.get(i) {
        if b.get(i..).is_some_and(|tail| tail.starts_with(b"{?")) {
            let start = i.saturating_add(2);
            if let Some((inner, _)) = fmt.get(start..).and_then(|rest| rest.split_once("?}")) {
                let (s, miss) = expand_one(inner, flat, None)?;
                if !miss {
                    // Track substitutions on the final pass, after optional groups are resolved.
                    let group = if placed.is_some() { inner } else { &s };
                    expansion_charge(group.len())?;
                    out.push_str(group);
                }
                i = start.saturating_add(inner.len()).saturating_add(2);
                continue;
            }
        }
        out.push(char::from(byte));
        i = i.saturating_add(1);
    }
    let before = placed.as_ref().map_or(0, |p| p.len());
    let (s, miss) = expand_one(&out, flat, placed.as_deref_mut())?;
    if miss || s.is_empty() {
        if let Some(placed) = placed { placed.truncate(before); }
    }
    Ok(if miss { String::new() } else { s })
}

fn apply_overrides(t: &Value, overrides: &[(usize, u8, u8, u8)]) -> Value {
    let mut t = t.clone();
    if overrides.is_empty() { return t; }
    if let Some(ops) = t.get_mut("ops").and_then(Value::as_array_mut) {
        for op in ops {
            let name = op[0].as_str().unwrap_or("");
            if name != "COLOR" && name != "COLORA" { continue; }
            let Some(role) = op[1].as_u64().and_then(|slot| slot.checked_sub(ROLE_SLOT0))
                .and_then(|role| usize::try_from(role).ok()).filter(|&role| role < ROLES.len()) else { continue };
            if let Some((_, r, g, b)) = overrides.iter().find(|(rr, ..)| *rr == role) {
                if let Some([red, green, blue, ..]) = op.as_array_mut().and_then(|arr| arr.get_mut(2..)) {
                    *red = json!(r);
                    *green = json!(g);
                    *blue = json!(b);
                }
            }
        }
    }
    t
}

fn extra_fields(r: &TplRef, placed: impl Fn(&str) -> bool) -> Result<Vec<Value>, String> {
    let mut extras = Vec::new();
    let art = art_fallback(r).is_some();
    let mut suppressed = std::collections::HashSet::new();
    for (id, value, known) in r.received.iter().rev() {
        expansion_charge(1)?;
        let slot = registry_slots().iter().find(|slot| slot["id"].as_u64() == Some(*id));
        let name = slot.and_then(|s| s["name"].as_str());
        if *known && name.is_some_and(&placed) && (!art || suppressed.insert(*id)) {
            continue;
        }
        let label = u8::try_from(*id).ok().and_then(slot_of).map(|s| s.label)
            .or(name).map(str::to_owned).unwrap_or_else(|| format!("slot #{id}"));
        expansion_charge(label.len().saturating_add(value.len()).saturating_add(16))?;
        extras.push(json!({"id": id, "label": label, "value": value}));
    }
    extras.reverse();
    Ok(extras)
}

fn layouts() -> &'static Value {
    static LAYOUTS: OnceLock<Value> = OnceLock::new();
    LAYOUTS.get_or_init(|| serde_json::from_str(include_str!("../../../spec/library/starter-fallbacks.json")).expect("bundled layouts"))
}

fn hint(r: &TplRef, key: u64) -> Option<u64> {
    let (_, body) = r.header_ext.iter().rev().find(|(k, _)| *k == key)?;
    if body.len() > 20 { return None; } // one u64 varint
    let bytes = decode_hex(body)?;
    let mut reader = R::new(&bytes);
    let n = reader.u().ok()?;
    (!reader.more()).then_some(n)
}

fn art_fallback(r: &TplRef) -> Option<u64> {
    art_alias(r.pack_id, r.lib_version, r.style, r.template)
}

fn band_for_mhz(mhz: f64) -> Option<&'static str> {
    static BANDS_MHZ: OnceLock<Vec<(&str, f64, f64)>> = OnceLock::new();
    let bands = BANDS_MHZ.get_or_init(|| serde_json::from_str(include_str!(
        "../../../spec/equipment/adif-bands.json")).expect("bundled ADIF band plan"));
    bands.iter().find(|(_, low, high)| (*low..=*high).contains(&mhz)).map(|row| row.0)
}

fn art_alias(pack_id: u64, version: Option<u64>, style: Option<u64>, template: u64) -> Option<u64> {
    match (pack_id, version, style, template) {
        (1, Some(2), Some(id @ 32..=111), 27) => Some(if id & 1 == 0 { 1 } else { 2 }),
        (1, Some(2), Some(id @ 32..=111), 40 | 46 | 51 | 215) => Some(if id & 1 == 0 { 5 } else { 6 }),
        _ => None,
    }
}

fn resolve(r: &TplRef, pk: &Pack) -> (Option<u64>, u64, &'static str, Option<String>) {
    if let Some(alias) = art_fallback(r) {
        let default = pk.templates.get(&alias).map_or(2, |t| t.default_theme);
        let theme = r.theme.filter(|t| pk.compiled.contains_key(&(alias, *t))).unwrap_or(default);
        return (Some(alias), theme, "Extra fields", Some("Shown with the default style.".into()));
    }
    resolve_v1(r, pk)
}

fn resolve_v1(r: &TplRef, pk: &Pack) -> (Option<u64>, u64, &'static str, Option<String>) {
    let schemas = layouts()["schemas"].as_object().expect("schema defaults");
    let known = |id: u64| pk.templates.contains_key(&id) || schemas.contains_key(&id.to_string());
    let fallback = !known(r.template);
    let (id, style) = if !fallback {
        (Some(r.template), r.style)
    } else if let Some(id) = hint(r, 1).filter(|n| known(*n)) {
        (Some(id), hint(r, 2))
    } else {
        let generic = schemas.iter().find_map(|(key, row)| {
            let family = row["family"].as_u64()?;
            let first = key.parse().ok()?;
            let last = row["last_v1_id"].as_u64()?;
            ((first..=last).contains(&r.template) || r.template >> 8 == family).then_some(first)
        });
        (generic, None)
    };
    let schema = id.and_then(|id| schemas.get(&id.to_string()).or_else(|| schemas.values().find(|row|
        row["aliases"].as_array().is_some_and(|aliases| aliases.iter().any(|a| a.as_u64() == Some(id))))));
    let mut alias = id.filter(|n| pk.templates.contains_key(n)).or_else(|| schema?.get("default")?.as_u64());
    let style = style.filter(|s| *s != 0);
    let selected = style.and_then(|s| layouts()["styles"].get(schema?.get("set")?.as_str()?)?.get(s.to_string())?.as_u64());
    alias = selected.or(alias);
    if matches!(alias, Some(1 | 4)) {
        match r.switches.iter().rev().find(|(key, _)| *key == 6) {
            Some((_, 1)) => alias = Some(4),
            Some((_, 2)) => alias = Some(1),
            _ => {}
        }
    }
    if id.is_none() && r.slots.contains_key("their_call") { alias = Some(5); }
    let default = alias.and_then(|id| pk.templates.get(&id)).map_or(2, |t| t.default_theme);
    let requested = r.theme.unwrap_or(default);
    let theme = if alias.is_some_and(|id| pk.compiled.contains_key(&(id, requested))) { requested } else { default };
    let notice = if fallback {
        let version = r.lib_version.or_else(|| hint(r, 6)).map(|v| format!(" v{v}")).unwrap_or_default();
        Some(format!("Sent with template library{version}; shown with a default layout. Update the template library to see it as designed."))
    } else {
        match (style.is_some() && selected.is_none(), requested != theme) {
            (true, true) => Some("Shown with the default style and theme.".into()),
            (true, false) => Some("Shown with the default style.".into()),
            (false, true) => Some("Shown with the default theme.".into()),
            _ => None,
        }
    };
    (alias, theme, schema.and_then(|row| row["name"].as_str()).unwrap_or("Extra fields"), notice)
}

fn fallback_chunk(r: &TplRef, title: &str, rows: &[Value]) -> Result<(Value, String), String> {
    let mut ops = vec![json!(["TSIZE", 14]), json!(["TCOLOR", 1]), json!(["TEXT", [16, 18], title])];
    let mut y = 38i64;
    for row in rows {
        let label = row["label"].as_str().unwrap_or("");
        let value = row["value"].as_str().unwrap_or("");
        expansion_charge(label.len().saturating_add(value.len()).saturating_add(32))?;
        let line = format!("{label}: {value}");
        ops.push(json!(["TEXT", [16, y], line]));
        y = y.saturating_add(18);
    }
    let notice = format!(
        "This message uses template #{} of starter pack {}, which this receiver does not have. Showing the contents as a list. Install or update the starter pack to see the card.",
        r.template, r.pack_id
    );
    Ok((json!({"type": "D", "pass": 0, "ops": ops, "cmode": 0}), notice))
}

/// Replace ext-67 chunks with the expanded template, or with a text list when the pack is absent.
pub fn expand(chunks: &mut Vec<Value>, notices: &mut Vec<String>) -> Vec<Value> {
    expand_with_message(chunks, notices, &Value::Null)
}

pub fn expand_with_message(chunks: &mut Vec<Value>, notices: &mut Vec<String>, msg: &Value) -> Vec<Value> {
    expand_received(chunks, notices, msg, cfg!(feature = "bundled-art"))
}

fn expand_received(chunks: &mut Vec<Value>, notices: &mut Vec<String>, msg: &Value,
                   _bundled_art: bool) -> Vec<Value> {
    let mut extras = Vec::new();
    let _request = crate::fuel::Scope::enter();
    let calls = header_calls(msg);
    let mut out = Vec::with_capacity(crate::read::cap(chunks.len().saturating_add(2)));
    'chunks: for c in chunks.drain(..) {
        if !crate::fuel::charge(1) {
            notices.push(crate::fuel::EXHAUSTED.into());
            break;
        }
        if c.get("type").and_then(Value::as_str) != Some("x") || c.get("ext_id").and_then(Value::as_u64) != Some(67) {
            out.push(c);
            continue;
        }
        let hex = c.get("data").and_then(|data| data.get("$hex")).and_then(Value::as_str).unwrap_or("");
        let raw = match decode_received_hex(hex) {
            Ok(bytes) => bytes,
            Err(e) => {
                notices.push(e);
                out.push(c);
                continue;
            }
        };
        let mut r = match decode_ref_for_display(&raw, true) {
            Ok(r) => r,
            Err(e) => {
                notices.push(format!("A template reference could not be read ({e})."));
                out.push(c);
                continue;
            }
        };
        for (id, name, value) in calls.clone() {
            if !r.received.iter().any(|entry| entry.0 == id) {
                if let Err(err) = expansion_charge(value.len()) { notices.push(err); break 'chunks; }
                r.slots.insert(name.into(), SlotVal::Text(value.into()));
            }
        }
        #[cfg(feature = "bundled-art")]
        if art_fallback(&r).is_some() && _bundled_art {
            match art::expand(&r) {
                Ok(Some((mut drawing, rows))) => {
                    // Only the display copy carries this marker. Ordinary H chunks
                    // establish shared document paper, including on later pages.
                    if let Some(header) = drawing.first_mut().filter(|c| c["type"] == "H") {
                        header["art_canvas"] = Value::Bool(true);
                    }
                    out.extend(drawing);
                    extras.extend(rows);
                    continue;
                }
                Ok(None) => {}
                Err(err) => { notices.push(err); break; }
            }
        }
        let pk = (r.pack_id == 1).then(pack).transpose();
        let (alias, theme, title, notice) = match pk {
            Ok(Some(pk)) => resolve(&r, pk),
            _ => (None, 2, "Extra fields", None),
        };
        let pk = pk.ok().flatten();
        let tm = alias.and_then(|id| pk?.templates.get(&id));
        if let Some(notice) = notice { notices.push(notice); }
        let compiled = alias.and_then(|id| pk?.compiled.get(&(id, theme)));
        let (Some(tm), Some(compiled)) = (tm, compiled) else {
            let rows = match extra_fields(&r, |name| art_fallback(&r).is_none() && tm.is_some_and(|t| t.places.iter().any(|s| s == name))) {
                Ok(rows) => rows, Err(err) => { notices.push(err); break; }
            };
            let (d, note) = match fallback_chunk(&r, title, &rows) {
                Ok(pair) => pair, Err(err) => { notices.push(err); break; }
            };
            if pk.is_none() { notices.push(note); }
            extras.extend(rows);
            out.push(d);
            continue;
        };
        let units = compiled["ops"].as_array().map(Vec::len).unwrap_or(0)
            .saturating_add(tm.fields.len()).saturating_add(r.overrides.len());
        if units != 0 && !crate::fuel::charge(units) {
            notices.push(crate::fuel::EXHAUSTED.into());
            break;
        }
        if let Err(err) = charge_value_copy(compiled).and_then(|()| charge_slots(&r.slots, 1)) {
            notices.push(err);
            break;
        }
        let mut t = apply_overrides(compiled, &r.overrides);
        let mut flat = flat_slots(&r.slots);
        let mut placed = art_fallback(&r).map(|_| Vec::new());
        if placed.is_some() && tm.places.iter().any(|s| s == "band") && !r.received.iter().any(|f| f.0 == 7) {
            if let Some(band) = flat.get("freq").and_then(|s| s.parse().ok()).and_then(band_for_mhz) {
                flat.insert("band".into(), band.into());
            }
        }
        let mut values = match tm.fields.iter().map(|f| expand_field_with_placements(f, &flat, placed.as_mut()))
            .collect::<Result<Vec<_>, _>>() {
            Ok(values) => values,
            Err(err) => { notices.push(err); break; }
        };
        if let (Some(names), Some(grid)) = (&mut placed, flat.get("grid")) {
            // Without a name or QTH the grid line may be blank. Prefer the
            // footer if present, unless another line already shows the grid.
            if !names.contains(&"grid") && tm.places.iter().any(|s| s == "grid") {
                if let Some((_, line)) = tm.fields.iter().zip(&mut values).rev()
                    .find(|(fmt, line)| line.is_empty() && fmt.contains("{grid}")) {
                    line.clone_from(grid);
                    names.push("grid");
                }
            }
        }
        let rows = match extra_fields(&r, |name| match &placed {
            Some(names) => names.contains(&name),
            None => tm.places.iter().any(|s| s == name),
        }) {
            Ok(rows) => rows, Err(err) => { notices.push(err); break; }
        };
        let tid = t.get("tid").cloned().unwrap_or(Value::Null);
        let payload = match encode_t_payload(&t) {
            Ok(payload) => payload,
            Err(err) if err == crate::fuel::EXHAUSTED => {
                notices.push(err);
                break;
            }
            Err(err) => {
                notices.push(format!("Template reference could not be expanded ({err})."));
                out.push(c);
                continue;
            }
        };
        if let Err(err) = expansion_charge(payload.len()) {
            notices.push(err);
            break;
        }
        let tcrc = crc16(&payload);
        // This template was synthesized locally, not received as a T chunk.
        if let Some(fields) = t.as_object_mut() {
            fields.insert("tcrc".into(), json!(tcrc));
        }
        extras.extend(rows);
        out.push(t);
        let mut form = json!({"type": "F", "tid": tid, "tcrc": tcrc, "values": values, "ops": [], "cmode": 0});
        if let Some(fields) = form.as_object_mut().filter(|_| placed.is_some()) {
            fields.insert("art_canvas".into(), Value::Bool(true));
        }
        out.push(form);
    }
    *chunks = out;
    extras
}

fn encode_t_payload(t: &Value) -> Result<Vec<u8>, String> {
    charge_value_copy(t)?;
    // CRC covers the same bytes the encoder writes for a T chunk.
    let doc = json!({
        "form": "stream", "version": 1, "caps": 0, "libset": 1, "libs": [],
        "chunks": [t]
    });
    let bytes = crate::encode::encode_doc_in_scope(&doc)?;
    let mut r = R::new(&bytes);
    crate::skip_stream_header(&mut r).map_err(|e| e.0)?;
    r.u8().map_err(|e| e.0)?;
    let n = r.size().map_err(|e| e.0)?;
    r.raw(n).map(<[u8]>::to_vec).map_err(|e| e.0)
}

fn decode_hex(s: &str) -> Option<Vec<u8>> {
    if !s.is_ascii() || s.len() % 2 != 0 { return None; }
    s.as_bytes().chunks_exact(2).map(|pair| {
        std::str::from_utf8(pair).ok().and_then(|part| u8::from_str_radix(part, 16).ok())
    }).collect()
}

fn decode_received_hex(s: &str) -> Result<Vec<u8>, String> {
    if s.len() > crate::fuel::MAX_INPUT_BYTES.saturating_mul(2) {
        return Err("template reference exceeds the SCRIBE receive limit".into());
    }
    expansion_charge(s.len().saturating_add(s.len() / 2))?;
    decode_hex(s).ok_or_else(|| "invalid template reference".into())
}

/// The "call" slot of a received pack-1 reference, without requiring an
/// editor round-trip (legacy references still carry a readable callsign).
pub fn received_call(payload: &str) -> Option<String> {
    let _request = crate::fuel::Scope::enter();
    let raw = decode_received_hex(payload).ok()?;
    let r = decode_ref(&raw).ok()?;
    if r.pack_id != 1 {
        return None;
    }
    match r.slots.get("call") {
        Some(SlotVal::Text(call)) => Some(call.clone()),
        _ => None,
    }
}

/// Return editable fields for a losslessly round-trippable reference to the deployed pack.
pub fn read_card(payload: &str) -> Result<Value, String> {
    let _request = crate::fuel::Scope::enter();
    let raw = decode_received_hex(payload)?;
    let r = decode_ref_for_display(&raw, true).map_err(|e| e.to_string())?;
    if r.pack_id != 1 {
        return Err("unknown template pack".into());
    }
    // Admit the editor handoff and its lossless parity check before cloning
    // decoded slot text into JSON and normalizing it back to the wire.
    charge_slots(&r.slots, 4)?;
    let mut slots = serde_json::Map::new();
    for (key, value) in &r.slots {
        let value = match value {
            SlotVal::Text(text) => json!(text),
            SlotVal::Index(n) => json!(n),
            SlotVal::Qsos(rows) => json!(rows
                .iter()
                .map(|q| [&q.call, &q.utc, &q.band, &q.mode, &q.rst_s, &q.rst_r])
                .collect::<Vec<_>>()),
        };
        slots.insert(key.clone(), value);
    }
    let mut overrides = serde_json::Map::new();
    for (role, red, green, blue) in r.overrides {
        let name = ROLES.get(role).ok_or("role index outside starter palette")?;
        overrides.insert((*name).into(), json!(format!("#{red:02x}{green:02x}{blue:02x}")));
    }
    let mut spec = json!({"template": r.template, "theme": r.theme, "overrides": overrides, "slots": slots});
    let object = spec.as_object_mut().ok_or("invalid card specification")?;
    if let Some(style) = r.style { object.insert("style".into(), json!(style)); }
    if let Some(version) = r.lib_version { object.insert("lib_version".into(), json!(version)); }
    if !r.switches.is_empty() {
        let switches = json!(r.switches);
        // Keep an unchanged received switch list verbatim, including explicit defaults.
        if art_alias(r.pack_id, r.lib_version, r.style, r.template).is_some() {
            charge_value_copy(&switches)?;
            object.insert("received_switches".into(), switches.clone());
        }
        object.insert("switches".into(), switches);
    }
    if !r.header_ext.is_empty() { object.insert("header_ext".into(), json!(r.header_ext)); }
    if encode_ref(&spec, r.template, r.theme)? != raw {
        return Err("reference contains fields this form cannot preserve".into());
    }
    Ok(spec)
}

/// Build a small card: by reference, or filled in so a receiver without the pack still draws it.
pub fn card(spec: &Value) -> Result<Vec<u8>, String> {
    let _request = crate::fuel::AuthorScope::enter();
    crate::encode::admit_author_value(spec)?;
    let template = spec["template"].as_u64().ok_or("template")?;
    let theme = spec.get("theme").and_then(|v| v.as_u64());
    let by_ref = spec["by_ref"].as_bool().unwrap_or(true);
    let pk = pack()?;
    // By-reference art cards carry the starter fallback's canvas and the original art template ID.
    let layout = if by_ref {
        art_alias(1, spec["lib_version"].as_u64(), spec["style"].as_u64(), template).unwrap_or(template)
    } else { template };
    let tm = pk.templates.get(&layout).ok_or("unknown template")?;
    let theme_id = theme.unwrap_or(tm.default_theme);
    let theme_id = if layout != template && !pk.compiled.contains_key(&(layout, theme_id)) {
        tm.default_theme
    } else { theme_id };
    let compiled = pk.compiled.get(&(layout, theme_id)).ok_or("unknown theme")?;
    let w = compiled["w"].as_u64().unwrap_or(640);
    let h = compiled["h"].as_u64().unwrap_or(408);
    let bg = compiled["bg"].as_u64().unwrap_or(0xffffff);
    if by_ref {
        let payload = encode_ref(spec, template, theme)?;
        let doc = json!({
            "form": "file", "grammar": 2, "version": 2, "caps": 1, "libset": 1, "libs": [],
            "chunks": [
                {"type": "H", "w": w, "h": h, "bg": bg, "ops": [], "cmode": 0},
                {"type": "x", "ext_id": 67, "data": {"$hex": hex(&payload)}, "ops": [], "cmode": 0}
            ]
        });
        return crate::encode::encode_doc(&doc);
    }
    let r = decode_ref(&encode_ref(spec, template, theme)?).map_err(|e|e.to_string())?;
    let t = apply_overrides(compiled, &r.overrides);
    let flat = flat_slots(&r.slots);
    let values = tm.fields.iter().map(|f| expand_field(f, &flat)).collect::<Result<Vec<_>, _>>()?;
    let field = |index: &Value| -> Result<String, String> {
        let text = index.as_u64().and_then(|id| usize::try_from(id).ok())
            .and_then(|id| values.get(id)).map(String::as_str).unwrap_or_default();
        expansion_charge(text.len())?;
        Ok(text.to_owned())
    };
    let mut header = Vec::new();
    let mut ops = Vec::new();
    for mut op in t.get("ops").and_then(Value::as_array).cloned().unwrap_or_default() {
        let name = op.get(0).and_then(Value::as_str);
        if name == Some("FIELD") {
            let pos = op.get(1).ok_or("missing field position")?;
            let index = op.get(2).ok_or("missing field index")?;
            ops.push(json!(["TEXT", pos, field(index)?]));
        } else if matches!(name, Some("COLOR" | "COLORA" | "LINGRAD" | "RADGRAD" | "CONIC" | "HATCH" | "PATTERN" | "TEXTURE")) {
            header.push(op);
        } else {
            if name == Some("TABLE") {
                if let Some(rows) = op.get_mut(2).and_then(|data| data.get_mut(3)).and_then(Value::as_array_mut) {
                    for cell in rows.iter_mut().filter_map(Value::as_array_mut).flatten() {
                        if cell.get(0).and_then(Value::as_str) == Some("F") {
                            *cell = json!(field(cell.get(1).ok_or("missing table field index")?)?);
                        }
                    }
                }
            }
            ops.push(op);
        }
    }
    let doc = json!({
        "form": "file", "grammar": 2, "version": 2, "caps": 1, "libset": 1, "libs": [],
        "chunks": [
            {"type": "H", "w": w, "h": h, "bg": bg, "ops": header, "cmode": 0},
            {"type": "D", "pass": 0, "ops": ops, "cmode": 0}
        ]
    });
    crate::encode::encode_doc(&doc)
}

fn overrides_of(spec: &Value) -> Vec<(usize, u8, u8, u8)> {
    let mut out = Vec::new();
    if let Some(obj) = spec.get("overrides").and_then(|v| v.as_object()) {
        for (name, col) in obj {
            let Some(role) = ROLES.iter().position(|r| *r == name) else { continue };
            let s = col.as_str().unwrap_or("#000000");
            if s.len() == 7 {
                let component = |start, end| s.get(start..end).and_then(|s| u8::from_str_radix(s, 16).ok()).unwrap_or(0);
                let (r, g, b) = (component(1, 3), component(3, 5), component(5, 7));
                out.push((role, r, g, b));
            }
        }
    }
    out
}

fn encode_ref(spec: &Value, template: u64, theme: Option<u64>) -> Result<Vec<u8>, String> {
    let overrides = overrides_of(spec);
    let mut w = Vec::new();
    let style = spec.get("style").map(|v| v.as_u64().ok_or("invalid style")).transpose()?;
    let version = spec.get("lib_version").map(|v| v.as_u64().filter(|&n| n != 0).ok_or("invalid library version")).transpose()?;
    let mut switches: Vec<(u64, u64)> = spec.get("switches").map(|v| serde_json::from_value(v.clone()))
        .transpose().map_err(|_| "invalid switches")?.unwrap_or_default();
    if art_alias(1, version, style, template).is_some() && spec.get("received_switches") != spec.get("switches") {
        let last_anim = switches.iter().rposition(|&(key, _)| key == 13);
        let last_palette = switches.iter().rposition(|&(key, _)| key == 14);
        switches = switches.into_iter().enumerate().filter_map(|(i, entry @ (key, value))| {
            let last = match key { 13 => last_anim, 14 => last_palette, _ => return Some(entry) };
            (Some(i) == last && value != 0).then_some(entry)
        }).collect();
    }
    let extensions: Vec<(u64, String)> = spec.get("header_ext").map(|v| serde_json::from_value(v.clone()))
        .transpose().map_err(|_| "invalid header extensions")?.unwrap_or_default();
    let flags = 8 | u8::from(theme.is_some()) | (u8::from(!overrides.is_empty()) << 1)
        | (u8::from(style.is_some()) << 4) | (u8::from(!switches.is_empty()) << 5)
        | (u8::from(version.is_some()) << 6) | (u8::from(!extensions.is_empty()) << 7);
    w.push(flags);
    if let Some(version) = version { push_u(&mut w, version); }
    push_u(&mut w, template);
    if let Some(style) = style { push_u(&mut w, style); }
    if let Some(th) = theme { push_u(&mut w, th); }
    if !overrides.is_empty() {
        push_u(&mut w, overrides.len() as u64);
        for (role, r, g, b) in &overrides {
            w.push(u8::try_from(*role).map_err(|_| "role index out of range")?);
            w.push(*r);
            w.push(*g);
            w.push(*b);
        }
    }
    if !switches.is_empty() {
        push_u(&mut w, switches.len() as u64);
        for (key, value) in switches {
            push_u(&mut w, key);
            push_u(&mut w, value);
        }
    }
    if !extensions.is_empty() {
        push_u(&mut w, extensions.len() as u64);
        for (key, body) in extensions {
            let bytes = decode_hex(&body).ok_or("invalid header extension bytes")?;
            push_u(&mut w, key);
            push_u(&mut w, bytes.len() as u64);
            w.extend_from_slice(&bytes);
        }
    }
    let block = keyed_slot_block(spec)?;
    w.extend_from_slice(&crate::short_slots::smallest(&block).map_err(|e| e.to_string())?);
    Ok(w)
}

fn keyed_slot_block(spec: &Value) -> Result<Vec<u8>, String> {
    let slots = spec.get("slots").and_then(|v| v.as_object()).cloned().unwrap_or_default();
    let items: Vec<_> = registry_slots().iter().filter_map(|def| {
        let name = def["name"].as_str()?;
        slots.get(name).filter(|v| !v.is_null()).map(|v| (def, v))
    }).collect();
    let mut block = W::new();
    block.u(items.len() as u64);
    for (slot, value) in items {
        write_keyed_slot(&mut block, slot, value).map_err(|e| format!("{}: {e}", slot["name"]))?;
    }
    Ok(block.b)
}

// ADR 0013 uses integer association/program indices. The registry publishes no
// name table. POTA also defines a tagged literal prefix when the index is zero.
fn valid_park_prefix(prefix: &str) -> bool {
    !prefix.is_empty() && prefix.bytes().all(|b| b.is_ascii_uppercase() || b.is_ascii_digit())
}

fn write_station_ref(typ: &str, text: &str) -> Option<Vec<u8>> {
    let (prefix, digits) = text.rsplit_once('-')?;
    if !digits.bytes().all(|b| b.is_ascii_digit()) { return None; }
    let number = digits.parse::<u64>().ok()?;
    let mut body = W::new();
    if typ == "potaref" {
        if !(4..=5).contains(&digits.len()) { return None; }
        if let Some(index) = prefix.strip_prefix('#') {
            body.u(index.parse::<u64>().ok().filter(|&n| n != 0)?);
        } else {
            if !valid_park_prefix(prefix) { return None; }
            body.u(0);
            body.tstr(prefix);
        }
        body.u(number << 1 | u64::from(digits.len() == 5));
    } else {
        let (association, region) = prefix.split_once('/')?;
        let [a, b] = *region.as_bytes() else { return None };
        if digits.len() != 3 || !a.is_ascii_uppercase() || !b.is_ascii_uppercase() { return None; }
        body.u(association.parse().ok()?);
        let first = u64::from(a.checked_sub(b'A')?);
        body.u(first.checked_mul(26)?.checked_add(u64::from(b.checked_sub(b'A')?))?);
        body.u(number);
    }
    Some(body.b)
}

fn scaled_decimal(s: &str, places: u32) -> Option<u64> {
    let (whole, fraction) = s.split_once('.').unwrap_or((s, ""));
    let fraction = fraction.trim_end_matches('0');
    if !whole.bytes().chain(fraction.bytes()).all(|b| b.is_ascii_digit()) { return None; }
    let padding = places.checked_sub(u32::try_from(fraction.len()).ok()?)?;
    let whole = whole.parse::<u64>().ok()?.checked_mul(10u64.pow(places))?;
    let part = if fraction.is_empty() { 0 } else { fraction.parse::<u64>().ok()? };
    whole.checked_add(part.checked_mul(10u64.pow(padding))?)
}

fn coordinate(s: &str, limit: u64) -> Option<i64> {
    let s = s.trim();
    let magnitude = scaled_decimal(s.strip_prefix(['-', '+']).unwrap_or(s), 5)?;
    if magnitude > limit { return None; }
    let n = i64::try_from(magnitude).ok()?;
    Some(if s.starts_with('-') { n.checked_neg()? } else { n })
}

fn write_keyed_slot(w: &mut W, slot: &Value, value: &Value) -> Result<(), String> {
    let typ = slot["type"].as_str().unwrap();
    let data;
    let field = match typ {
        _ if slot["wire_class"].as_u64() == Some(1) => {
            let n = value.as_i64().or_else(|| value.as_str()?.parse().ok()).ok_or("expected signed integer")?;
            WireValue::Signed(n)
        }
        "str" | "call" => {
            let s = value.as_str().ok_or("expected string")?;
            if typ == "call" && !valid_call(s) { return Err("invalid callsign".into()); }
            WireValue::Bytes(s.as_bytes())
        }
        "potaref" | "sotaref" => {
            data = value.as_str().and_then(|s| write_station_ref(typ, s.trim()))
                .ok_or_else(|| format!("invalid {typ} value"))?;
            WireValue::Bytes(&data)
        }
        "latlon" => {
            let (lat, lon) = value.as_str().and_then(|s| s.split_once(',')).ok_or("invalid latlon value")?;
            let mut body = W::new();
            body.s(coordinate(lat, 9_000_000).ok_or("invalid latlon value")?);
            body.s(coordinate(lon, 18_000_000).ok_or("invalid latlon value")?);
            data = body.b;
            WireValue::Bytes(&data)
        }
        "image" => {
            let (label, arg) = value.as_str().and_then(|s| s.split_once(' ')).ok_or("expected image reference")?;
            let kind = IMAGE_KINDS.iter().position(|&s| s == label).and_then(|i| i.checked_add(1))
                .ok_or("unknown image reference kind")?;
            let mut body = W::new();
            body.u(kind as u64);
            if kind == 4 {
                let digest = decode_hex(arg).filter(|v| v.len() == 8).ok_or("expected 8-byte cached image hash")?;
                body.u8(1); // SHA-256 prefix
                body.b.extend_from_slice(&digest);
            } else {
                body.u(arg.parse().map_err(|_| "invalid image reference index")?);
            }
            data = body.b;
            WireValue::Bytes(&data)
        }
        t if enum_type(t).is_some() => {
            let index = if let Some(n) = value.as_u64() {
                if (t == "mode" && (n == 0 || n >= MODES.len() as u64))
                    || (t == "band" && n >= BAND_OTHER as u64) {
                    return Err("custom enum values require a label".into());
                }
                Some(n)
            } else {
                let s = value.as_str().ok_or("expected enum index or string")?;
                match t {
                    "band" => BANDS.iter().take(BAND_OTHER).position(|v|
                        v.replace(' ', "").eq_ignore_ascii_case(&s.trim().replace(' ', ""))).map(|i| i as u64),
                    "mode" => MODES.iter().enumerate().skip(1).find_map(|(i, v)| v.eq_ignore_ascii_case(s.trim()).then_some(i as u64)),
                    _ => slot["enum"].as_array().and_then(|items|
                        items.iter().position(|v| v.as_str() == Some(s))).and_then(|i| (i as u64).checked_add(1)),
                }
            };
            if let Some(n) = index {
                WireValue::Unsigned(n)
            } else {
                WireValue::Typed { type_id: enum_type(t).unwrap(), version: 0, payload: value.as_str().unwrap().as_bytes() }
            }
        }
        _ => {
            let mut body = Vec::new();
            encode_slot(&mut body, typ, value)?;
            data = body;
            let mut r = R::new(&data);
            match typ {
                "qsos" => WireValue::Bytes(&data),
                "snr" => WireValue::Signed(r.s().map_err(|e| e.to_string())?),
                _ => WireValue::Unsigned(r.u().map_err(|e| e.to_string())?),
            }
        }
    };
    keyed_slots::write_field(w, &Field { slot_id: slot["id"].as_u64().unwrap(), value: field })
        .map_err(|e| e.to_string())
}

fn encode_slot(w: &mut Vec<u8>, typ: &str, value: &Value) -> Result<(), String> {
    let s = value
        .as_str()
        .map(str::to_string)
        .unwrap_or_else(|| value.to_string());
    let s = s.trim();
    let bad = || format!("invalid {typ} value");
    let n = match typ {
        "str" => {
            push_rawstr(w, value.as_str().unwrap_or(s));
            return Ok(());
        }
        "uint" | "serial" => s.parse::<u64>().map_err(|_| bad())?,
        "power" => scaled_decimal(s, 1).ok_or_else(bad)?,
        "bool" => match s { "0" | "false" => 0, "1" | "true" => 1, _ => return Err(bad()) },
        "percent" => s.strip_suffix('%').unwrap_or(s).trim_end().parse::<u64>()
            .ok().filter(|&n| n <= 100).ok_or_else(bad)?,
        "snr" => {
            let n = i64::from(s.parse::<i32>().map_err(|_| bad())?);
            crate::encode::zz(n)
        }
        "grid" => grid_to_int(s).ok_or("enter a grid such as FM18ab")?,
        "utc" => {
            let t = s.trim_end_matches(['Z', 'z']).replace(':', "");
            if t.len() > 4 || !t.bytes().all(|b| b.is_ascii_digit()) {
                return Err(bad());
            }
            let t = t.parse::<u64>().map_err(|_| bad())?;
            if t / 100 > 23 || t % 100 > 59 {
                return Err("enter a UTC time such as 1432".into());
            }
            (t / 100).checked_mul(60).and_then(|h| h.checked_add(t % 100)).ok_or_else(bad)?
        }
        "date" => {
            let parts: Vec<u64> = s
                .split('-')
                .map(str::parse)
                .collect::<Result<_, _>>()
                .map_err(|_| bad())?;
            let [y, m, d] = parts[..] else {
                return Err(bad());
            };
            if !(2020..=9999).contains(&y) || !(1..=12).contains(&m) {
                return Err("use a date from 2020 onward".into());
            }
            let leap = |y: u64| y % 4 == 0 && (y % 100 != 0 || y % 400 == 0);
            let months = [
                31,
                if leap(y) { 29 } else { 28 },
                31,
                30,
                31,
                30,
                31,
                31,
                30,
                31,
                30,
                31,
            ];
            let month_idx = m.checked_sub(1).and_then(|m| usize::try_from(m).ok()).ok_or_else(bad)?;
            if d == 0 || months.get(month_idx).is_none_or(|&max| d > max) {
                return Err(bad());
            }
            let whole_years = (2020..y).try_fold(0u64, |days, year| days.checked_add(if leap(year) { 366 } else { 365 })).ok_or_else(bad)?;
            months.iter().take(month_idx).try_fold(whole_years, |days, month| days.checked_add(*month))
                .and_then(|days| days.checked_add(d)).and_then(|days| days.checked_sub(1)).ok_or_else(bad)?
        }
        "freq" => {
            let n = s.parse::<f64>().map_err(|_| bad())? * 10000.0;
            if !n.is_finite() || n < 0.0 || n >= u64::MAX as f64 {
                return Err(bad());
            }
            crate::casts::f64_u64(n.round())
        }
        "rst" => {
            if s.starts_with(['+', '-']) {
                let n = s.parse::<i32>().map_err(|_| bad())?;
                if !(-99..=99).contains(&n) {
                    return Err(bad());
                }
                n.checked_add(2099).and_then(|n| u64::try_from(n).ok()).ok_or_else(bad)?
            } else {
                if !(2..=3).contains(&s.len()) || !s.bytes().all(|b| b.is_ascii_digit()) {
                    return Err(bad());
                }
                s.parse::<u64>().map_err(|_| bad())?.checked_add(if s.len() == 2 { 1000 } else { 0 }).ok_or_else(bad)?
            }
        }
        "band" | "mode" => {
            let (names, fallback): (&[&str], usize) = if typ == "mode" {
                (&MODES, 0)
            } else {
                (&BANDS, BAND_OTHER)
            };
            let i = names
                .iter()
                .position(|v| v.replace(' ', "").eq_ignore_ascii_case(&s.replace(' ', "")))
                .unwrap_or(fallback);
            push_u(w, i as u64);
            if i == fallback {
                push_rawstr(w, value.as_str().unwrap_or(s));
            }
            return Ok(());
        }
        "qslreq" => QSL_REQ
            .iter()
            .position(|v| v.eq_ignore_ascii_case(s))
            .ok_or_else(bad)? as u64,
        "qsos" => {
            let rows = value.as_array().ok_or_else(bad)?;
            push_u(w, rows.len() as u64);
            for row in rows {
                for (i, (name, typ)) in [("call","str"), ("utc","utc"), ("band","band"), ("mode","mode"),
                    ("rst_s","rst"), ("rst_r","rst")].iter().enumerate() {
                    let field = row.get(*name).or_else(|| row.get(i)).ok_or("expected six QSO fields")?;
                    encode_slot(w, typ, field)?;
                }
            }
            return Ok(());
        }
        _ => return Err(bad()),
    };
    push_u(w, n);
    Ok(())
}

fn push_u(w: &mut Vec<u8>, mut v: u64) {
    loop {
        let x = u8::try_from(v & 0x7f).expect("masked seven-bit ULEB payload");
        v >>= 7;
        if v != 0 { w.push(x | 0x80); } else { w.push(x); return; }
    }
}

fn push_rawstr(w: &mut Vec<u8>, s: &str) {
    let d = s.as_bytes();
    push_u(w, d.len() as u64);
    w.extend_from_slice(d);
}

/// Template and theme names for an editor palette. The compiled cards stay in the pack.
pub fn palette() -> Value {
    let mf = manifest();
    let themes = mf["themes"].as_array().map(|arr| {
        arr.iter().map(|t| json!({
            "id": t["id"].as_u64().unwrap_or(0),
            "key": t["key"].as_str().unwrap_or(""),
            "accent": t.get("colors").and_then(|colors| colors.get("accent")).cloned().unwrap_or(Value::Null),
            "label": t["label"].as_str().unwrap_or(""),
        })).collect::<Vec<_>>()
    }).unwrap_or_default();
    let templates = mf["templates"].as_array().map(|arr| {
        arr.iter().map(|t| json!({
            "id": t["id"].as_u64().unwrap_or(0),
            "key": t["key"].as_str().unwrap_or(""),
            "label": t["label"].as_str().unwrap_or(""),
            "desc": t["desc"].as_str().unwrap_or(""),
            "orientation": t["orientation"].as_str().unwrap_or(""),
            "size": t["size"].clone(),
            "default_theme": t["default_theme"].as_u64().unwrap_or(1),
            "slots": t["slots"].clone(),
        })).collect::<Vec<_>>()
    }).unwrap_or_default();
    let mut slots = Vec::new();
    if let Some(obj) = mf["slots"].as_object() {
        let mut ids: Vec<u64> = obj.keys().filter_map(|k| k.parse().ok()).collect();
        ids.sort_unstable();
        for id in ids {
            let s = &obj[&id.to_string()];
            slots.push(json!({
                "id": id,
                "name": s["name"].as_str().unwrap_or(""),
                "type": s["type"].as_str().unwrap_or("str"),
                "label": s["label"].as_str().unwrap_or(""),
                "example": s["example"].as_str().unwrap_or(""),
            }));
        }
    }
    json!({ "ext_id": 67, "themes": themes, "templates": templates, "slots": slots })
}

fn hex(b: &[u8]) -> String {
    use std::fmt::Write;
    let mut s = String::with_capacity(b.len().saturating_mul(2));
    for x in b {
        // Formatting into a String cannot return an I/O error.
        write!(&mut s, "{x:02x}").expect("hex digit formatting");
    }
    s
}

#[cfg(test)]
mod receiver_tests {
    use super::*;

    #[test]
    fn cold_bundled_pack_ignores_caller_fuel_but_preserves_it() {
        let _request = crate::fuel::Scope::enter();
        assert!(crate::fuel::charge(crate::fuel::LIMIT));
        let cold = OnceLock::new();
        let pack = pack_cached(&cold).expect("complete pinned pack with empty receive budget");
        assert_eq!(pack.compiled.len(), 364);
        assert!(std::ptr::eq(pack, pack_cached(&cold).unwrap()));
        assert_eq!(crate::fuel::remaining(), 0);
        assert!(!crate::fuel::charge(1));
    }

    #[test]
    fn template_grid_bounds() {
        let _request = crate::fuel::Scope::enter();
        let cases: Value = serde_json::from_str(include_str!("../../../conformance/security/template-grid.json")).unwrap();
        for row in cases["wire"].as_array().unwrap() {
            let raw = decode_hex(&format!("0801{}", row["slots_hex"].as_str().unwrap())).unwrap();
            let r = decode_ref(&raw);
            if let Some(grid) = row["grid"].as_str() {
                assert!(matches!(r.unwrap().slots.get("grid"), Some(SlotVal::Text(got)) if got == grid));
                let input = row["input"].as_str().unwrap_or(grid);
                assert_eq!(grid_to_int(input), row["code"].as_u64());
                let spec = json!({"slots": {"grid": input}});
                assert_eq!(encode_ref(&spec, 1, None).unwrap(), raw, "{input}");
            } else {
                assert!(r.is_err(), "{row}");
            }
        }
        for grid in cases["invalid_text"].as_array().unwrap() {
            assert!(encode_ref(&json!({"slots": {"grid": grid}}), 1, None).is_err(), "{grid}");
        }
    }

    #[test]
    fn palette_override_updates_checked_channels() {
        let chunk = json!({"ops": [
            ["COLOR", ROLE_SLOT0, 0, 0, 0], ["COLOR", ROLE_SLOT0, 9]
        ]});
        assert_eq!(apply_overrides(&chunk, &[(0, 10, 20, 30)]), json!({"ops": [
            ["COLOR", ROLE_SLOT0, 10, 20, 30], ["COLOR", ROLE_SLOT0, 9]
        ]}));
    }

    #[test]
    fn checked_receive_formatting_preserves_ordinary_values() {
        assert_eq!(date_from_days(0).unwrap(), "2020-01-01");
        assert_eq!(date_from_days(59).unwrap(), "2020-02-29");
        assert_eq!(date_from_days(366).unwrap(), "2021-01-01");
        assert_eq!(dec_rst(599).unwrap(), "599");
        assert_eq!(dec_rst(1059).unwrap(), "59");
        assert_eq!(dec_rst(2096).unwrap(), "-03");
        assert_eq!(freq_text(140740), "14.074");
        let flat = HashMap::from([("grid".into(), "AA00".into())]);
        assert_eq!(expand_field("Locator{? [{grid}]?}{? {name}?}", &flat).unwrap(), "Locator [AA00]");
        assert_eq!(decode_hex("A100").unwrap(), [0xA1, 0]);
        assert!(decode_hex("A").is_none());
    }

    #[test]
    fn unreadable_template_notice_keeps_the_next_chunk() {
        let good = json!({"type": "D", "ops": [["NOP"]]});
        let mut chunks = vec![json!({"type": "x", "ext_id": 67, "data": {"$hex": ""}}), good.clone()];
        let mut notices = Vec::new();
        expand(&mut chunks, &mut notices);
        assert_eq!(chunks.last(), Some(&good));
        assert_eq!(notices.len(), 1);
        assert!(notices.first().unwrap().starts_with("A template reference could not be read"));
    }

    #[test]
    fn compact_vectors() {
        let _request = crate::fuel::Scope::enter();
        let cases: Value = serde_json::from_str(include_str!("../../../spec/library/compact-vectors.json")).unwrap();
        for case in cases.as_array().unwrap() {
            let ordinary = decode_hex(case["ordinary"].as_str().unwrap()).unwrap();
            let compact = decode_hex(case["compact"].as_str().unwrap()).unwrap();
            assert_eq!(crate::compact_slots::group_candidate(&keyed_slots::decode(&mut R::new(&ordinary)).unwrap()).unwrap(), compact);
            assert_eq!(crate::compact_slots::unpack(&mut R::new(&compact)).unwrap(), ordinary);
        }
    }

    #[test]
    fn frozen_family_fallbacks() {
        let cases: Vec<Value> = serde_json::from_str(include_str!("../../../spec/library/family-fallback-vectors.json")).unwrap();
        for case in cases {
            let _scope = crate::fuel::Scope::enter();
            let raw = decode_hex(case["hex"].as_str().unwrap()).unwrap();
            let mut r = decode_ref(&raw).unwrap();
            assert_eq!(r.slots["power_w"].display(), "5");
            let pk = pack().unwrap();
            let (alias, theme, title, notice) = resolve(&r, pk);
            assert!(notice.unwrap().contains("default layout"));
            let expected = if let Some(id) = case["template"].as_u64() {
                r.template = id;
                r.style = case["style"].as_u64();
                let (a, t, name, _) = resolve(&r, pk);
                (a, t, name)
            } else {
                (None, 2, "Extra fields")
            };
            assert_eq!((alias, theme, title), expected, "{}", case["name"]);
        }
    }

    #[test]
    fn design_unbinds_duplicate_identity_slots_and_preserves_unknown_fields() {
        let _scope = crate::fuel::Scope::enter();
        let fields = [
            Field { slot_id: 1, value: WireValue::Bytes(b"W1AW") },
            Field { slot_id: 2000, value: WireValue::Bytes(b"opaque") },
            Field { slot_id: 1, value: WireValue::Bytes(b"K2XYZ") },
        ];
        let mut raw = vec![8, 2];
        raw.extend(crate::short_slots::keyed_count(keyed_slots::encode(&fields).unwrap()));
        let scrubbed = unbind_station(&raw).unwrap();
        let mut reader = R::new(&scrubbed);
        let (_, header) = read_ref_header(&mut reader).unwrap();
        assert_eq!(header.template, 2);
        let ordinary = crate::short_slots::decode_list(&mut reader).unwrap();
        let kept = keyed_slots::decode(&mut R::new(&ordinary)).unwrap();
        assert_eq!(kept, [Field { slot_id: 2000, value: WireValue::Bytes(b"opaque") }]);
        assert_eq!(unbind_station(&scrubbed).unwrap(), scrubbed);

        // Legacy slot list with a literal callsign followed by a band enum.
        let legacy = [0, 2, 2, 1, 8, b'W', b'1', b'A', b'W', 7, 5];
        assert_eq!(unbind_station(&legacy).unwrap(), [0, 2, 1, 7, 5]);
    }

    #[test]
    fn receiver_fallback_vectors() {
        let cases: Vec<Value> = serde_json::from_str(include_str!("../../../spec/library/receiver-fallback-vectors.json")).unwrap();
        for case in cases {
            let _scope = crate::fuel::Scope::enter();
            let raw = decode_hex(case["hex"].as_str().unwrap()).unwrap();
            let r = decode_ref(&raw).unwrap();
            let (alias, theme, _, note) = resolve(&r, pack().unwrap());
            assert_eq!(alias, case["alias"].as_u64(), "{}", case["name"]);
            assert_eq!(Some(theme), case["theme"].as_u64());
            match case["note"].as_str() {
                Some(expected) => assert!(note.unwrap().contains(expected)),
                None => assert!(note.is_none()),
            }
            let mut chunks = vec![json!({"type":"x", "ext_id":67, "data":{"$hex":case["hex"]}})];
            let rows = expand(&mut chunks, &mut Vec::new());
            let values: Vec<_> = rows.iter().map(|row| json!([row["id"], row["label"], row["value"]])).collect();
            assert_eq!(json!(values), case["extras"], "{}", case["name"]);
            assert_eq!(chunks[0]["type"], if alias.is_some() { "T" } else { "D" });
        }
    }

    #[test]
    fn filled_alternate_art_card_wire_sizes() {
        let catalog: Value = serde_json::from_str(include_str!(
            "../../../spec/library/art-styles/catalog-v1.json"
        )).unwrap();
        let mut sizes = Vec::new();
        for style in catalog["styles"].as_array().unwrap() {
            for view in style["views"].as_array().unwrap().iter().filter(|v| v["art_variant"] == 1) {
                let _scope = crate::fuel::Scope::enter();
                let animated = view["animated"] == true;
                let mut switches = Vec::new();
                if animated { switches.push((13, 1)); }
                let mut spec = json!({"template":view["template_id"], "lib_version":2,
                    "style":view["style_id"], "switches":switches,
                    "slots":{"call":"K2XYZ", "grid":"FN31PR", "freq":"14.250", "mode":"SSB"}});
                let air_size = |spec: &Value| {
                    let wire = card(spec).unwrap();
                    let doc = decode::decode(&wire, Policy::Reject).unwrap();
                    crate::encode_for_air(&doc.value).unwrap().len()
                };
                let default_size = air_size(&spec);
                switches.push((14, 1));
                spec["switches"] = json!(switches);
                let size = air_size(&spec);
                assert_eq!(size - default_size, if animated { 2 } else { 3 });
                sizes.push(size);
            }
        }
        assert_eq!(sizes.len(), 242);
        assert_eq!((sizes.iter().min(), sizes.iter().max()), (Some(&49), Some(&51)));
    }

    #[test]
    fn art_style_vectors() {
        let cases: Vec<Value> = serde_json::from_str(include_str!(
            "../../../spec/library/art-style-vectors.json"
        )).unwrap();
        for case in cases {
            let _scope = crate::fuel::Scope::enter();
            let name = case["name"].as_str().unwrap();
            let spec = &case["spec"];
            let raw = decode_hex(case["tplref_hex"].as_str().unwrap()).unwrap();
            let template = spec["template"].as_u64().unwrap();
            assert_eq!(encode_ref(spec, template, None).unwrap(), raw, "{name}");
            let r = decode_ref(&raw).unwrap();
            assert_eq!(r.template, template, "{name}");
            assert_eq!(r.style, spec["style"].as_u64(), "{name}");
            assert_eq!(r.lib_version, Some(2), "{name}");
            assert_eq!(json!(r.switches), spec["switches"], "{name}");
            let expected_slots = spec["slots"].as_object().unwrap();
            assert_eq!(r.slots.len(), expected_slots.len(), "{name}");
            for (key, value) in expected_slots {
                // Decoded grids lowercase the subsquare, and numeric slots use text.
                let expected = match (key.as_str(), value) {
                    ("grid", Value::String(grid)) => {
                        let mut grid = grid.to_ascii_uppercase();
                        if let Some(suffix) = grid.get_mut(4..) {
                            suffix.make_ascii_lowercase();
                        }
                        grid
                    }
                    (_, Value::Number(number)) => number.to_string(),
                    _ => value.as_str().unwrap().to_owned(),
                };
                let actual = match r.slots.get(key) {
                    Some(SlotVal::Text(text)) => Some(text.as_str()),
                    _ => None,
                };
                assert_eq!(actual, Some(expected.as_str()), "{name}: slot {key}");
            }

            let expected = &case["v1_fallback"];
            let (alias, theme, _, notice) = resolve_v1(&r, pack().unwrap());
            assert_eq!(json!(alias), expected["alias"], "{name}");
            assert_eq!(json!(theme), expected["theme"], "{name}");
            assert!(notice.unwrap().contains(expected["notice_substring"].as_str().unwrap()));

        }
    }

    #[cfg(feature = "bundled-art")]
    fn keyed_art(prefix: &[u8], fields: &[Field]) -> (Vec<String>, Vec<(u64, String)>) {
        let mut raw = prefix.to_vec();
        raw.extend(keyed_slots::encode(fields).unwrap());
        let mut chunks = vec![json!({"type":"x", "ext_id":67, "data":{"$hex":hex(&raw)}})];
        let mut notices = Vec::new();
        let extras = expand(&mut chunks, &mut notices);
        assert!(notices.is_empty());
        let text = chunks.iter().flat_map(|c| c["ops"].as_array().unwrap()).filter(|op| op[0] == "TEXT")
            .map(|op| op[2].as_str().unwrap().to_owned()).collect();
        let rows = extras.iter().map(|r| (r["id"].as_u64().unwrap(), r["value"].as_str().unwrap().to_owned())).collect();
        (text, rows)
    }

    #[cfg(feature = "bundled-art")]
    #[test]
    fn keyed_art_power_uses_watts_and_preserves_unplaced_values() {
        let prefix = [0x58, 2, 0xd7, 1, 32];
        for (value, label) in [(50, "5 W"), (55, "5.5 W")] {
            let (text, extras) = keyed_art(&prefix, &[
                Field { slot_id: 19, value: WireValue::Unsigned(9) },
                Field { slot_id: 97, value: WireValue::Unsigned(1) },
                Field { slot_id: 97, value: WireValue::Unsigned(value) },
                Field { slot_id: 122, value: WireValue::Unsigned(55) },
                Field { slot_id: 2000, value: WireValue::Bytes(b"opaque") },
            ]);
            assert!(text.iter().any(|t| t == label));
            assert_eq!(extras, [(19, "9".into()), (97, "0.1".into()), (122, "5.5".into()), (2000, "opaque".into())]);
        }
        let (text, extras) = keyed_art(&prefix, &[
            Field { slot_id: 97, value: WireValue::Bytes(&[0]) },
            Field { slot_id: 19, value: WireValue::Unsigned(5) },
        ]);
        assert!(text.iter().any(|t| t == "5 W"));
        assert_eq!(extras, [(97, "00".into())]);
    }

    #[cfg(feature = "bundled-art")]
    #[test]
    fn sota_station_displays_qrp_as_an_optional_label() {
        for (value, expected) in [(1, "QRP · CW"), (0, "CW")] {
            let (text, extras) = keyed_art(&[0x58, 2, 0xd7, 1, 66], &[
                Field { slot_id: 8, value: WireValue::Unsigned(2) },
                Field { slot_id: 101, value: WireValue::Unsigned(value) },
            ]);
            assert!(text.iter().any(|line| line == expected));
            assert!(text.iter().all(|line| !line.contains("0 · CW") && !line.contains("1 · CW")));
            assert!(extras.is_empty());
        }
    }

    #[cfg(feature = "bundled-art")]
    #[test]
    fn maritime_position_draws_only_complete_coordinates() {
        for (payload, label) in [
            (&[0, 0][..], Some("0.00000, 0.00000 · /MM")), (&[1, 4], Some("-0.00001, 0.00002 · /MM")),
            (&[0], None), (&[0, 0, 0], None), (&[255; 10], None),
        ] {
            let (text, extras) = keyed_art(&[0x58, 2, 51, 76], &[Field { slot_id: 50, value: WireValue::Bytes(payload) }]);
            assert!(text.iter().all(|t| !t.contains('\0') && !t.is_empty()));
            if let Some(label) = label {
                assert!(text.iter().any(|t| t == label));
                assert!(extras.is_empty());
            } else {
                assert!(!text.iter().any(|t| t.contains("/MM")));
                assert_eq!(extras, [(50, hex(payload))]);
            }
        }
    }

    #[cfg(feature = "bundled-art")]
    #[test]
    fn art_paper_is_local_to_its_page_and_layer() {
        let payload = "5802284800"; // Field Day Ops CQ, empty slots.
        let reference = json!({"type":"x", "ext_id":67, "data":{"$hex":payload}});
        let mut explicit = {
            let _scope = crate::fuel::Scope::enter();
            art::expand(&decode_ref(&decode_hex(payload).unwrap()).unwrap()).unwrap().unwrap().0
        };
        // In the explicit stream the H supplies shared resources and the
        // full-canvas rectangle draws on pass 0 alongside the card.
        let header = &mut explicit[0];
        let paint = header["bg"].take();
        header["bg"] = json!(0);
        let paper = json!({"type":"D", "pass":0, "ops":[
            ["FILL",paint], ["STROKE",0], ["RECT",[0,0],header["w"],header["h"]]
        ]});
        explicit.insert(1, paper);

        for card_page in [0, 1] {
            for hidden in [0, 1] {
                let render = |card: &[Value], page| {
                    let mut chunks = vec![
                        json!({"type":"H","w":640,"h":400,"bg":2,
                               "ops":[["COLOR",240,255,0,0],["LAYER",0,hidden,"Art"]]}),
                        json!({"type":"D","pass":1,"ops":[["FILL",241],["STROKE",0],["RECT",[20,20],50,50]]}),
                        json!({"type":"G","page":card_page,"title":"Art"}),
                    ];
                    chunks.extend_from_slice(card);
                    chunks.push(json!({"type":"G","page":1-card_page,"title":""}));
                    chunks.push(json!({"type":"D","pass":1,"ops":[
                        ["FILL",17],["STROKE",0],["RECT",[80,20],50,50],["USE",1,[170,50],16]
                    ]}));
                    let bytes = crate::encode_doc(&json!({"version":1,"libset":1,"chunks":chunks})).unwrap();
                    let view = crate::render_doc(&bytes, 0.0, page);
                    assert!(view.notices.is_empty(), "{:?}", view.notices);
                    view.svg
                };
                for page in [0, 1] {
                    let svg = render(std::slice::from_ref(&reference), page);
                    assert!(svg == render(&explicit, page), "card page {card_page}, view {page}, hidden {hidden}");
                    if page == 0 && card_page == 1 {
                        let out = python::command().args(["-c", r#"
import io, sys
from cairosvg import svg2png
from PIL import Image
image = Image.open(io.BytesIO(svg2png(bytestring=sys.argv[1].encode()))).convert("RGB")
assert image.getpixel((40, 40)) == (255, 0, 0)
assert image.getpixel((100, 40)) == (29, 127, 210)
"#, &svg]).output().unwrap();
                        assert!(out.status.success(), "{}", String::from_utf8_lossy(&out.stderr));
                    }
                }
            }
        }
    }

    #[cfg(feature = "bundled-art")]
    #[test]
    fn bundled_animation_tracks_follow_document_order() {
        let payload = "78022848010d0100"; // Animated Field Day Ops CQ, empty slots.
        let reference = json!({"type":"x", "ext_id":67, "data":{"$hex":payload}});
        let art = {
            let _scope = crate::fuel::Scope::enter();
            art::expand(&decode_ref(&decode_hex(payload).unwrap()).unwrap()).unwrap().unwrap().0
        };
        let canvas = json!({"type":"H", "w":art[0]["w"], "h":art[0]["h"], "bg":0, "ops":[]});
        let outer = json!({"type":"A", "ops":[["TRACK",311,0,0,[[0,90],[400,90]]]]});
        let encode = |card: &[Value], outer_first: bool| {
            let mut chunks = vec![canvas.clone()];
            chunks.extend_from_slice(card);
            chunks.insert(if outer_first { 1 } else { chunks.len() }, outer.clone());
            crate::encode_doc(&json!({"version":1, "libset":1, "chunks":chunks})).unwrap()
        };
        let reference = std::slice::from_ref(&reference);
        let pairs = [true, false].map(|first| (encode(reference, first), encode(&art, first)));
        for t in [0.0, 0.75, 1.5] {
            let frames = pairs.each_ref().map(|(reference, explicit)| {
                let actual = crate::render_doc(reference, t, 0);
                let expected = crate::render_doc(explicit, t, 0);
                assert!(actual.notices.is_empty() && expected.notices.is_empty());
                assert!(actual.svg == expected.svg, "reference differs from explicit art at {t}s");
                actual.svg
            });
            assert!(frames[0] != frames[1], "track order should change the frame at {t}s");
        }
    }

    #[cfg(feature = "bundled-art")]
    #[test]
    fn art_text_matches_python_and_geometry_matches_the_selected_asset() {
        let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let output = python::command()
            .current_dir(&root).env("PYTHONPATH", "scribe").arg("scribe/tests/test_art_styles_expand.py")
            .output().expect("run art reference receiver");
        assert!(output.status.success(), "{}", String::from_utf8_lossy(&output.stderr));
        let mut count = 0;
        for line in String::from_utf8(output.stdout).unwrap().lines() {
            let _scope = crate::fuel::Scope::enter();
            let (raw, path, edits): (String, String, Vec<(usize, usize, Option<Value>)>) = serde_json::from_str(line).unwrap();
            let extension = json!({"type":"x","ext_id":67,"data":{"$hex":raw}});
            let mut chunks = vec![extension.clone()];
            let mut notices = Vec::new();
            expand(&mut chunks, &mut notices);
            assert!(notices.is_empty(), "{path}: {notices:?}");
            let bytes = std::fs::read(root.join("spec/library/art-styles").join(&path)).unwrap();
            let mut drawing = decode::decode(&bytes, Policy::Reject).unwrap().value;
            // The oracle emits edits in descending order of original op index.
            for (ci, oi, replacement) in edits {
                let ops = drawing["chunks"][ci]["ops"].as_array_mut().unwrap();
                assert_eq!(ops[oi][0], "TEXT", "{path}");
                if let Some(op) = replacement {
                    assert_eq!(ops[oi][1], op[1], "{path}");
                    ops[oi] = op;
                } else {
                    ops.remove(oi);
                }
            }
            assert_eq!(chunks[0].as_object_mut().unwrap().remove("art_canvas"), Some(json!(true)));
            assert_eq!(chunks.as_slice(), drawing["chunks"].as_array().unwrap(), "{path}");
            if count < 10 {
                let bare = json!({"version":1,"libset":1,"caps":0,"chunks":[extension]});
                let reference = crate::render_doc(&crate::encode_doc(&bare).unwrap(), 0.75, 0);
                let filled = crate::render_doc(&crate::encode_doc(&drawing).unwrap(), 0.75, 0);
                assert_eq!(reference.notices, filled.notices, "{path}");
                assert_eq!(reference.timeline, filled.timeline, "{path}");
                assert_eq!(reference.svg, filled.svg, "{path}");
            }
            count += 1;
        }
        assert_eq!(count, 10 + 2 * 680);
    }

    #[test]
    fn art_lite_uses_the_oriented_starter_and_preserves_the_wire_reference() {
        let cases: Vec<Value> = serde_json::from_str(include_str!(
            "../../../spec/library/art-style-vectors.json")).unwrap();
        for case in cases {
            let _scope = crate::fuel::Scope::enter();
            let raw = case["tplref_hex"].as_str().unwrap();
            let reference = decode_ref(&decode_hex(raw).unwrap()).unwrap();
            let style = reference.style.unwrap();
            let alias = (if reference.template == 27 { 1 } else { 5 }) + style % 2;
            let x = json!({"type":"x","ext_id":67,"data":{"$hex":raw}});
            let mut chunks = vec![x.clone()];
            let mut notices = Vec::new();
            expand_received(&mut chunks, &mut notices, &Value::Null, false);
            assert_eq!(notices, ["Shown with the default style."]);
            let pk = pack().unwrap();
            let expected = &pk.compiled[&(alias, pk.templates[&alias].default_theme)];
            assert_eq!(chunks[0]["ops"], expected["ops"]);
            assert_eq!(chunks[0]["tid"], expected["tid"]);
            assert_eq!(chunks[1]["type"], "F");

            let doc = json!({"version":1, "libset":1,"caps":0,"chunks":[x]});
            let wire = crate::encode_doc(&doc).unwrap();
            let picture = crate::render_doc(&wire, 0.75, 0);
            assert!(picture.width > 0 && picture.height > 0);
            #[cfg(feature = "bundled-art")]
            {
                assert_eq!(!picture.timeline.is_null(), reference.switches.contains(&(13, 1)));
            }
            let received = decode::decode(&wire, Policy::Reject).unwrap();
            assert_eq!(received.value["chunks"][0]["data"]["$hex"], raw);
            assert_eq!(crate::encode_doc(&received.value).unwrap(), wire);
        }
    }

    #[test]
    fn art_lite_preserves_unplaced_slots_in_received_order() {
        for style in [72, 73] {
            for (name, qth) in [(false, false), (true, false), (false, true), (true, true)] {
                let _scope = crate::fuel::Scope::enter();
                let mut fields = vec![("freq", "14.250"), ("grid", "FN31PR"), ("call", "K2XYZ"), ("mode", "SSB")];
                if name { fields.push(("name", "DEMO STATION")); }
                if qth { fields.push(("qth", "Salem")); }
                let mut block = W::new();
                block.u(fields.len() as u64);
                for (key, value) in fields {
                    let slot = registry_slots().iter().find(|s| s["name"] == key).unwrap();
                    write_keyed_slot(&mut block, slot, &json!(value)).unwrap();
                }
                let mut raw = vec![0x58, 2, 40, style];
                raw.extend(block.b);
                let mut chunks = vec![json!({"type":"x", "ext_id":67, "data":{"$hex":hex(&raw)}})];
                let mut notices = Vec::new();
                let rows = expand_received(&mut chunks, &mut notices, &Value::Null, false);
                assert_eq!(notices, ["Shown with the default style."]);
                let mut expected = vec!["14.250"];
                if style == 72 && !name && qth { expected.push("Salem"); }
                assert_eq!(rows.iter().map(|row| row["value"].as_str().unwrap()).collect::<Vec<_>>(), expected);
                let drawn = chunks[1]["values"].as_array().unwrap();
                for (value, present) in [("14.250", true), ("20m", true), ("FN31pr", true), ("K2XYZ", true), ("SSB", true),
                                         ("DEMO STATION", name), ("Salem", qth)] {
                    assert_eq!(drawn.iter().any(|s| s.as_str().unwrap().contains(value)), present && !expected.contains(&value));
                }
            }
        }
    }

    #[cfg(not(feature = "bundled-art"))]
    #[test]
    fn lite_fallback_paints_only_its_page_and_layer() {
        for (card_page, hidden) in [(1, 0), (0, 1), (0, 0)] {
            let doc = json!({"version":1, "libset":1, "chunks":[
                {"type":"H","w":640,"h":400,"bg":2,"ops":[["COLOR",240,255,0,0],["LAYER",0,hidden,"Art"]]},
                {"type":"D","pass":1,"ops":[["FILL",241],["STROKE",0],["RECT",[20,20],50,50]]},
                {"type":"G","page":card_page,"title":"Art"},
                {"type":"x","ext_id":67,"data":{"$hex":"5802284800"}}
            ]});
            let wire = crate::encode_doc(&doc).unwrap();
            let view = crate::render_doc(&wire, 0.0, 0);
            assert_eq!(view.notices, ["Shown with the default style."]);
            if card_page == 1 || hidden == 1 {
                assert_eq!((view.width, view.height), (640, 400));
                let out = python::command().args(["-c", r#"
import io, sys
from cairosvg import svg2png
from PIL import Image
image = Image.open(io.BytesIO(svg2png(bytestring=sys.argv[1].encode()))).convert("RGB")
assert image.getpixel((40, 40)) == (255, 0, 0)
"#, &view.svg]).output().unwrap();
                assert!(out.status.success(), "{}", String::from_utf8_lossy(&out.stderr));
            } else {
                assert_eq!((view.width, view.height), (640, 408));
            }
        }
    }

    #[test]
    fn field_day_portrait_lite_forward() {
        let wire = decode_hex(concat!("89534352420d0a1a01000148059803800500875a781843580228490406054b32",
                                      "58595a10c999ed0220012ca4d9089962")).unwrap();
        let received = decode::decode(&wire, Policy::Reject).unwrap().value;
        let mut drawing = received["chunks"].as_array().unwrap().clone();
        let mut notices = Vec::new();
        let rows = expand_received(&mut drawing, &mut notices, &Value::Null, false);
        assert_eq!(notices, ["Shown with the default style."]);
        assert_eq!(drawing[2]["values"], json!(["K2XYZ", "", "", "", "", "", "73 and best wishes",
                                                 "", "", "20m", "SSB", "FN31pr"]));
        assert_eq!(rows, [json!({"id":11, "label":"Frequency MHz", "value":"14.250"})]);
        assert_eq!(crate::encode_doc(&received).unwrap(), wire);
    }

    #[test]
    fn lite_qso_fields() {
        for (freq, band, expected) in [(Some("14.250"), None, "20m"), (Some("14.250"), Some("40m"), "40 m"),
            (Some("14.350"), None, "20m"), (Some("14.3501"), None, ""), (None, None, "")] {
            let _scope = crate::fuel::Scope::enter();
            let mut spec = json!({"style":73, "lib_version":2, "slots":{"date":"2026-12-29", "utc":"0000"}});
            if let Some(f) = freq { spec["slots"]["freq"] = json!(f); }
            if let Some(b) = band { spec["slots"]["band"] = json!(b); }
            let raw = encode_ref(&spec, 40, None).unwrap();
            let mut chunks = vec![json!({"type":"x","ext_id":67,"data":{"$hex":hex(&raw)}})];
            let rows = expand_received(&mut chunks, &mut Vec::new(), &Value::Null, false);
            let values = chunks[1]["values"].as_array().unwrap();
            assert_eq!(&values[7..10], [json!("2026-12-29"), json!("0000"), json!(expected)]);
            assert_eq!(rows.iter().map(|r| r["value"].as_str().unwrap()).collect::<Vec<_>>(),
                       freq.into_iter().collect::<Vec<_>>());
        }
    }

    #[test]
    fn ordinary_minimal_portrait_display() {
        for (template, mut spec) in [(27, json!({"lib_version":1,"style":4})), (6, json!({}))] {
            let _scope = crate::fuel::Scope::enter();
            spec["slots"] = json!({"call":"K2XYZ","freq":"14.250","grid":"FN31PR","mode":"SSB"});
            let raw = encode_ref(&spec, template, None).unwrap();
            let mut chunks = vec![json!({"type":"x","ext_id":67,"data":{"$hex":hex(&raw)}})];
            let rows = expand_received(&mut chunks, &mut Vec::new(), &Value::Null, false);
            assert_eq!(chunks[1]["values"], json!(["K2XYZ", "", "", "", "", "", "73 and best wishes",
                                                   "", "", "", "SSB", ""]));
            assert_eq!(rows, [json!({"id":11, "label":"Frequency MHz", "value":"14.250"})]);
        }
    }

    #[test]
    fn art_switch_defaults_are_omitted_only_on_fresh_cards() {
        let _scope = crate::fuel::Scope::enter();
        let mut spec = json!({"style":72, "lib_version":2, "slots":{}});
        let omitted = encode_ref(&spec, 40, None).unwrap();
        assert_eq!(hex(&omitted), "5802284800");
        for switches in [json!([[13,0]]), json!([[14,0]]), json!([[13,0],[14,0]])] {
            spec["switches"] = switches;
            assert_eq!(encode_ref(&spec, 40, None).unwrap(), omitted);
        }
        spec["lib_version"] = json!(1);
        assert_eq!(hex(&encode_ref(&spec, 40, None).unwrap()), "78012848020d000e0000");
        spec["lib_version"] = json!(2);
        spec["switches"] = json!([[13,1],[6,0],[14,1]]);
        assert_eq!(hex(&encode_ref(&spec, 40, None).unwrap()), "78022848030d0106000e0100");
        spec["switches"] = json!([[13,0],[14,1]]);
        assert_eq!(hex(&encode_ref(&spec, 40, None).unwrap()), "78022848010e0100");

        let raw = "78022848020d000e0000";
        let x = json!({"type":"x","ext_id":67,"data":{"$hex":raw}});
        let doc = json!({"version":1,"libset":1,"caps":0,"chunks":[x]});
        let wire = crate::encode_doc(&doc).unwrap();
        let received = decode::decode(&wire, Policy::Reject).unwrap();
        assert_eq!(received.value["chunks"][0]["data"]["$hex"], raw);
        assert_eq!(crate::encode_doc(&received.value).unwrap(), wire);
    }

    #[test]
    fn repeated_art_switches_use_the_last_value_on_fresh_cards() {
        let _scope = crate::fuel::Scope::enter();
        for key in [13, 14] {
            for (first, last) in [(0, 1), (1, 0), (1, 1)] {
                let mut switches = Vec::new();
                if key == 14 { switches.push((13, 1)); }
                let mut expected = switches.clone();
                if last != 0 { expected.push((key, last)); }
                switches.extend([(key, first), (key, last)]);
                let spec = json!({"style":96, "lib_version":2, "switches":switches});
                let fresh = encode_ref(&spec, 40, None).unwrap();
                assert_eq!(decode_ref(&fresh).unwrap().switches, expected);

                let mut raw = vec![0x78, 2, 40, 96, switches.len() as u8];
                for (key, value) in switches { raw.extend([key as u8, value as u8]); }
                raw.push(0);
                let form = read_card(&hex(&raw)).unwrap();
                assert_eq!(encode_ref(&form, 40, None).unwrap(), raw);
            }
        }
    }

    #[test]
    fn explicit_default_art_switches_round_trip_through_the_editor() {
        let raw = "78022848020d000e0000";
        let mut form = read_card(raw).unwrap();
        assert_eq!(form["switches"], json!([[13,0],[14,0]]));
        let payload = |form: &Value| {
            let wire = card(form).unwrap();
            let doc = decode::decode(&wire, Policy::Reject).unwrap();
            doc.value["chunks"].as_array().unwrap().iter().find(|c| c["type"] == "x")
                .unwrap()["data"]["$hex"].as_str().unwrap().to_owned()
        };
        assert_eq!(payload(&form), raw);
        form["switches"] = json!([[13,1],[14,0]]);
        assert_eq!(payload(&form), "78022848010d0100");
        // A redundant explicit pack ID would still be lost by the form.
        assert!(read_card("7c01022848020d000e0000").is_err());
    }

    #[cfg(feature = "bundled-art")]
    #[test]
    fn art_switches_degrade_by_animation_then_palette() {
        for (style, requested, selected) in [(32, vec![(13, 1), (14, 1)], vec![]),
            (34, vec![(13, 1), (14, 1)], vec![(13, 1)]),
            (72, vec![(13, 1), (14, 1), (999, 1)], vec![(13, 1), (14, 1)])] {
            let expand_view = |switches| {
                let _scope = crate::fuel::Scope::enter();
                let spec = json!({"style":style, "lib_version":2, "switches":switches, "slots":{}});
                let raw = encode_ref(&spec, 40, None).unwrap();
                art::expand(&decode_ref(&raw).unwrap()).unwrap().unwrap().0
            };
            assert_eq!(expand_view(requested), expand_view(selected));
        }
    }

    #[test]
    fn keyed_headers_in_the_editor_and_receiver() {
        let _request = crate::fuel::Scope::enter();
        let cases: Value = serde_json::from_str(include_str!("../../../spec/library/tplref-header-vectors.json")).unwrap();
        for case in cases.as_array().unwrap() {
            let raw = case["hex"].as_str().unwrap();
            let spec = &case["spec"];
            assert_eq!(hex(&encode_ref(spec, 1, spec["theme"].as_u64()).unwrap()), raw);
            let restored = read_card(raw).unwrap();
            for (key, expected) in spec.as_object().unwrap() {
                assert_eq!(&restored[key], expected, "{}", case["name"]);
            }
        }
    }

    #[test]
    fn version_zero_and_cached_image_boundaries() {
        let _request = crate::fuel::Scope::enter();
        assert!(decode_ref(&decode_hex("48001b00").unwrap()).is_err());
        assert!(encode_ref(&json!({"lib_version": 0}), 27, None).is_err());
        for body in ["04", "040100010203040506", "0401000102030405060708"] {
            let raw = format!("080101ae05{:02x}{body}", body.len() / 2);
            assert!(decode_ref(&decode_hex(&raw).unwrap()).is_err(), "{body}");
        }
        let r = decode_ref(&decode_hex("080102ae050304feaa4c05").unwrap()).unwrap();
        assert!(!r.slots.contains_key("logo"));
        assert!(matches!(r.slots.get("power_w"), Some(SlotVal::Text(n)) if n == "5"));
    }

    #[test]
    fn historical_stx1_string_is_read_only() {
        let _request = crate::fuel::Scope::enter();
        let alpha = decode_hex("00050117195b0c7a32136447841e257ec0").unwrap();
        let reference = decode_ref(&alpha).unwrap();
        assert!(matches!(reference.slots.get("message"), Some(SlotVal::Text(s)) if s == "Riverbend radio club"));
        let spec = json!({"template": 5, "slots": {"message": "Riverbend radio club"}});
        let keyed = encode_ref(&spec, 5, None).unwrap();
        assert_ne!(keyed.first().unwrap() & 8, 0);
        let restored = decode_ref(&keyed).unwrap();
        assert!(matches!(restored.slots.get("message"), Some(SlotVal::Text(s)) if s == "Riverbend radio club"));
    }

    #[test]
    fn keyed_alias_shipped() {
        check_writer_parity(&["tools/inventory_tplref.py", "--require-keyed", "--parity-cases"]);
    }

    #[test]
    fn alpha_budget_writer_parity() {
        check_writer_parity(&["tools/check_slot_budgets.py", "--parity-cases"]);
    }

    fn check_writer_parity(args: &[&str]) {
        let _request = crate::fuel::Scope::enter();
        let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let python = std::env::var("SCRIBE_PYTHON").unwrap_or_else(|_| "python3".into());
        let run = std::process::Command::new(python)
            .current_dir(root)
            .args(args)
            .output().expect("run the Python reference");
        assert!(run.status.success(), "{}", String::from_utf8_lossy(&run.stderr));
        let cases: Vec<Value> = serde_json::from_slice(&run.stdout).unwrap();
        for case in cases {
            let name = case.get("name").and_then(Value::as_str).unwrap_or("(unnamed)");
            if let Some(raw) = case.get("keyed_hex").and_then(Value::as_str) {
                assert_eq!(hex(&keyed_slot_block(&case).unwrap()), raw, "{name}");
            }
            if let Some(forms) = case.get("candidates").and_then(Value::as_object) {
                let ordinary = keyed_slot_block(&case).unwrap();
                let fields = keyed_slots::decode(&mut R::new(&ordinary)).unwrap();
                let short = crate::short_slots::short_tags(&fields).unwrap();
                assert_eq!(short.as_deref().map(hex).as_deref(), forms.get("short").and_then(Value::as_str));
                for (form, value) in forms {
                    let bytes = decode_hex(value.as_str().unwrap()).unwrap();
                    assert_eq!(crate::short_slots::decode_list(&mut R::new(&bytes)).unwrap(),
                               ordinary, "{name} {form}");
                }
            }
            let tid = case.get("template").and_then(Value::as_u64).unwrap();
            let raw = case.get("hex").and_then(Value::as_str).unwrap();
            let bytes = encode_ref(&case, tid, case.get("theme").and_then(Value::as_u64)).unwrap();
            assert_eq!(hex(&bytes), raw, "{name}");
            let restored = read_card(raw).unwrap();
            assert_eq!(restored.get("template").and_then(Value::as_u64), Some(tid));
        }
    }

    #[test]
    fn alpha_alias_roundtrip() {
        let _request = crate::fuel::Scope::enter();
        for alias in 1..=26 {
            let mut payload = vec![0, alias, 1, 1, 12];
            payload.extend_from_slice(b"N0CALL");
            let reference = decode_ref(&payload).unwrap();
            assert_eq!(reference.template, u64::from(alias));
            assert!(matches!(reference.slots.get("call"), Some(SlotVal::Text(call)) if call == "N0CALL"));
            let doc = json!({
                "version": 1, "libset": 1, "caps": 0,
                "chunks": [{"type": "x", "ext_id": 67, "data": {"$hex": hex(&payload)}}]
            });
            let message = crate::encode_doc(&doc).unwrap();
            let decoded = crate::decode(&message, crate::Policy::BestEffort).unwrap();
            assert_eq!(crate::encode_doc(&decoded.value).unwrap(), message);
        }
    }
}
