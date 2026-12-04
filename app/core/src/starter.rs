//! Starter-pack template references (SPEC §31, ext 67).
//! A receiver with the pack expands the reference into the compiled template and its
//! field values. Without the pack the slot values are listed as text.

use crate::keyed_slots::{self, Field, Value as WireValue};
use crate::encode::W;
use crate::decode::{self, tstr, Policy};
use crate::read::{crc16, R, ReadError};
use serde_json::{json, Value};
use std::collections::HashMap;
#[cfg(test)]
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
const MODES: [&str; 37] = [
    "", "SSB", "CW", "FM", "AM", "FT8", "FT4", "RTTY", "PSK31", "JS8", "VARA HF", "VARA FM", "Packet", "APRS", "DMR",
    "D-STAR", "C4FM", "Olivia", "SSTV", "Hell", "Q65", "MSK144", "JT65", "WSPR", "Meshtastic", "LoRa", "Winlink",
    "Pactor", "FreeDV", "Digital", "USB", "LSB", "Echolink", "AllStar", "ARDOP", "Contestia", "QUILL",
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

struct TplRef {
    template: u64,
    theme: Option<u64>,
    overrides: Vec<(usize, u8, u8, u8)>,
    slots: HashMap<String, SlotVal>,
    pack_id: u64,
    style: Option<u64>,
    lib_version: Option<u64>,
    switches: Vec<(u64, u64)>,
    extensions: Vec<(u64, Vec<u8>)>,
    received: Vec<(u64, String, bool)>,
}

struct Pack {
    #[cfg(test)]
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

fn pack() -> &'static Pack {
    static P: OnceLock<Pack> = OnceLock::new();
    P.get_or_init(load_pack)
}

#[cfg(test)]
fn historical_artwork() -> HashMap<(u64, u64), Value> {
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
    compiled
}

fn load_pack() -> Pack {
    let mf = manifest();
    let mut templates = HashMap::new();
    for t in mf["templates"].as_array().unwrap().iter().chain(library()["additional_artwork"].as_array().unwrap()) {
        let id = t["id"].as_u64().unwrap();
        let fields = t["fields"].as_array().unwrap().iter().map(|f| f.as_str().unwrap_or("").to_string()).collect();
        let places = t["slots"].as_array().unwrap().iter().filter_map(|s| s.as_str().map(str::to_owned)).collect();
        templates.insert(id, Template { places, default_theme: t["default_theme"].as_u64().unwrap_or(1), fields });
    }
    Pack { #[cfg(test)] compiled: historical_artwork(), templates }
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
    let mut y = 2020 + days.div_euclid(146097) * 400;
    days = days.rem_euclid(146097);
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

fn dec_value(r: &mut R, typ: &str, keyed: bool) -> Result<SlotVal, ReadError> {
    Ok(match typ {
        "str" => SlotVal::Text(read_text(r, keyed)?),
        "grid" => SlotVal::Text(int_to_grid(r.u()?)),
        "date" => SlotVal::Text(date_from_days(r.u()? as i64)),
        "utc" => {
            let n = r.u()?;
            SlotVal::Text(format!("{:02}{:02}", n / 60, n % 60))
        }
        "band" => {
            let i = r.u()? as usize;
            if i == BANDS.len() - 1 { SlotVal::Text(read_text(r, keyed)?) } else { SlotVal::Text(BANDS.get(i).copied().unwrap_or("other").into()) }
        }
        "mode" => {
            let i = r.u()? as usize;
            if i == 0 { SlotVal::Text(read_text(r, keyed)?) } else { SlotVal::Text(MODES.get(i).copied().unwrap_or("").into()) }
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
                let call = read_text(r, keyed)?;
                let utc = match dec_value(r, "utc", keyed)? { SlotVal::Text(s) => s, _ => String::new() };
                let band = match dec_value(r, "band", keyed)? { SlotVal::Text(s) => s, _ => String::new() };
                let mode = match dec_value(r, "mode", keyed)? { SlotVal::Text(s) => s, _ => String::new() };
                rows.push(Qso { call, utc, band, mode, rst_s: dec_rst(r.u()?), rst_r: dec_rst(r.u()?) });
            }
            SlotVal::Qsos(rows)
        }
        _ => return Err(ReadError(format!("slot {typ}"))),
    })
}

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
        ("qsos", WireValue::Bytes(bytes)) => {
            let mut body = R::new(bytes);
            let rows = dec_value(&mut body, typ, true)?;
            if body.more() { return Err(ReadError("trailing QSO data".into())); }
            rows
        }
        (_, WireValue::Signed(n)) if slot["wire_class"].as_u64() == Some(1) => SlotVal::Text(n.to_string()),
        ("snr", WireValue::Signed(n)) => SlotVal::Text(format!("{n:+03}")),
        ("band" | "mode", WireValue::Unsigned(n)) => {
            let (names, other): (&[&str], usize) = if typ == "band" { (&BANDS, BANDS.len()-1) } else { (&MODES, 0) };
            let Some(label) = usize::try_from(n).ok().filter(|i| *i != other).and_then(|i| names.get(i)) else {
                return Ok(None)
            };
            SlotVal::Text(label.to_string())
        }
        ("utc_s", WireValue::Unsigned(n)) if n < 86400 => SlotVal::Index(n),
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

fn wire_display(value: &WireValue) -> String {
    let blob = |b: &[u8]| std::str::from_utf8(b).ok()
        .filter(|s| !s.chars().any(char::is_control)).map(str::to_owned).unwrap_or_else(|| hex(b));
    match value {
        WireValue::Unsigned(n) => n.to_string(),
        WireValue::Signed(n) => n.to_string(),
        WireValue::Bytes(b) => blob(b),
        WireValue::Typed { type_id, version, payload } => {
            if *version == 0 {
                let typ = registry()["types"].as_array().and_then(|types| types.iter().find(|t| t["id"] == *type_id));
                if let Some(t) = typ {
                    if matches!(t["wire_class"].as_u64(), Some(0 | 1)) && enum_type(t["name"].as_str().unwrap()).is_none() {
                        let mut reader = R::new(payload);
                        if let Ok(n) = keyed_slots::uint(&mut reader) {
                            if !reader.more() {
                                return if t["wire_class"] == 1 { crate::read::unzz(n).to_string() } else { n.to_string() };
                            }
                        }
                    }
                }
            }
            format!("{} (type {type_id}, v{version})", blob(payload))
        }
    }
}

fn decode_ref(data: &[u8]) -> Result<TplRef, ReadError> {
    let mut r = R::new(data);
    let flags = r.u8()?;
    if flags & 0xf0 != 0 && flags & 8 == 0 {
        return Err(ReadError("reserved TPLREF flag bits set".into()));
    }
    let pack_id = if flags & 4 != 0 { r.u()? } else { 1 };
    let lib_version = if flags & 64 != 0 { Some(keyed_slots::uint(&mut r)?) } else { None };
    let template = r.u()?;
    let style = if flags & 16 != 0 { Some(keyed_slots::uint(&mut r)?) } else { None };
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
    let mut switches = Vec::new();
    if flags & 32 != 0 {
        for _ in 0..keyed_slots::uint(&mut r)? {
            switches.push((keyed_slots::uint(&mut r)?, keyed_slots::uint(&mut r)?));
        }
    }
    let mut extensions = Vec::new();
    if flags & 128 != 0 {
        for _ in 0..keyed_slots::uint(&mut r)? {
            let key = keyed_slots::uint(&mut r)?;
            extensions.push((key, keyed_slots::blob(&mut r)?.to_vec()));
        }
    }
    let mut received = Vec::new();
    let mut slots = HashMap::new();
    if flags & 8 != 0 {
        let expanded = crate::short_slots::decode_list(&mut r)?;
        for field in keyed_slots::decode(&mut R::new(&expanded))? {
            let id = field.slot_id;
            let def = registry_slots().iter().find(|slot| slot["id"].as_u64() == Some(id));
            let known = match def {
                Some(slot) => decode_keyed_value(slot, field.value)?,
                None => None,
            };
            if let (Some(slot), Some(value)) = (def, known) {
                received.push((id, value.display(), true));
                slots.insert(slot["name"].as_str().unwrap().into(), value);
            } else {
                received.push((id, wire_display(&field.value), false));
            }
        }
        if r.more() { return Err(ReadError("trailing keyed slot data".into())); }
    } else {
        for _ in 0..r.u()? {
            let Some(slot) = slot_of(r.u8()?) else { break };
            slots.insert(slot.name.into(), dec_value(&mut r, slot.typ, false)?);
        }
    }
    Ok(TplRef { template, theme, overrides, slots, pack_id, style, lib_version, switches, extensions, received })
}

fn flat_slots(slots: &HashMap<String, SlotVal>) -> HashMap<String, String> {
    let mut out = HashMap::new();
    for (k, v) in slots {
        match v {
            SlotVal::Index(n) if k == "utc_s" => { out.insert(k.clone(), format!("{:02}:{:02}:{:02}", n / 3600, n / 60 % 60, n % 60)); }
            SlotVal::Index(n) => { out.insert(k.clone(), n.to_string()); }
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
        out.push(b[i] as char);
        i += 1;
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
        out.push(b[i] as char);
        i += 1;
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

fn extra_fields(r: &TplRef, template: Option<&Template>) -> Vec<Value> {
    let mut extras = Vec::new();
    for (id, value, known) in &r.received {
        let slot = registry_slots().iter().find(|slot| slot["id"].as_u64() == Some(*id));
        let name = slot.and_then(|s| s["name"].as_str());
        if *known && template.is_some_and(|t| t.places.iter().any(|s| Some(s.as_str()) == name)) {
            continue;
        }
        let label = u8::try_from(*id).ok().and_then(slot_of).map(|s| s.label)
            .or(name).map(str::to_owned).unwrap_or_else(|| format!("slot #{id}"));
        extras.push(json!({"id": id, "label": label, "value": value}));
    }
    extras
}

fn hint(r: &TplRef, key: u64) -> Option<u64> {
    let (_, body) = r.extensions.iter().rev().find(|(k, _)| *k == key)?;
    let mut reader = R::new(body);
    let id = keyed_slots::uint(&mut reader).ok()?;
    if reader.more() { None } else { Some(id) }
}

fn library() -> &'static Value {
    static LIBRARY: OnceLock<Value> = OnceLock::new();
    LIBRARY.get_or_init(|| {
        let bytes = include_bytes!("../../../spec/library/library-v2.sbtl");
        let definitions = bytes.strip_prefix(b"SBTL\x01").expect("compiled library header");
        serde_json::from_reader(brotli::Decompressor::new(definitions, 4096)).expect("compiled library")
    })
}

/// Assemble the selected page, style geometry and theme-specific drawing operands on demand.
fn compose(id: u64, theme: u64) -> Option<Value> {
    let lib = library();
    let name = manifest()["templates"].as_array()?.iter().chain(lib["additional_artwork"].as_array()?)
        .find(|row| row["id"] == id)?["key"].as_str()?;
    let style = &lib["styles"][name];
    let w = style["size"][0].as_u64()?;
    let h = style["size"][1].as_u64()?;
    let program = &lib["program"];
    let th = program["theme_ids"].as_array()?.iter().position(|n| *n == theme)?;
    let page = &program["pages"][format!("{w}x{h}")][th];
    let mut bytes = Vec::new();
    for n in [id, w, h, ROLE_SLOT0 + 1] { push_u(&mut bytes, n); }
    let mut append = |token: &Value| -> Option<()> {
        let index = token.as_i64()?;
        let index = if index < 0 { program["choices"][(-1-index) as usize][th].as_u64()? as usize }
            else { index as usize };
        bytes.extend(decode_hex(program["fragments"][index].as_str()?)?);
        Some(())
    };
    append(&page[0])?;
    for op in style["palette_program"].as_array()? { append(op)?; }
    append(&page[1])?;
    for op in style["draw_program"].as_array()? { append(op)?; }
    decode::parse_payload("T", &bytes, 1, &mut Vec::new()).ok()
}

fn schemas() -> &'static [Value] {
    library()["templates"].as_array().expect("schema records")
}

fn schema(id: u64) -> Option<&'static Value> {
    schemas().iter().find(|s| s["id"].as_u64() == Some(id))
}

fn alias_schema(id: u64) -> Option<u64> {
    let old = manifest()["templates"].as_array()?.iter().find(|t| t["id"] == id)?;
    schemas().iter().find(|s| s["aliases"].as_array().is_some_and(|a| a.contains(&old["key"])))?["id"].as_u64()
}

fn artwork(id: u64, style: Option<u64>, switches: &[(u64, u64)]) -> (Option<u64>, bool) {
    let aliases = manifest()["templates"].as_array().unwrap();
    let old = aliases.iter().find(|t| t["id"] == id);
    let row = old.and_then(|t| schemas().iter().find(|s|
        s["aliases"].as_array().is_some_and(|names| names.contains(&t["key"]))
    )).or_else(|| schema(id));
    let style = style.filter(|n| *n != 0);
    let styles = row.and_then(|s| library()["style_sets"].get(s["style_set"].as_str()?));
    let choice = style.and_then(|n| styles?.get(n.to_string())?.as_str());
    let key = choice.or_else(|| old.and_then(|t| t["key"].as_str()))
        .or_else(|| row.and_then(|s| s["artwork"].as_str()));
    let map_mode = switches.iter().rev().find(|(key, _)| *key == 6).map(|s| s.1).unwrap_or(u64::from(id == 4));
    let key = match (key, map_mode) {
        (Some("classic-l" | "classic-l-nomap"), 1) => Some("classic-l-nomap"),
        (Some("classic-l" | "classic-l-nomap"), 2) => Some("classic-l"),
        _ => key,
    };
    let alias = key.and_then(|k| aliases.iter().chain(library()["additional_artwork"].as_array()?).find(|t| t["key"] == k)?["id"].as_u64());
    (alias, style.is_some() && choice.is_none())
}

fn resolve_schema(r: &TplRef, pk: &Pack) -> (Option<u64>, Option<String>) {
    let known = |id| (id <= 26 && pk.templates.contains_key(&id)) || schema(id).is_some();
    if known(r.template) { return (Some(r.template), None); }
    let effective = hint(r, 1).filter(|id| known(*id)).or_else(|| {
        schemas().iter().find(|s| s["generic"] == true && s["family"].as_u64() == Some(r.template >> 8))?["id"].as_u64()
    });
    let version = r.lib_version.or_else(|| hint(r, 6)).map(|n| format!(" v{n}")).unwrap_or_default();
    (effective, Some(format!("Sent with template library{version}; shown with a default layout. Update the template library to see it as designed.")))
}

fn fallback_chunk(r: &TplRef, title: Option<&str>) -> (Value, String) {
    let mut lines = Vec::new();
    for def in registry_slots() {
        let name = def["name"].as_str().unwrap();
        let label = slot_of(def["id"].as_u64().unwrap() as u8).map_or(name, |s| s.label);
        if let Some(v) = r.slots.get(name) {
            match v {
                SlotVal::Qsos(rows) => {
                    for (i, q) in rows.iter().enumerate() {
                        lines.push(format!("QSO {}: {}  {}z  {}  {}  {}/{}", i + 1, q.call, q.utc, q.band, q.mode, q.rst_s, q.rst_r));
                    }
                }
                SlotVal::Text(text) => lines.push(format!("{label}: {text}")),
                SlotVal::Index(n) => lines.push(format!("{label}: {n}")),
            }
        }
    }
    if !r.received.is_empty() {
        lines = extra_fields(r, None).iter().map(|f| format!("{}: {}",
            f["label"].as_str().unwrap(), f["value"].as_str().unwrap())).collect();
    }
    if let Some(title) = title { lines.insert(0, title.to_owned()); }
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
pub fn expand(chunks: &mut Vec<Value>, notices: &mut Vec<String>) -> Vec<Value> {
    let mut extras = Vec::new();
    let pk = pack();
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
        let (effective, mut note) = if r.pack_id == 1 { resolve_schema(&r, pk) } else { (None, None) };
        let selected_style = if effective == Some(r.template) { r.style } else { hint(&r, 2) };
        let (alias, style_fallback) = effective.map(|id| artwork(id, selected_style, &r.switches)).unwrap_or_default();
        let tm = alias.and_then(|id| pk.templates.get(&id));
        extras.extend(extra_fields(&r, tm));
        let (Some(tm), Some(template)) = (tm, alias) else {
            let title = effective.and_then(schema).and_then(|s| s["name"].as_str()).unwrap_or("Extra fields");
            let (d, fallback_notice) = fallback_chunk(&r, Some(title));
            if r.pack_id != 1 { notices.push(fallback_notice); }
            else if let Some(message) = note { notices.push(message); }
            else if style_fallback { notices.push("Shown with the default style.".into()); }
            out.push(d);
            continue;
        };
        let requested = r.theme.filter(|n| *n != 0).unwrap_or(tm.default_theme);
        let theme = if library()["themes"].get(requested.to_string()).is_some() { requested }
            else if library()["themes"].get(tm.default_theme.to_string()).is_some() { tm.default_theme } else { 2 };
        if note.is_none() {
            let theme_fallback = theme != requested;
            note = match (style_fallback, theme_fallback) {
                (true, true) => Some("Shown with the default style and theme.".into()),
                (true, false) => Some("Shown with the default style.".into()),
                (false, true) => Some("Shown with the default theme.".into()),
                _ => None,
            };
        }
        if let Some(text) = note { notices.push(text); }
        let Some(compiled) = compose(template, theme) else {
            out.push(fallback_chunk(&r, None).0);
            continue;
        };
        let t = apply_overrides(&compiled, &r.overrides);
        let flat = flat_slots(&r.slots);
        let values: Vec<Value> = tm.fields.iter().map(|f| Value::String(expand_field(f, &flat))).collect();
        let tid = t["tid"].clone();
        let payload = encode_t_payload(&t);
        let tcrc = crc16(&payload);
        out.push(t);
        out.push(json!({"type": "F", "tid": tid, "tcrc": tcrc, "values": values, "ops": [], "cmode": 0}));
    }
    *chunks = out;
    extras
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
    if !s.is_ascii() || s.len() % 2 != 0 { return None; }
    (0..s.len()).step_by(2).map(|i| u8::from_str_radix(&s[i..i + 2], 16).ok()).collect()
}

/// Return editable fields for a losslessly round-trippable reference to the deployed pack.
pub fn read_card(payload: &str) -> Result<Value, String> {
    let raw = decode_hex(payload).ok_or("invalid template reference")?;
    let r = decode_ref(&raw).map_err(|e| e.to_string())?;
    if r.pack_id != 1 {
        return Err("unknown template pack".into());
    }
    let mut slots = json!({});
    for (key, value) in &r.slots {
        slots[key] = match value {
            SlotVal::Text(text) => json!(text),
            SlotVal::Index(n) => json!(n),
            SlotVal::Qsos(rows) => json!(rows
                .iter()
                .map(|q| [&q.call, &q.utc, &q.band, &q.mode, &q.rst_s, &q.rst_r])
                .collect::<Vec<_>>()),
        };
    }
    let mut overrides = json!({});
    for (role, red, green, blue) in r.overrides {
        overrides[ROLES[role]] = json!(format!("#{red:02x}{green:02x}{blue:02x}"));
    }
    let mut spec = json!({"template": r.template, "theme": r.theme, "overrides": overrides, "slots": slots});
    if let Some(style) = r.style { spec["style"] = json!(style); }
    if let Some(version) = r.lib_version { spec["lib_version"] = json!(version); }
    if !r.switches.is_empty() { spec["switches"] = json!(r.switches); }
    if !r.extensions.is_empty() {
        spec["header_ext"] = json!(r.extensions.iter().map(|(key, data)| (key, hex(data))).collect::<Vec<_>>());
    }
    if encode_ref(&spec, r.template, r.theme)? != raw {
        return Err("reference contains fields this form cannot preserve".into());
    }
    Ok(spec)
}

/// Build a small card: by reference, or filled in so a receiver without the pack still draws it.
pub fn card(spec: &Value) -> Result<Vec<u8>, String> {
    let template = spec["template"].as_u64().ok_or("template")?;
    let theme = spec.get("theme").and_then(|v| v.as_u64());
    let by_ref = spec["by_ref"].as_bool().unwrap_or(true);
    let pk = pack();
    let switches = switches_of(spec)?;
    let alias = artwork(template, spec["style"].as_u64(), &switches).0.ok_or("this schema has no editable starter artwork")?;
    let tm = &pk.templates[&alias];
    let theme_id = theme.unwrap_or(tm.default_theme);
    let compiled = compose(alias, theme_id).ok_or("unknown theme")?;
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
    let t = apply_overrides(&compiled, &r.overrides);
    let flat = flat_slots(&r.slots);
    let values: Vec<_> = tm.fields.iter().map(|f| expand_field(f, &flat)).collect();
    let field = |index: &Value| -> String {
        index.as_u64().and_then(|id| values.get(id as usize)).cloned().unwrap_or_default()
    };
    let mut header = Vec::new();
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

fn switches_of(spec: &Value) -> Result<Vec<(u64, u64)>, String> {
    serde_json::from_value(spec.get("switches").cloned().unwrap_or(json!([]))).map_err(|e| e.to_string())
}

fn encode_ref(spec: &Value, template: u64, theme: Option<u64>) -> Result<Vec<u8>, String> {
    let overrides = overrides_of(spec);
    let mut w = Vec::new();
    let style = spec.get("style").and_then(Value::as_u64).filter(|&v| v != 0);
    let version = spec.get("lib_version").and_then(Value::as_u64);
    let mut switches = switches_of(spec)?;
    let map_off = switches == [(6, 1)];
    let ext: Vec<(u64,String)> = serde_json::from_value(spec.get("header_ext").cloned().unwrap_or(json!([]))).map_err(|e| e.to_string())?;
    let (template, style) = if (style.is_some() || template >= 128 || map_off)
        && version.is_none() && (switches.is_empty() || map_off) && ext.is_empty() {
        match artwork(template, style, &switches) {
            (Some(alias), false) if alias_schema(alias) == alias_schema(template).or(Some(template))
                && (switches.is_empty() || alias == 4) => {
                switches.clear();
                (alias, None)
            },
            _ => (template, style),
        }
    } else { (template, style) };
    let flags = 8 | u8::from(theme.is_some()) | (u8::from(!overrides.is_empty()) << 1)
        | (u8::from(style.is_some()) << 4) | (u8::from(!switches.is_empty()) << 5)
        | (u8::from(version.is_some()) << 6) | (u8::from(!ext.is_empty()) << 7);
    w.push(flags);
    if let Some(n) = version { push_u(&mut w, n); }
    push_u(&mut w, template);
    if let Some(n) = style { push_u(&mut w, n); }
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
    if !switches.is_empty() {
        push_u(&mut w, switches.len() as u64);
        for (key, value) in switches { push_u(&mut w, key); push_u(&mut w, value); }
    }
    if !ext.is_empty() {
        push_u(&mut w, ext.len() as u64);
        for (key, encoded) in ext {
            let bytes = decode_hex(&encoded).ok_or("invalid header extension hex")?;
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
        "uint" | "utc_s" => {
            let n = value.as_u64().or_else(|| value.as_str()?.parse().ok()).ok_or("expected unsigned integer")?;
            if n < slot["min"].as_u64().unwrap_or(0) || slot["max"].as_u64().is_some_and(|max| n > max)
                || (typ == "utc_s" && n >= 86400) { return Err(format!("{} outside its allowed range", slot["name"])); }
            WireValue::Unsigned(n)
        }
        _ if slot["wire_class"].as_u64() == Some(1) => {
            let n = value.as_i64().or_else(|| value.as_str()?.parse().ok()).ok_or("expected signed integer")?;
            WireValue::Signed(n)
        }
        "str" | "call" => {
            let s = value.as_str().ok_or("expected string")?;
            if typ == "call" && !valid_call(s) { return Err("invalid callsign".into()); }
            WireValue::Bytes(s.as_bytes())
        }
        t if enum_type(t).is_some() => {
            let index = if let Some(n) = value.as_u64() {
                if (t == "mode" && (n == 0 || n >= MODES.len() as u64))
                    || (t == "band" && n >= (BANDS.len()-1) as u64) {
                    return Err("custom enum values require a label".into());
                }
                Some(n)
            } else {
                let s = value.as_str().ok_or("expected enum index or string")?;
                match t {
                    "band" => BANDS[..BANDS.len()-1].iter().position(|v|
                        v.replace(' ', "").eq_ignore_ascii_case(&s.trim().replace(' ', ""))).map(|i| i as u64),
                    "mode" => MODES[1..].iter().position(|v| v.eq_ignore_ascii_case(s.trim())).map(|i| i as u64 + 1),
                    _ => slot["enum"].as_array().and_then(|items|
                        items.iter().position(|v| v.as_str() == Some(s))).map(|i| i as u64 + 1),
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
            let n = s.parse::<i32>().map_err(|_| bad())? as i64;
            ((n << 1) ^ (n >> 63)) as u64
        }
        "grid" => {
            let upper = s.to_ascii_uppercase();
            let b = upper.as_bytes();
            if !matches!(
                b,
                [b'A'..=b'R', b'A'..=b'R', b'0'..=b'9', b'0'..=b'9']
                    | [
                        b'A'..=b'R',
                        b'A'..=b'R',
                        b'0'..=b'9',
                        b'0'..=b'9',
                        b'A'..=b'X',
                        b'A'..=b'X'
                    ]
            ) {
                return Err("enter a grid such as FM18ab".into());
            }
            grid_to_int(&upper)
        }
        "utc" => {
            let t = s.trim_end_matches(['Z', 'z']).replace(':', "");
            if t.len() > 4 || !t.bytes().all(|b| b.is_ascii_digit()) {
                return Err(bad());
            }
            let t = t.parse::<u64>().map_err(|_| bad())?;
            if t / 100 > 23 || t % 100 > 59 {
                return Err("enter a UTC time such as 1432".into());
            }
            t / 100 * 60 + t % 100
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
                28 + u64::from(leap(y)),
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
            if d == 0 || d > months[m as usize - 1] {
                return Err(bad());
            }
            (2020..y).map(|v| 365 + u64::from(leap(v))).sum::<u64>()
                + months[..m as usize - 1].iter().sum::<u64>()
                + d
                - 1
        }
        "freq" => {
            let n = s.parse::<f64>().map_err(|_| bad())? * 10000.0;
            if !n.is_finite() || n < 0.0 || n >= u64::MAX as f64 {
                return Err(bad());
            }
            n.round() as u64
        }
        "rst" => {
            if s.starts_with(['+', '-']) {
                let n = s.parse::<i32>().map_err(|_| bad())?;
                if !(-99..=99).contains(&n) {
                    return Err(bad());
                }
                (2099 + n) as u64
            } else {
                if !(2..=3).contains(&s.len()) || !s.bytes().all(|b| b.is_ascii_digit()) {
                    return Err(bad());
                }
                s.parse::<u64>().map_err(|_| bad())? + if s.len() == 2 { 1000 } else { 0 }
            }
        }
        "band" | "mode" => {
            let (names, fallback): (&[&str], usize) = if typ == "mode" {
                (&MODES, 0)
            } else {
                (&BANDS, BANDS.len() - 1)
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
        let x = (v & 0x7f) as u8;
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
            "accent": t["colors"]["accent"].clone(),
            "label": t["label"].as_str().unwrap_or(""),
        })).collect::<Vec<_>>()
    }).unwrap_or_default();
    let mut templates = mf["templates"].as_array().map(|arr| {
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
    templates.extend(library()["additional_artwork"].as_array().unwrap().iter().filter(|t| t["schema"].is_number()).cloned());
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
    for (name, label) in [("quill_variant","QUILL variant"), ("quill_bps","Speed (bit/s)"), ("quill_lane","Lane (0–8)"),
                           ("quill_net","Net operation"), ("utc_s","UTC (seconds since midnight)")] {
        let row = registry_slots().iter().find(|s| s["name"] == name).unwrap();
        slots.push(json!({"id":row["id"], "name":name, "label":label, "type":row["type"], "choices":row["enum"]}));
    }
    json!({ "ext_id": 67, "themes": themes, "templates": templates, "slots": slots })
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

#[cfg(test)]
mod receiver_tests {
    use super::*;

    #[test]
    fn fallback_vectors() {
        let cases: Vec<Value> = serde_json::from_str(include_str!("../../../spec/library/fallback-vectors.json")).unwrap();
        for case in cases {
            let payload = case["payload_hex"].as_str().unwrap();
            let bytes = decode_hex(payload).unwrap();
            let reference = decode_ref(&bytes).unwrap();
            let (schema, _) = resolve_schema(&reference, pack());
            assert_eq!(json!(schema), case["schema"], "{}", case["name"]);
            let ext = json!({"type": "x", "ext_id":67, "data":{"$hex":payload}});
            if let Some(art) = case["artwork"].as_str() {
                let mut chunks = vec![ext.clone()];
                expand(&mut chunks, &mut Vec::new());
                let alias = manifest()["templates"].as_array().unwrap().iter().find(|t| t["key"] == art).unwrap()["id"].as_u64().unwrap();
                let theme = case["theme"].as_u64().unwrap();
                assert_eq!(chunks[0], pack().compiled[&(alias, theme)], "{}", case["name"]);
            }
            let doc = json!({"version":1, "caps":0, "libset":1, "chunks":[ext]});
            let original = crate::encode_doc(&doc).unwrap();
            let decoded = crate::decode(&original, crate::Policy::BestEffort).unwrap();
            let view = crate::render_doc(&original, 0.0, 0);
            let extras: Vec<_> = view.extra_fields.iter().map(|r| json!([r["id"],r["value"]])).collect();
            assert_eq!(json!(extras), case["extras"], "{}", case["name"]);
            if let Some(warning) = case["warning"].as_str() {
                assert_eq!(view.notices.iter().filter(|s| s.as_str() == warning).count(), 1);
            }
            assert_eq!(crate::encode_doc(&decoded.value).unwrap(), original);
        }
    }

    #[test]
    fn postcard_vector_matches_the_reference_drawing() {
        use sha2::{Digest, Sha256};
        let case: Value = serde_json::from_str(include_str!("../../../spec/library/style-theme-vector.json")).unwrap();
        let mut chunks = vec![json!({"type":"x","ext_id":67,"data":{"$hex":case["payload_hex"]}})];
        let mut notices = Vec::new();
        expand(&mut chunks, &mut notices);
        assert!(notices.is_empty());
        assert_eq!(hex(&Sha256::digest(encode_t_payload(&chunks[0]))), case["t_sha256"]);
    }

    #[test]
    fn compose_matches_every_historical_chunk() {
        for (&(id, theme), original) in &pack().compiled {
            assert_eq!(&compose(id, theme).unwrap(), original, "artwork {id}, theme {theme}");
        }
    }

    #[test]
    fn alias_resolution_vectors() {
        let cases: Vec<Value> = serde_json::from_str(include_str!("../../../spec/library/alias-resolution-vectors.json")).unwrap();
        assert_eq!(cases.len(), 26);
        for case in cases {
            let alias = case["alias"].as_u64().unwrap();
            let schema_id = case["schema"].as_u64().unwrap();
            assert_eq!(alias_schema(alias), Some(schema_id));
            assert_eq!(schema(schema_id).unwrap()["style_set"], case["style_set"]);
            for form in ["alpha_hex", "keyed_hex", "explicit_hex"] {
                let payload = case[form].as_str().unwrap();
                let r = decode_ref(&decode_hex(payload).unwrap()).unwrap();
                assert_eq!(artwork(r.template, r.style, &r.switches), (Some(alias), false));
                let mut chunks = vec![json!({"type":"x","ext_id":67,"data":{"$hex":payload}})];
                let mut notices = Vec::new();
                expand(&mut chunks, &mut notices);
                let theme = pack().templates[&alias].default_theme;
                assert!(notices.is_empty());
                assert_eq!(chunks[0], pack().compiled[&(alias, theme)]);
            }
            let spec = json!({"style": case["style"], "switches": case["switches"], "slots": {}});
            assert_eq!(hex(&encode_ref(&spec, schema_id, None).unwrap()), case["keyed_hex"]);
        }
    }

    #[test]
    fn explicit_styles_fit_the_same_alias_budget() {
        for schema in schemas() {
            let Some(set) = schema["style_set"].as_str() else { continue };
            let styles = library()["style_sets"][set].as_object().unwrap();
            let template = schema["id"].as_u64().unwrap();
            for (index, name) in styles {
                let alias = manifest()["templates"].as_array().unwrap().iter()
                    .find(|row| row["key"] == *name);
                let Some(alias) = alias.and_then(|r| r["id"].as_u64()) else { continue };
                for slots in [json!({"pass_utc":"0000"}), json!({"message":"Riverbend radio club"})] {
                    let style = index.parse::<u64>().unwrap();
                    let selected = encode_ref(&json!({"slots":slots,"style":style}), template, None).unwrap();
                    let legacy = encode_ref(&json!({"slots":slots}), alias, None).unwrap();
                    if alias_schema(alias) == Some(template) {
                        assert_eq!(selected, legacy);
                    } else {
                        let r = decode_ref(&selected).unwrap();
                        assert_eq!((r.template, r.style), (template, Some(style)));
                        assert_eq!(artwork(template, Some(style), &[]), (Some(alias), false));
                    }
                }
            }
        }
    }

    #[test]
    fn malformed_extended_header() {
        for raw in ["100500", "8805013204ff", "28050163"] {
            assert!(decode_ref(&decode_hex(raw).unwrap()).is_err());
        }
    }

    #[test]
    fn compact_vectors() {
        let cases: Value = serde_json::from_str(include_str!("../../../spec/library/compact-vectors.json")).unwrap();
        for case in cases.as_array().unwrap() {
            let ordinary = decode_hex(case["ordinary"].as_str().unwrap()).unwrap();
            let compact = decode_hex(case["compact"].as_str().unwrap()).unwrap();
            assert_eq!(crate::compact_slots::group_candidate(&keyed_slots::decode(&mut R::new(&ordinary)).unwrap()).unwrap(), compact);
            assert_eq!(crate::compact_slots::unpack(&mut R::new(&compact)).unwrap(), ordinary);
        }
    }

    #[test]
    fn historical_stx1_string_is_read_only() {
        let alpha = decode_hex("00050117195b0c7a32136447841e257ec0").unwrap();
        let reference = decode_ref(&alpha).unwrap();
        assert!(matches!(reference.slots.get("message"), Some(SlotVal::Text(s)) if s == "Riverbend radio club"));
        let spec = json!({"template": 5, "slots": {"message": "Riverbend radio club"}});
        let keyed = encode_ref(&spec, 5, None).unwrap();
        assert_ne!(keyed[0] & 8, 0);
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
        let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let python = std::env::var("SCRIBE_PYTHON").unwrap_or_else(|_| "python3".into());
        let run = std::process::Command::new(python)
            .current_dir(root)
            .args(args)
            .output().expect("run the Python reference");
        assert!(run.status.success(), "{}", String::from_utf8_lossy(&run.stderr));
        let cases: Vec<Value> = serde_json::from_slice(&run.stdout).unwrap();
        for case in cases {
            if let Some(raw) = case["keyed_hex"].as_str() {
                assert_eq!(hex(&keyed_slot_block(&case).unwrap()), raw, "{}", case["name"]);
            }
            if let Some(forms) = case["candidates"].as_object() {
                let ordinary = keyed_slot_block(&case).unwrap();
                let fields = keyed_slots::decode(&mut R::new(&ordinary)).unwrap();
                let short = crate::short_slots::short_tags(&fields).unwrap();
                assert_eq!(short.as_deref().map(hex).as_deref(), forms.get("short").and_then(Value::as_str));
                for (form, value) in forms {
                    let bytes = decode_hex(value.as_str().unwrap()).unwrap();
                    assert_eq!(crate::short_slots::decode_list(&mut R::new(&bytes)).unwrap(),
                               ordinary, "{} {form}", case["name"]);
                }
            }
            let tid = case["template"].as_u64().unwrap();
            let bytes = encode_ref(&case, tid, case["theme"].as_u64()).unwrap();
            assert_eq!(hex(&bytes), case["hex"].as_str().unwrap(), "{}", case["name"]);
            let restored = read_card(case["hex"].as_str().unwrap()).unwrap();
            assert_eq!(restored["template"], tid);
        }
    }

    #[test]
    fn alpha_alias_roundtrip() {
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
