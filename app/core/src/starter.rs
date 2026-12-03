//! Starter-pack template references (SPEC §31, ext 67).
//! A receiver with the pack expands the reference into the compiled template and its
//! field values. Without the pack the slot values are listed as text.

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

#[derive(Clone)]
enum SlotVal {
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

struct TplRef {
    template: u64,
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
    field_widths: Vec<u64>,
}

fn manifest() -> &'static Value {
    static M: OnceLock<Value> = OnceLock::new();
    M.get_or_init(|| serde_json::from_str(include_str!("../../../spec/starter/starter-pack-v1.json")).expect("starter manifest"))
}

fn pack() -> &'static Pack {
    static P: OnceLock<Pack> = OnceLock::new();
    P.get_or_init(load_pack)
}

fn load_pack() -> Pack {
    let raw = include_bytes!("../../../spec/starter/starter-pack-v1.sbtp");
    assert!(raw.starts_with(b"SBTP") && raw[4] == 1, "starter pack magic");
    let mut r = R::new(raw);
    r.p = 5;
    let _pack_id = r.u().expect("pack id");
    let mut dec = brotli::Decompressor::new(&raw[r.p..], 4096);
    let mut body = Vec::new();
    dec.read_to_end(&mut body).expect("starter pack brotli");
    let mut r = R::new(&body);
    let n = r.u().expect("count") as usize;
    let mut compiled = HashMap::new();
    for _ in 0..n {
        let tid = r.u().unwrap();
        let thid = r.u().unwrap();
        let len = r.u().unwrap() as usize;
        let chunk = &body[r.p..r.p + len];
        r.p += len;
        let mut wrapped = vec![1, 0, 1];
        wrapped.extend_from_slice(chunk);
        if let Ok(doc) = decode::decode(&wrapped, Policy::BestEffort) {
            if let Some(t) = doc.value["chunks"].as_array().and_then(|cs| cs.iter().find(|c| c["type"] == "T")) {
                compiled.insert((tid, thid), t.clone());
            }
        }
    }
    pack_from_parts(manifest(), compiled)
}

fn station_manifest() -> &'static Value {
    static M: OnceLock<Value> = OnceLock::new();
    M.get_or_init(|| serde_json::from_str(include_str!("../../../spec/station-cards/library-v1.json")).expect("station card library"))
}

fn pack_for(id: u64) -> Option<&'static Pack> {
    static STATION: OnceLock<Pack> = OnceLock::new();
    match id {
        1 => Some(pack()),
        2 => Some(STATION.get_or_init(|| {
            let mf = station_manifest();
            let compiled = mf["compiled"].as_object().unwrap().iter().map(|(key,t)| {
                let (layout,theme) = key.split_once('-').unwrap();
                ((layout.parse().unwrap(),theme.parse().unwrap()),t.clone())
            }).collect();
            pack_from_parts(mf, compiled)
        })),
        _ => None,
    }
}

fn pack_from_parts(mf: &Value, compiled: HashMap<(u64,u64),Value>) -> Pack {
    let mut templates = HashMap::new();
    for t in mf["templates"].as_array().unwrap() {
        let id = t["id"].as_u64().unwrap();
        let fields = t["fields"].as_array().unwrap().iter().map(|f| f.as_str().unwrap_or("").to_string()).collect();
        let field_widths = t["field_widths"].as_array().into_iter().flatten().filter_map(Value::as_u64).collect();
        templates.insert(id, Template { default_theme: t["default_theme"].as_u64().unwrap_or(1), fields, field_widths });
    }
    Pack { compiled, templates }
}

fn dec_rst(n: u64) -> String {
    if n >= 2000 {
        let v = n as i64 - 2099;
        format!("{v:+03}")
    } else if n < 1000 {
        format!("{n:03}")
    } else {
        format!("{:02}", n - 1000)
    }
}

fn date_from_days(mut days: i64) -> String {
    let mut y = 2020i64;
    loop {
        let diy = if y % 4 == 0 && (y % 100 != 0 || y % 400 == 0) { 366 } else { 365 };
        if days < diy { break; }
        days -= diy;
        y += 1;
    }
    let leap = y % 4 == 0 && (y % 100 != 0 || y % 400 == 0);
    let md = [31, if leap { 29 } else { 28 }, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    let mut m = 1;
    for dim in md {
        if days < dim { break; }
        days -= dim;
        m += 1;
    }
    format!("{y:04}-{m:02}-{d:02}", d = days + 1)
}

fn grid_to_int(g: &str) -> u64 {
    let b = g.as_bytes();
    if b.len() != 4 && b.len() != 6 { return 0; }
    let f1 = (b[0].to_ascii_uppercase() - b'A') as u64;
    let f2 = (b[1].to_ascii_uppercase() - b'A') as u64;
    let s1 = (b[2] - b'0') as u64;
    let s2 = (b[3] - b'0') as u64;
    let n4 = ((f1 * 18 + f2) * 10 + s1) * 10 + s2;
    if b.len() == 4 { return n4; }
    let e1 = (b[4].to_ascii_lowercase() - b'a') as u64;
    let e2 = (b[5].to_ascii_lowercase() - b'a') as u64;
    32400 + n4 * 576 + e1 * 24 + e2
}

fn int_to_grid(n: u64) -> String {
    let (n4, sub) = if n < 32400 { (n, None) } else { let x = n - 32400; (x / 576, Some(x % 576)) };
    let s2 = n4 % 10;
    let n4 = n4 / 10;
    let s1 = n4 % 10;
    let n4 = n4 / 10;
    let f2 = n4 % 18;
    let f1 = n4 / 18;
    let mut out = format!("{}{}{}{}", (65 + f1) as u8 as char, (65 + f2) as u8 as char, s1, s2);
    if let Some(sub) = sub {
        let e2 = sub % 24;
        let e1 = sub / 24;
        out.push((97 + e1) as u8 as char);
        out.push((97 + e2) as u8 as char);
    }
    out
}

fn freq_text(n: u64) -> String {
    let s = format!("{:.4}", n as f64 / 10000.0);
    if s.ends_with('0') { s[..s.len() - 1].to_string() } else { s }
}

fn dec_value(r: &mut R, typ: &str) -> Result<SlotVal, ReadError> {
    Ok(match typ {
        "str" => SlotVal::Text(tstr(r)?),
        "grid" => SlotVal::Text(int_to_grid(r.u()?)),
        "date" => SlotVal::Text(date_from_days(r.u()? as i64)),
        "utc" => {
            let n = r.u()?;
            SlotVal::Text(format!("{:02}{:02}", n / 60, n % 60))
        }
        "band" => {
            let i = r.u()? as usize;
            if i == BANDS.len() - 1 { SlotVal::Text(tstr(r)?) } else { SlotVal::Text(BANDS.get(i).copied().unwrap_or("other").into()) }
        }
        "mode" => {
            let i = r.u()? as usize;
            if i == 0 { SlotVal::Text(tstr(r)?) } else { SlotVal::Text(MODES.get(i).copied().unwrap_or("").into()) }
        }
        "rst" => SlotVal::Text(dec_rst(r.u()?)),
        "snr" => SlotVal::Text(format!("{:+03}", r.s()?)),
        "freq" => SlotVal::Text(freq_text(r.u()?)),
        "uint" => SlotVal::Text(r.u()?.to_string()),
        "qslreq" => {
            let i = r.u()? as usize;
            SlotVal::Text(QSL_REQ.get(i).copied().unwrap_or("").into())
        }
        "qsos" => {
            let n = r.u()? as usize;
            let mut rows = Vec::with_capacity(crate::read::cap(n));
            for _ in 0..n {
                let call = tstr(r)?;
                let utc = match dec_value(r, "utc")? { SlotVal::Text(s) => s, _ => String::new() };
                let band = match dec_value(r, "band")? { SlotVal::Text(s) => s, _ => String::new() };
                let mode = match dec_value(r, "mode")? { SlotVal::Text(s) => s, _ => String::new() };
                rows.push(Qso { call, utc, band, mode, rst_s: dec_rst(r.u()?), rst_r: dec_rst(r.u()?) });
            }
            SlotVal::Qsos(rows)
        }
        _ => return Err(ReadError(format!("slot {typ}"))),
    })
}

fn decode_ref(data: &[u8]) -> Result<TplRef, ReadError> {
    let mut r = R::new(data);
    let flags = r.u8()?;
    if flags & !7 != 0 {
        return Err(ReadError("reserved TPLREF flag bits set".into()));
    }
    let pack_id = if flags & 4 != 0 { r.u()? } else { 1 };
    let template = r.u()?;
    let theme = if flags & 1 != 0 { Some(r.u()?) } else { None };
    let mut overrides = Vec::new();
    if flags & 2 != 0 {
        let n = r.u()? as usize;
        for _ in 0..n {
            let role = r.u8()? as usize;
            let (rr, g, b) = (r.u8()?, r.u8()?, r.u8()?);
            if role < ROLES.len() {
                overrides.push((role, rr, g, b));
            }
        }
    }
    let n = r.u()? as usize;
    let mut slots = HashMap::new();
    for _ in 0..n {
        let sid = r.u8()?;
        let Some(slot) = slot_of(sid) else { break };
        slots.insert(slot.name.to_string(), dec_value(&mut r, slot.typ)?);
    }
    Ok(TplRef { template, theme, overrides, slots, pack_id })
}

fn flat_slots(slots: &HashMap<String, SlotVal>) -> HashMap<String, String> {
    let mut out = HashMap::new();
    for (k, v) in slots {
        match v {
            SlotVal::Text(s) => { out.insert(k.clone(), s.clone()); }
            SlotVal::Qsos(rows) => {
                for (i, q) in rows.iter().enumerate() {
                    let n = i + 1;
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

fn expand_one(fmt: &str, flat: &HashMap<String, String>) -> (String, bool) {
    let mut miss = false;
    let mut out = String::new();
    let b = fmt.as_bytes();
    let mut i = 0;
    while i < b.len() {
        if b[i] == b'{' {
            let rest = &fmt[i + 1..];
            if let Some(end) = rest.find('}') {
                let body = &rest[..end];
                let (name, default) = match body.split_once('|') {
                    Some((n, d)) => (n, Some(d)),
                    None => (body, None),
                };
                if name.chars().all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '.') {
                    if let Some(v) = flat.get(name) {
                        out.push_str(v);
                    } else if let Some(d) = default {
                        out.push_str(d);
                    } else {
                        miss = true;
                    }
                    i += end + 2;
                    continue;
                }
            }
        }
        let ch = fmt[i..].chars().next().unwrap();
        out.push(ch);
        i += ch.len_utf8();
    }
    (out, miss)
}

fn expand_field(fmt: &str, flat: &HashMap<String, String>) -> String {
    let mut out = String::new();
    let b = fmt.as_bytes();
    let mut i = 0;
    while i < b.len() {
        if b[i..].starts_with(b"{?") {
            if let Some(rel) = fmt[i + 2..].find("?}") {
                let inner = &fmt[i + 2..i + 2 + rel];
                let (s, miss) = expand_one(inner, flat);
                if !miss { out.push_str(&s); }
                i += 2 + rel + 2;
                continue;
            }
        }
        let ch = fmt[i..].chars().next().unwrap();
        out.push(ch);
        i += ch.len_utf8();
    }
    let (s, miss) = expand_one(&out, flat);
    if miss { String::new() } else { s }
}

fn apply_overrides(t: &Value, overrides: &[(usize, u8, u8, u8)]) -> Value {
    let mut t = t.clone();
    if overrides.is_empty() { return t; }
    if let Some(ops) = t["ops"].as_array_mut() {
        for op in ops {
            let name = op[0].as_str().unwrap_or("");
            if name != "COLOR" && name != "COLORA" { continue; }
            let slot = op[1].as_u64().unwrap_or(0);
            if !(ROLE_SLOT0..ROLE_SLOT0 + ROLES.len() as u64).contains(&slot) { continue; }
            let role = (slot - ROLE_SLOT0) as usize;
            if let Some((_, r, g, b)) = overrides.iter().find(|(rr, ..)| *rr == role) {
                if let Some(arr) = op.as_array_mut() {
                    arr[2] = json!(r);
                    arr[3] = json!(g);
                    arr[4] = json!(b);
                }
            }
        }
    }
    t
}

// Station cards reserve a line for each field. Fit its ordinary TSIZE instruction
// using the receiver font's advances before computing the filled template CRC.
fn filled_template(compiled: &Value, tm: &Template, r: &TplRef) -> (Value, Vec<String>) {
    let mut t = apply_overrides(compiled, &r.overrides);
    let flat = flat_slots(&r.slots);
    let values: Vec<_> = tm.fields.iter().map(|f| expand_field(f, &flat)).collect();
    if !tm.field_widths.is_empty() {
        let ops = t["ops"].as_array_mut().unwrap();
        let mut font = 0;
        let mut size_op = None;
        for i in 0..ops.len() {
            match ops[i][0].as_str() {
                Some("FONT") => font = ops[i][1].as_u64().unwrap_or(0) as usize,
                Some("TSIZE") => size_op = Some(i),
                Some("FIELD") => {
                    let field = ops[i][2].as_u64().unwrap_or(0) as usize;
                    if let (Some(si), Some(width), Some(text)) = (size_op.take(), tm.field_widths.get(field), values.get(field)) {
                        let glyphs = &crate::hershey::font(font).glyphs;
                        // Tenths of a Hershey unit keep both reference implementations exact.
                        let advance: u64 = text.chars().map(|c| match c {
                            '°' | '±' | '⌀' | 'Ω' | 'λ' => 147,
                            _ => glyphs.get(c as usize).and_then(Option::as_ref).map_or(0, |g| 10 * g.width as u64),
                        }).sum();
                        if advance > 0 {
                            let max_size = ops[si][1].as_u64().unwrap_or(1);
                            ops[si][1] = json!((width * 210 / advance).clamp(1, max_size));
                        }
                    }
                }
                _ => {}
            }
        }
    }
    if let Some(background) = r.theme.and_then(|v|crate::flags::parts(v).1) {
        crate::flags::backdrop(&mut t,r.pack_id,background);
    }
    (t, values)
}

fn fallback_chunk(r: &TplRef) -> (Value, String) {
    let mut lines = Vec::new();
    for s in SLOTS {
        if let Some(v) = r.slots.get(s.name) {
            match v {
                SlotVal::Qsos(rows) => {
                    for (i, q) in rows.iter().enumerate() {
                        lines.push(format!("QSO {}: {}  {}z  {}  {}  {}/{}", i + 1, q.call, q.utc, q.band, q.mode, q.rst_s, q.rst_r));
                    }
                }
                SlotVal::Text(text) => lines.push(format!("{}: {text}", s.label)),
            }
        }
    }
    let mut ops = vec![json!(["TSIZE", 14]), json!(["TCOLOR", 1])];
    let mut y = 28i64;
    for line in &lines {
        ops.push(json!(["TEXT", [16, y], line]));
        y += 18;
    }
    let notice = format!(
        "This message uses template #{} of starter pack {}, which this receiver does not have. Showing the contents as a list. Install or update the starter pack to see the card.",
        r.template, r.pack_id
    );
    (json!({"type": "D", "pass": 0, "ops": ops, "cmode": 0}), notice)
}

/// Replace ext-67 chunks with the expanded template, or with a text list when the pack is absent.
pub fn expand(chunks: &mut Vec<Value>, notices: &mut Vec<String>) {
    let mut out = Vec::with_capacity(crate::read::cap(chunks.len() + 2));
    for c in chunks.drain(..) {
        if c["type"].as_str() != Some("x") || c["ext_id"].as_u64() != Some(67) {
            out.push(c);
            continue;
        }
        let hex = c["data"]["$hex"].as_str().unwrap_or("");
        let raw = match decode_hex(hex) {
            Some(b) => b,
            None => { out.push(c); continue; }
        };
        let r = match decode_ref(&raw) {
            Ok(r) => r,
            Err(e) => {
                notices.push(format!("A template reference could not be read ({e})."));
                out.push(c);
                continue;
            }
        };
        let Some(pk) = pack_for(r.pack_id) else {
            let (d, note) = fallback_chunk(&r);
            notices.push(note);
            out.push(d);
            continue;
        };
        let Some(tm) = pk.templates.get(&r.template) else {
            let (d, note) = fallback_chunk(&r);
            notices.push(note);
            out.push(d);
            continue;
        };
        let theme = r.theme.unwrap_or(tm.default_theme);
        let Some(compiled) = pk.compiled.get(&(r.template, crate::flags::parts(theme).0)) else {
            let (d, note) = fallback_chunk(&r);
            notices.push(note);
            out.push(d);
            continue;
        };
        let (t, values) = filled_template(compiled, tm, &r);
        let tid = t["tid"].clone();
        let payload = encode_t_payload(&t);
        let tcrc = crc16(&payload);
        out.push(t);
        out.push(json!({"type": "F", "tid": tid, "tcrc": tcrc, "values": values, "ops": [], "cmode": 0}));
    }
    *chunks = out;
}

fn encode_t_payload(t: &Value) -> Vec<u8> {
    // CRC covers the same bytes the encoder writes for a T chunk.
    let doc = json!({
        "form": "stream", "version": 1, "caps": 0, "libset": 1, "libs": [],
        "chunks": [t]
    });
    match crate::encode::encode_doc(&doc) {
        Ok(bytes) => {
            // stream is version, caps, libset, then the framed chunk. Payload is inside the frame.
            let mut r = R::new(&bytes);
            let _ = r.u8();
            let _ = r.u();
            let _ = r.u();
            let _ = r.u8();
            let n = r.u().unwrap_or(0) as usize;
            bytes.get(r.p..r.p + n).unwrap_or(&[]).to_vec()
        }
        Err(_) => Vec::new(),
    }
}

fn decode_hex(s: &str) -> Option<Vec<u8>> {
    if s.len() % 2 != 0 { return None; }
    (0..s.len()).step_by(2).map(|i| u8::from_str_radix(&s[i..i + 2], 16).ok()).collect()
}

/// Build a small card: by reference, or filled in so a receiver without the pack still draws it.
pub fn card(spec: &Value) -> Result<Vec<u8>, String> {
    let template = spec["template"].as_u64().ok_or("template")?;
    let theme = spec.get("theme").and_then(|v| v.as_u64());
    let by_ref = spec["by_ref"].as_bool().unwrap_or(true);
    let pk = pack_for(spec["pack_id"].as_u64().unwrap_or(1)).ok_or("unknown template pack")?;
    let tm = pk.templates.get(&template).ok_or("unknown template")?;
    let theme = match spec["flag"].as_u64() {
        Some(id) => Some(crate::flags::theme(theme.unwrap_or(tm.default_theme),crate::flags::Background {
            flag:id, start:spec["flag_opacity"].as_u64().unwrap_or(64),end:spec["flag_end"].as_u64().unwrap_or(0),
            direction:spec["flag_direction"].as_u64().unwrap_or(0)}).ok_or("unknown flag or opacity")?),
        None => theme,
    };
    let theme_id = crate::flags::parts(theme.unwrap_or(tm.default_theme)).0;
    let pins = if let Some(bg) = theme.and_then(|v| crate::flags::parts(v).1) {
        let artwork = if crate::flags::is_state(bg.flag) { crate::flags::state_pin() } else { crate::flags::pin() };
        vec![artwork, crate::flags::effect_pin()]
    } else { vec![] };
    let compiled = pk.compiled.get(&(template, theme_id)).ok_or("unknown theme")?;
    let w = compiled["w"].as_u64().unwrap_or(640);
    let h = compiled["h"].as_u64().unwrap_or(408);
    let bg = compiled["bg"].as_u64().unwrap_or(0xffffff);
    if by_ref {
        let payload = encode_ref(spec, template, theme)?;
        let doc = json!({
            "form": "file", "version": 1, "caps": 1, "libset": 1, "libs": [],
            "chunks": [
                {"type": "H", "w": w, "h": h, "bg": bg, "ops": pins, "cmode": 0},
                {"type": "x", "ext_id": 67, "data": {"$hex": hex(&payload)}, "ops": [], "cmode": 0}
            ]
        });
        return crate::encode::encode_doc(&doc);
    }
    let payload = encode_ref(spec, template, theme)?;
    let r = decode_ref(&payload).map_err(|e| e.to_string())?;
    let (t, values) = filled_template(compiled, tm, &r);
    let field = |index: &Value| -> String {
        index.as_u64().and_then(|id| values.get(id as usize)).cloned().unwrap_or_default()
    };
    let mut header = pins;
    let mut ops = Vec::new();
    for mut op in t["ops"].as_array().cloned().unwrap_or_default() {
        if op[0].as_str() == Some("FIELD") {
            ops.push(json!(["TEXT", op[1], field(&op[2])]));
        } else if matches!(op[0].as_str(), Some("COLOR" | "COLORA" | "LINGRAD" | "RADGRAD" | "HATCH" | "PATTERN")) {
            header.push(op);
        } else {
            if op[0] == "TABLE" {
                if let Some(rows) = op[2][3].as_array_mut() {
                    for cell in rows.iter_mut().filter_map(Value::as_array_mut).flatten() {
                        if cell.get(0).and_then(Value::as_str) == Some("F") { *cell = json!(field(&cell[1])); }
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

pub fn read_card(payload: &str) -> Result<Value, String> {
    let raw = decode_hex(payload).ok_or("invalid reference")?;
    let r = decode_ref(&raw).map_err(|e|e.to_string())?;
    let mut slots = json!({});
    for (k,v) in &r.slots {
        slots[k] = match v {
            SlotVal::Text(text) => json!(text),
            SlotVal::Qsos(rows) => json!(rows.iter().map(|q|json!([q.call,q.utc,q.band,q.mode,q.rst_s,q.rst_r])).collect::<Vec<_>>()),
        };
    }
    let mut overrides = json!({});
    for (role,r,g,b) in r.overrides {
        overrides[ROLES[role]] = json!(format!("#{r:02x}{g:02x}{b:02x}"));
    }
    let theme = r.theme.map(|v|crate::flags::parts(v).0);
    let flag = r.theme.and_then(|v|crate::flags::parts(v).1);
    Ok(json!({"template":r.template,"theme":theme,"flag":flag.map(|v|v.flag),"flag_opacity":flag.map(|v|v.start),"flag_end":flag.map(|v|v.end),"flag_direction":flag.map(|v|v.direction),"pack_id":r.pack_id,"overrides":overrides,"slots":slots}))
}

fn overrides_of(spec: &Value) -> Vec<(usize, u8, u8, u8)> {
    let mut out = Vec::new();
    if let Some(obj) = spec.get("overrides").and_then(|v| v.as_object()) {
        for (name, col) in obj {
            let Some(role) = ROLES.iter().position(|r| *r == name) else { continue };
            let s = col.as_str().unwrap_or("#000000");
            if s.len() == 7 {
                let r = u8::from_str_radix(&s[1..3], 16).unwrap_or(0);
                let g = u8::from_str_radix(&s[3..5], 16).unwrap_or(0);
                let b = u8::from_str_radix(&s[5..7], 16).unwrap_or(0);
                out.push((role, r, g, b));
            }
        }
    }
    out
}

fn encode_ref(spec: &Value, template: u64, theme: Option<u64>) -> Result<Vec<u8>, String> {
    let overrides = overrides_of(spec);
    let mut w = Vec::new();
    let id = spec["pack_id"].as_u64().unwrap_or(1);
    let flags = (u8::from(id != 1) << 2) | u8::from(theme.is_some()) | (u8::from(!overrides.is_empty()) << 1);
    w.push(flags);
    if id != 1 { push_u(&mut w,id); }
    push_u(&mut w, template);
    if let Some(th) = theme { push_u(&mut w, th); }
    if !overrides.is_empty() {
        push_u(&mut w, overrides.len() as u64);
        for (role, r, g, b) in &overrides {
            w.push(*role as u8);
            w.push(*r);
            w.push(*g);
            w.push(*b);
        }
    }
    let slots = spec.get("slots").and_then(|v| v.as_object()).cloned().unwrap_or_default();
    let items: Vec<_> = SLOTS.iter().filter_map(|s| slots.get(s.name)
        .filter(|v| !v.is_null() && v.as_str() != Some("")).map(|v|(s,v))).collect();
    push_u(&mut w,items.len() as u64);
    for (slot,value) in items {
        w.push(slot.id);
        encode_slot(&mut w,slot.typ,value).map_err(|e|format!("{}: {e}",slot.label))?;
    }
    Ok(w)
}

fn encode_slot(w: &mut Vec<u8>, typ: &str, value: &Value) -> Result<(), String> {
    let s = value.as_str().map(str::to_string).unwrap_or_else(|| value.to_string());
    let s = s.trim();
    let bad = || format!("invalid {typ} value");
    let n = match typ {
        "str" => { push_tstr(w,s); return Ok(()); }
        "uint" => s.parse::<u64>().map_err(|_|bad())?,
        "snr" => {
            let n = s.parse::<i32>().map_err(|_|bad())? as i64;
            ((n << 1) ^ (n >> 63)) as u64
        }
        "grid" => {
            let upper=s.to_ascii_uppercase();
            let b=upper.as_bytes();
            if !matches!(b, [b'A'..=b'R', b'A'..=b'R', b'0'..=b'9', b'0'..=b'9'] |
                [b'A'..=b'R', b'A'..=b'R', b'0'..=b'9', b'0'..=b'9', b'A'..=b'X', b'A'..=b'X']) { return Err("enter a grid such as EM86pe".into()); }
            grid_to_int(&upper)
        }
        "utc" => {
            let t = s.trim_end_matches(['Z','z']).replace(':',"");
            if t.len()>4 || !t.bytes().all(|b| b.is_ascii_digit()) {return Err(bad());}
            let t = t.parse::<u64>().map_err(|_|bad())?;
            if t/100>23 || t%100>59 {return Err("enter a UTC time such as 1432".into());}
            t/100*60+t%100
        }
        "date" => {
            let parts: Vec<u64> = s.split('-').map(str::parse).collect::<Result<_,_>>().map_err(|_|bad())?;
            let [y,m,d]=parts[..] else {return Err(bad());};
            if !(2020..=9999).contains(&y) || !(1..=12).contains(&m) {return Err("use a date from 2020 onward".into());}
            let leap=|y:u64| y%4==0 && (y%100!=0 || y%400==0);
            let months=[31,28+u64::from(leap(y)),31,30,31,30,31,31,30,31,30,31];
            if d==0 || d>months[m as usize-1] {return Err(bad());}
            (2020..y).map(|v|365+u64::from(leap(v))).sum::<u64>()+months[..m as usize-1].iter().sum::<u64>()+d-1
        }
        "freq" => {
            let n=s.parse::<f64>().map_err(|_|bad())? * 10000.0;
            if !n.is_finite() || n<0.0 || n>=u64::MAX as f64 {return Err(bad());}
            n.round() as u64
        }
        "rst" => {
            if s.starts_with(['+','-']) {
                let n=s.parse::<i32>().map_err(|_|bad())?;
                if !(-99..=99).contains(&n) {return Err(bad());}
                (2099+n) as u64
            } else {
                if !(2..=3).contains(&s.len()) || !s.bytes().all(|b|b.is_ascii_digit()) {return Err(bad());}
                s.parse::<u64>().map_err(|_|bad())? + if s.len()==2 {1000} else {0}
            }
        }
        "band" | "mode" => {
            let (names, fallback):(&[&str],usize)=if typ=="mode" {(&MODES,0)} else {(&BANDS,BANDS.len()-1)};
            let i=names.iter().position(|v|v.replace(' ',"").eq_ignore_ascii_case(&s.replace(' ',""))).unwrap_or(fallback);
            push_u(w,i as u64);
            if i==fallback { push_tstr(w,s); }
            return Ok(());
        }
        "qslreq" => QSL_REQ.iter().position(|v|v.eq_ignore_ascii_case(s)).ok_or_else(bad)? as u64,
        "qsos" => {
            let rows=value.as_array().ok_or_else(bad)?;
            push_u(w,rows.len() as u64);
            for row in rows {
                let fields=row.as_array().filter(|f|f.len()==6).ok_or("enter six values for each contact")?;
                for (typ,value) in ["str","utc","band","mode","rst","rst"].into_iter().zip(fields) {
                    encode_slot(w,typ,value)?;
                }
            }
            return Ok(());
        }
        _ => return Err(bad()),
    };
    push_u(w,n);
    Ok(())
}

fn push_u(w: &mut Vec<u8>, mut v: u64) {
    loop {
        let x = (v & 0x7f) as u8;
        v >>= 7;
        if v != 0 { w.push(x | 0x80); } else { w.push(x); return; }
    }
}

fn push_tstr(w: &mut Vec<u8>, s: &str) {
    let d = s.as_bytes();
    push_u(w, (d.len() as u64) << 1);
    w.extend_from_slice(d);
}

/// Template and theme names for an editor palette. The compiled cards stay in the pack.
pub fn palette() -> Value {
    let mf = manifest();
    let themes = mf["themes"].as_array().map(|arr| {
        arr.iter().map(|t| json!({
            "id": t["id"].as_u64().unwrap_or(0),
            "key": t["key"].as_str().unwrap_or(""),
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
    json!({ "station": {"themes": station_manifest()["themes"], "templates": station_manifest()["templates"]}, "ext_id": 67, "themes": themes, "templates": templates, "slots": slots })
}

fn hex(b: &[u8]) -> String {
    const H: &[u8; 16] = b"0123456789abcdef";
    let mut s = String::with_capacity(b.len() * 2);
    for x in b {
        s.push(H[(x >> 4) as usize] as char);
        s.push(H[(x & 15) as usize] as char);
    }
    s
}
