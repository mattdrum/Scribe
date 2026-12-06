//! Starter-pack template references (SPEC §31, ext 67).
//! A receiver with the pack expands the reference into the compiled template and its
//! field values. Without the pack the slot values are listed as text.

#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

use crate::keyed_slots::{self, Field, Value as WireValue};
use crate::encode::W;
use crate::decode::{self, tstr, Policy};
use crate::read::{crc16, R, ReadError};
use serde_json::{json, Value};
use std::collections::HashMap;
use std::io::Read;
use std::sync::OnceLock;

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
    if !keyed { return tstr(r); }
    let size = usize::try_from(r.u()?).map_err(|_| ReadError("string length".into()))?;
    utf8(r.raw(size)?)
}

fn utf8(data: &[u8]) -> Result<String, ReadError> {
    if !crate::fuel::charge(data.len().saturating_mul(2)) {
        return Err(ReadError(crate::fuel::EXHAUSTED.into()));
    }
    std::str::from_utf8(data).map(str::to_owned).map_err(|_| ReadError("invalid UTF-8 slot".into()))
}

#[derive(Clone)]
enum SlotVal {
    Index(u64),
    Text(String),
    Qsos(Vec<Qso>),
}

#[derive(Clone)]
struct Qso {
    call: String,
    utc: String,
    band: String,
    mode: String,
    rst_s: String,
    rst_r: String,
}

#[derive(Default)]
struct Recovery {
    rendered: Vec<Value>,
    stopped_at: Option<Value>,
    notices: Vec<&'static str>,
    ordinal: usize,
}

impl Recovery {
    fn error(&mut self, id: u64) {
        self.rendered.push(json!({"ordinal":self.ordinal, "slot":id, "error":"unreadable field"}));
        if !self.notices.contains(&"some fields could not be read") { self.notices.push("some fields could not be read"); }
    }

    fn stop(&mut self, slot: Option<u64>) {
        self.stopped_at = Some(json!({"ordinal":self.ordinal, "slot":slot}));
        self.notices.push("damaged card");
    }
}

struct TplRef {
    recovery: Recovery,
    template: u64,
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
        let default_theme = t.get("default_theme").and_then(Value::as_u64).unwrap_or(1);
        if !compiled.contains_key(&(id, default_theme)) || templates.insert(id, Template { default_theme, fields }).is_some() {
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

fn grid_to_int(g: &str) -> Option<u64> {
    fn digit(byte: u8, base: u8, limit: u8) -> Option<u64> {
        let n = byte.to_ascii_uppercase().checked_sub(base)?;
        (n < limit).then_some(u64::from(n))
    }
    fn append(n: u64, base: u64, v: u64) -> Option<u64> {
        n.checked_mul(base)?.checked_add(v)
    }
    let ([a, b, c, d], sub) = match g.as_bytes() {
        [a, b, c, d] => ([*a, *b, *c, *d], None),
        [a, b, c, d, e, f] => ([*a, *b, *c, *d], Some((*e, *f))),
        _ => return None,
    };
    let n = append(digit(a, b'A', 18)?, 18, digit(b, b'A', 18)?)?;
    let n = append(n, 10, digit(c, b'0', 10)?)?;
    let n = append(n, 10, digit(d, b'0', 10)?)?;
    match sub {
        None => Some(n),
        Some((e, f)) => {
            let sub = append(digit(e, b'A', 24)?, 24, digit(f, b'A', 24)?)?;
            append(n, GRID_SUB_COUNT, sub)?.checked_add(GRID4_COUNT)
        }
    }
}

const GRID4_COUNT: u64 = 18 * 18 * 10 * 10;
const GRID_SUB_COUNT: u64 = 24 * 24;
const GRID_COUNT: u64 = GRID4_COUNT + GRID4_COUNT * GRID_SUB_COUNT;

fn int_to_grid(n: u64) -> Result<String, ReadError> {
    if n >= GRID_COUNT {
        return Err(ReadError("template grid is outside its defined range".into()));
    }
    let (n4, sub) = if n < GRID4_COUNT {
        (n, None)
    } else {
        let x = n.checked_sub(GRID4_COUNT).ok_or_else(|| ReadError("template grid is outside its defined range".into()))?;
        (x / GRID_SUB_COUNT, Some(x % GRID_SUB_COUNT))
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
    Ok(out)
}

fn freq_text(n: u64) -> String {
    let mut s = format!("{:.4}", n as f64 / 10000.0);
    if s.ends_with('0') { s.pop(); }
    s
}

const BAND_OTHER: usize = BANDS.len() - 1;

fn read_qso_rows(r: &mut R, keyed: bool, rows: &mut Vec<Qso>) -> Result<(), ReadError> {
    let n = r.size()?;
    for _ in 0..n {
        if !crate::fuel::charge(128) { return Err(ReadError(crate::fuel::EXHAUSTED.into())); }
        let call = read_text(r, keyed)?;
        let utc = match dec_value(r, "utc", keyed)? { SlotVal::Text(s) => s, _ => String::new() };
        let band = match dec_value(r, "band", keyed)? { SlotVal::Text(s) => s, _ => String::new() };
        let mode = match dec_value(r, "mode", keyed)? { SlotVal::Text(s) => s, _ => String::new() };
        rows.push(Qso { call, utc, band, mode, rst_s: dec_rst(r.u()?)?, rst_r: dec_rst(r.u()?)? });
    }
    Ok(())
}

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
            let mut rows = Vec::new();
            read_qso_rows(r, keyed, &mut rows)?;
            SlotVal::Qsos(rows)
        }
        _ => return Err(ReadError(format!("slot {typ}"))),
    })
}

const IMAGE_KINDS: [&str; 4] = ["symbol", "SYMDEF", "IMAGE", "hash"];

fn decode_keyed_value(slot: &Value, value: WireValue, qso_prefix: &mut Vec<Qso>) -> Result<Option<SlotVal>, ReadError> {
    let typ = slot["type"].as_str().unwrap();
    let out = match (typ, value) {
        (t, WireValue::Typed { type_id, version: 0, payload }) if enum_type(t) == Some(type_id) =>
            SlotVal::Text(utf8(payload)?),
        ("str" | "call", WireValue::Bytes(bytes)) => {
            let s = utf8(bytes)?;
            if (typ == "call" || slot["id"] == 1) && !valid_call(&s) { return Err(ReadError("invalid callsign".into())); }
            SlotVal::Text(s)
        }
        ("percent", WireValue::Unsigned(n)) => {
            if n > 100 { return Err(ReadError("percent out of range".into())); }
            SlotVal::Index(n)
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
            read_qso_rows(&mut body, true, qso_prefix)?;
            if body.more() { return Err(ReadError("trailing QSO data".into())); }
            SlotVal::Qsos(std::mem::take(qso_prefix))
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

fn decode_ref(data: &[u8]) -> Result<TplRef, ReadError> {
    let mut r = R::new(data);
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
        for _ in 0..header_count(&mut r)? {
            switches.push((r.u()?, r.u()?));
        }
    }
    let mut header_ext = Vec::new();
    if flags & 128 != 0 {
        for _ in 0..header_count(&mut r)? {
            let key = r.u()?;
            let length = r.size()?;
            let body = r.raw(length)?;
            if !crate::fuel::charge(length.saturating_mul(2)) {
                return Err(ReadError(crate::fuel::EXHAUSTED.into()));
            }
            header_ext.push((key, hex(body)));
        }
    }
    let mut slots = HashMap::new();
    let mut recovery = Recovery::default();
    if flags & 8 != 0 {
        read_keyed(&mut r, &mut recovery, &mut slots)?;
    } else {
        let mut sid = None;
        let result = (|| {
            for ordinal in 0..r.u()? {
                if !crate::fuel::charge(128) { return Err(ReadError(crate::fuel::EXHAUSTED.into())); }
                recovery.ordinal = usize::try_from(ordinal).map_err(|_| ReadError("slot count out of range".into()))?;
                sid = None;
                let id = r.u8()?;
                sid = Some(u64::from(id));
                let Some(slot) = slot_of(id) else { break };
                let value = match slot.typ {
                    "str" => keyed_slots::text_value(&mut r)?.map(SlotVal::Text),
                    "qsos" | "band" | "mode" => Some(dec_value(&mut r, slot.typ, false)?),
                    _ => {
                        let start = r.p;
                        r.u()?;
                        let bytes = r.b.get(start..r.p).ok_or_else(|| ReadError("invalid scalar extent".into()))?;
                        dec_value(&mut R::new(bytes), slot.typ, false).ok()
                    }
                };
                if let Some(v) = value {
                    let shown = projection_value(&v, slot.typ);
                    recovery.rendered.push(json!({"ordinal":ordinal,"slot":id,"value":shown}));
                    slots.insert(slot.name.into(), v);
                } else {
                    recovery.error(u64::from(id));
                    slots.remove(slot.name);
                }
            }
            Ok(())
        })();
        if let Err(e) = result {
            if crate::fuel::denied() { return Err(e); }
            recovery.stop(sid);
        }
    }
    Ok(TplRef { recovery, template, style, theme, overrides, slots, pack_id, switches, lib_version, header_ext })
}

fn projection_value(v: &SlotVal, typ: &str) -> Value {
    match v {
        SlotVal::Text(s) if typ == "image" => json!(s.strip_prefix("hash ").unwrap_or(s)),
        SlotVal::Text(s) if typ == "uint" => s.parse::<u64>().map_or_else(|_| json!(s), |n| json!(n)),
        SlotVal::Text(s) if typ == "snr" => s.parse::<i64>().map_or_else(|_| json!(s), |n| json!(n)),
        SlotVal::Text(s) => json!(s),
        SlotVal::Index(n) => json!(n),
        SlotVal::Qsos(rows) => json!(rows.iter().map(|q| json!({"call":q.call,"utc":q.utc,"band":q.band,"mode":q.mode,"rst_s":q.rst_s,"rst_r":q.rst_r})).collect::<Vec<_>>()),
    }
}

fn receive_field(recovery: &mut Recovery, slots: &mut HashMap<String, SlotVal>, id: u64, value: Option<WireValue>) -> Result<(), ReadError> {
    let work = match &value {
        Some(WireValue::Bytes(data) | WireValue::Typed {payload: data, ..}) => data.len(),
        _ => 0,
    };
    if !crate::fuel::charge(work.saturating_mul(2).saturating_add(128)) { return Err(ReadError(crate::fuel::EXHAUSTED.into())); }
    let def = registry_slots().iter().find(|s| s["id"].as_u64() == Some(id));
    match (def, value) {
        (_, None) => {
            recovery.error(id);
            if let Some(name) = def.and_then(|s| s["name"].as_str()) { slots.remove(name); }
        }
        (Some(slot), Some(value)) => {
            let name = slot["name"].as_str().unwrap();
            let number = match value {
                WireValue::Unsigned(n) if slot["type"] == "uint" => Some(json!(n)),
                WireValue::Signed(n) if slot["wire_class"] == 1 => Some(json!(n)),
                _ => None,
            };
            let mut qso_prefix = Vec::new();
            match decode_keyed_value(slot, value, &mut qso_prefix) {
                Ok(Some(v)) => {
                    let shown = number.unwrap_or_else(|| projection_value(&v, slot["type"].as_str().unwrap_or("")));
                    recovery.rendered.push(json!({"ordinal":recovery.ordinal,"slot":id,"value":shown}));
                    slots.insert(name.into(), v);
                }
                Ok(None) => {}
                Err(err) if crate::fuel::denied() => return Err(err),
                Err(_) => {
                    recovery.error(id);
                    if qso_prefix.is_empty() { slots.remove(name); }
                    else { slots.insert(name.into(), SlotVal::Qsos(qso_prefix)); }
                }
            }
        }
        (None, Some(_)) => {}
    }
    recovery.ordinal = recovery.ordinal.saturating_add(1);
    Ok(())
}

fn read_keyed(r: &mut R, recovery: &mut Recovery, slots: &mut HashMap<String, SlotVal>) -> Result<(), ReadError> {
    let mut slot = None;
    let result = (|| {
        let start = r.p;
        let lead = r.u8()?;
        let short = crate::short_slots::selector(lead);
        let count = if short { u64::from(lead.saturating_sub(0x40)) } else { r.p = start; r.u()? };
        for _ in 0..count {
            slot = None;
            if short {
                let id = u64::from(r.u8()?);
                slot = Some(id);
                crate::short_slots::visit_short_field(r, id, |value| receive_field(recovery, slots, id, value))?;
            } else {
                let key = r.u()?;
                let id = key >> 2;
                slot = Some(id);
                let value = keyed_slots::read_value(r, key)?;
                if let (0, Some(WireValue::Bytes(group))) = (id, &value) {
                    if let Err(e) = crate::compact_slots::visit_group(group, |id, value| receive_field(recovery, slots, id, value)) {
                        if crate::fuel::denied() { return Err(e); }
                        receive_field(recovery, slots, id, None)?;
                    }
                } else {
                    receive_field(recovery, slots, id, value)?;
                }
            }
        }
        if r.more() { recovery.stop(None); }
        Ok(())
    })();
    if let Err(e) = result {
        if crate::fuel::denied() { return Err(e); }
        recovery.stop(slot);
    }
    Ok(())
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

fn expand_one(fmt: &str, flat: &HashMap<String, String>) -> Result<(String, bool), String> {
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
                        if let Some(v) = flat.get(name) {
                            expansion_charge(v.len())?;
                            out.push_str(v);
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
    expansion_charge(fmt.len())?;
    let mut out = String::new();
    let b = fmt.as_bytes();
    let mut i = 0usize;
    while let Some(&byte) = b.get(i) {
        if b.get(i..).is_some_and(|tail| tail.starts_with(b"{?")) {
            let start = i.saturating_add(2);
            if let Some((inner, _)) = fmt.get(start..).and_then(|rest| rest.split_once("?}")) {
                let (s, miss) = expand_one(inner, flat)?;
                if !miss { expansion_charge(s.len())?; out.push_str(&s); }
                i = start.saturating_add(inner.len()).saturating_add(2);
                continue;
            }
        }
        out.push(char::from(byte));
        i = i.saturating_add(1);
    }
    let (s, miss) = expand_one(&out, flat)?;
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

fn append_qso_line(lines: &mut Vec<String>, n: usize, call: &str, utc: &str, band: &str, mode: &str, reports: (&str, &str)) {
    lines.push(format!("QSO {n}: {call}  {utc}z  {band}  {mode}  {}/{}", reports.0, reports.1));
}

fn append_fallback_value(lines: &mut Vec<String>, label: &str, value: &SlotVal) {
    match value {
        SlotVal::Qsos(rows) => {
            for (i, q) in rows.iter().enumerate() {
                append_qso_line(lines, i.saturating_add(1), &q.call, &q.utc, &q.band, &q.mode, (&q.rst_s, &q.rst_r));
            }
        }
        SlotVal::Text(text) => lines.push(format!("{label}: {text}")),
        SlotVal::Index(n) => lines.push(format!("{label}: {n}")),
    }
}

fn fallback_chunk(r: &TplRef, rendered: &[Value]) -> Result<(Value, String), String> {
    charge_slots(&r.slots, 2)?;
    let mut lines = Vec::new();
    if r.recovery.notices.is_empty() {
        for def in registry_slots() {
            let name = def["name"].as_str().unwrap();
            let label = def["id"].as_u64().and_then(|id| u8::try_from(id).ok()).and_then(slot_of).map_or(name, |s| s.label);
            if let Some(v) = r.slots.get(name) { append_fallback_value(&mut lines, label, v); }
        }
    } else {
        let last_qsos = rendered.iter().rposition(|row| row["slot"] == 34);
        for (i, row) in rendered.iter().enumerate() {
            let Some(id) = row["slot"].as_u64() else { continue };
            if row.get("error").is_some() {
                if last_qsos == Some(i) {
                    if let Some(rows) = r.slots.get("qsos") { append_fallback_value(&mut lines, "QSOs", rows); }
                }
                lines.push(format!("Slot {id}: [unreadable field]"));
            } else if let Some(rows) = row["value"].as_array() {
                for (n, q) in rows.iter().enumerate() {
                    let field = |k: &str| q[k].as_str().unwrap_or("");
                    append_qso_line(&mut lines, n.saturating_add(1), field("call"), field("utc"), field("band"), field("mode"), (field("rst_s"), field("rst_r")));
                }
            } else {
                let label = u8::try_from(id).ok().and_then(slot_of).map(|s| s.label)
                    .or_else(|| registry_slots().iter().find(|s| s["id"] == id).and_then(|s| s["name"].as_str())).unwrap_or("Slot");
                let value = &row["value"];
                if let Some(text) = value.as_str() { lines.push(format!("{label}: {text}")); }
                else { lines.push(format!("{label}: {value}")); }
            }
        }
    }
    let mut ops = vec![json!(["TSIZE", 14]), json!(["TCOLOR", 1])];
    let mut y = 28i64;
    for line in &lines {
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
pub fn expand(chunks: &mut Vec<Value>, notices: &mut Vec<String>) -> Vec<(usize, Value)> {
    let mut cards = Vec::new();
    let _request = crate::fuel::Scope::enter();
    let mut out = Vec::with_capacity(crate::read::cap(chunks.len().saturating_add(2)));
    for (index, c) in chunks.drain(..).enumerate() {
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
        let r = match decode_ref(&raw) {
            Ok(r) => r,
            Err(e) => {
                if crate::fuel::denied() { notices.push(e.to_string()); break; }
                notices.push("damaged card".into());
                cards.push((index, json!({"rendered":[],"stopped_at":{"ordinal":0,"slot":null},
                    "notices":["damaged card"],"verification":"unverified"})));
                out.push(c);
                continue;
            }
        };
        let mut r = r;
        notices.extend(r.recovery.notices.iter().map(|n| n.to_string()));
        let damaged = !r.recovery.notices.is_empty();
        let rendered = std::mem::take(&mut r.recovery.rendered);
        let mut error_rows = Vec::new();
        let mut last = HashMap::new();
        for row in &rendered {
            if let Some(id) = row["slot"].as_u64() {
                last.insert(id, row["ordinal"].as_u64());
                if row.get("error").is_some() { error_rows.push((id, row["ordinal"].as_u64())); }
            }
        }
        cards.push((index, json!({"rendered":rendered, "stopped_at":r.recovery.stopped_at,
            "notices":r.recovery.notices, "verification":if damaged { "unverified" } else { "unchecked" }})));
        let ordered = cards.last().and_then(|(_, card)| card["rendered"].as_array()).map(Vec::as_slice).unwrap_or_default();
        if r.pack_id != 1 {
            let (d, note) = match fallback_chunk(&r, ordered) {
                Ok(fallback) => fallback,
                Err(err) => { notices.push(err); break; }
            };
            notices.push(note);
            out.push(d);
            continue;
        }
        let pk = match pack() {
            Ok(pack) => pack,
            Err(err) => {
                let (d, _) = match fallback_chunk(&r, ordered) {
                    Ok(fallback) => fallback,
                    Err(err) => { notices.push(err); break; }
                };
                notices.push(format!("Bundled starter pack is unavailable ({err}). Showing the contents as a list."));
                out.push(d);
                continue;
            }
        };
        let Some(tm) = pk.templates.get(&r.template) else {
            let (d, note) = match fallback_chunk(&r, ordered) {
                Ok(fallback) => fallback,
                Err(err) => { notices.push(err); break; }
            };
            notices.push(note);
            out.push(d);
            continue;
        };
        let theme = r.theme.unwrap_or(tm.default_theme);
        let Some(compiled) = pk.compiled.get(&(r.template, theme)) else {
            let (d, note) = match fallback_chunk(&r, ordered) {
                Ok(fallback) => fallback,
                Err(err) => { notices.push(err); break; }
            };
            notices.push(note);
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
        let mut unbound = Vec::new();
        for (id, ordinal) in error_rows {
            let name = registry_slots().iter().find(|s| s["id"] == id).and_then(|s| s["name"].as_str());
            if let Some(name) = name.filter(|name| !r.slots.contains_key(*name) && last.get(&id) == Some(&ordinal)) {
                flat.insert(name.into(), "[unreadable field]".into());
                let binding = format!("{{{name}}}");
                let formatted = format!("{{{name}|");
                if tm.fields.iter().any(|f| f.contains(&binding) || f.contains(&formatted)) { continue; }
            }
            unbound.push(id);
        }
        let values = match tm.fields.iter().map(|f| expand_field(f, &flat).map(Value::String)).collect::<Result<Vec<_>, _>>() {
            Ok(values) => values,
            Err(err) => { notices.push(err); break; }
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
        let height = t.get("h").and_then(Value::as_i64).unwrap_or(400);
        out.push(t);
        out.push(json!({"type": "F", "tid": tid, "tcrc": tcrc, "values": values, "ops": [], "cmode": 0}));
        if !unbound.is_empty() {
            let mut ops = vec![json!(["TSIZE",9]), json!(["TCOLOR",1])];
            let mut y = height.saturating_sub(12);
            for id in unbound.into_iter().rev() {
                ops.push(json!(["TEXT",[12,y],format!("Slot {id}: [unreadable field]")]));
                y = y.saturating_sub(12);
                if y < 12 { break; }
            }
            out.push(json!({"type":"D","pass":0,"ops":ops,"cmode":0}));
        }
    }
    *chunks = out;
    cards
}

fn encode_t_payload(t: &Value) -> Result<Vec<u8>, String> {
    charge_value_copy(t)?;
    // CRC covers the same bytes the encoder writes for a T chunk.
    let doc = json!({
        "form": "stream", "version": 1, "caps": 0, "libset": 1, "libs": [],
        "chunks": [t]
    });
    let bytes = crate::encode::encode_doc_in_scope(&doc)?;
    // Stream is version, caps, libset, then the framed chunk; CRC covers its body.
    let mut r = R::new(&bytes);
    r.u8().map_err(|e| e.0)?;
    r.u().map_err(|e| e.0)?;
    r.u().map_err(|e| e.0)?;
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

/// Return editable fields for a losslessly round-trippable reference to the deployed pack.
pub fn read_card(payload: &str) -> Result<Value, String> {
    let _request = crate::fuel::Scope::enter();
    let raw = decode_received_hex(payload)?;
    let r = decode_ref(&raw).map_err(|e| e.to_string())?;
    if !r.recovery.notices.is_empty() { return Err("damaged card cannot be edited losslessly".into()); }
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
    if !r.switches.is_empty() { object.insert("switches".into(), json!(r.switches)); }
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
    let tm = pk.templates.get(&template).ok_or("unknown template")?;
    let theme_id = theme.unwrap_or(tm.default_theme);
    let compiled = pk.compiled.get(&(template, theme_id)).ok_or("unknown theme")?;
    let w = compiled["w"].as_u64().unwrap_or(640);
    let h = compiled["h"].as_u64().unwrap_or(408);
    let bg = compiled["bg"].as_u64().unwrap_or(0xffffff);
    if by_ref {
        let payload = encode_ref(spec, template, theme)?;
        let doc = json!({
            "form": "file", "version": 1, "caps": 1, "libset": 1, "libs": [],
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
        } else if matches!(name, Some("COLOR" | "COLORA" | "LINGRAD" | "RADGRAD" | "HATCH" | "PATTERN")) {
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
        "form": "file", "version": 1, "caps": 1, "libset": 1, "libs": [],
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
    let switches: Vec<(u64, u64)> = spec.get("switches").map(|v| serde_json::from_value(v.clone()))
        .transpose().map_err(|_| "invalid switches")?.unwrap_or_default();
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
        "uint" => s.parse::<u64>().map_err(|_| bad())?,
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
        let rows: Value = serde_json::from_str(include_str!("../../../conformance/security/template-grid.json")).unwrap();
        for row in rows.as_array().unwrap() {
            let code = row["code"].as_u64().unwrap();
            let mut raw = Vec::new();
            push_u(&mut raw, code);
            let result = dec_value(&mut R::new(&raw), "grid", false);
            match row["grid"].as_str() {
                Some(grid) => {
                    assert!(matches!(result, Ok(SlotVal::Text(ref got)) if got == grid), "{code}");
                    assert_eq!(grid_to_int(grid), Some(code));
                }
                None => assert!(result.is_err(), "{code}"),
            }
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
        assert_eq!(notices, ["damaged card"]);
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
            assert_eq!(decode_ref(&decode_hex(&raw).unwrap()).unwrap().recovery.notices, ["some fields could not be read"], "{body}");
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
