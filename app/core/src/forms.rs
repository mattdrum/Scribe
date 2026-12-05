#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! Read existing ancillary form records against the bundled, append-only dictionaries.
//! Opaque wire storage/encoding is intentionally unchanged.
use crate::{fuel, read::R};
use serde_json::Value;
use std::{collections::BTreeMap, sync::OnceLock};

const MAX_TEXT: usize = 100_000;
pub(crate) const OMITTED: &str = "More field text omitted";
pub(crate) const UNAVAILABLE: &str =
    "Form body not shown: install the required dictionaries or update the viewer; original form bytes retained.";
pub(crate) const UNBOXED: &str = "Form body not shown: this form has no display box; original form bytes retained.";

pub(crate) struct Record {
    pub code: &'static str,
    pub title: &'static str,
    pub bounds: Option<[u32; 4]>,
    pub fields: Vec<(&'static str, Field)>,
}

pub(crate) enum Field {
    Text(String),
    Table(Vec<&'static str>, Vec<Vec<Option<String>>>),
}

type Result<T> = std::result::Result<T, ()>;

fn charge(units: usize) -> Result<()> {
    fuel::charge(units).then_some(()).ok_or(())
}

fn dictionary(id: u64) -> Option<&'static Value> {
    macro_rules! bundled {
        ($path:literal) => {{
            static DICT: OnceLock<Option<Value>> = OnceLock::new();
            DICT.get_or_init(|| serde_json::from_str(include_str!($path)).ok()).as_ref()
        }};
    }
    match id {
        0 => bundled!("../../../spec/equipment/equipment-dict-v1.json"),
        1 | 2 => bundled!("../../../spec/lexicon/lexicon-v1.json"),
        3 => bundled!("../../../spec/places/places-v1.json"),
        4 => bundled!("../../../spec/forms/forms-v1.json"),
        5 => bundled!("../../../spec/weather/weather-v1.json"),
        6 => bundled!("../../../spec/phrases/phrases-v1.json"),
        _ => None,
    }
}

fn key<'a>(d: &'a Value, name: &str) -> Result<&'a Value> { d.get(name).ok_or(()) }
fn text<'a>(d: &'a Value, name: &str) -> Result<&'a str> { key(d, name)?.as_str().ok_or(()) }
fn index(d: &Value, n: u64) -> Result<&Value> {
    d.get(usize::try_from(n).map_err(|_| ())?).ok_or(())
}
fn item_text(d: &Value) -> Result<&str> { d.as_str().ok_or(()) }
fn rows(d: &Value) -> Result<&[Value]> { d.as_array().map(Vec::as_slice).ok_or(()) }
fn get_id(d: &Value) -> Option<u64> { d.get("id")?.as_u64() }
fn num(r: &mut R<'_>) -> Result<u64> { r.u().map_err(|_| ()) }

fn append(out: &mut String, s: &str) -> Result<()> {
    if out.len().saturating_add(s.len()) > MAX_TEXT { return Err(()); }
    charge(s.len())?;
    out.push_str(s);
    Ok(())
}

fn literal(r: &mut R<'_>, out: &mut String) -> Result<()> {
    let text = crate::decode::tstr(r).map_err(|_| ())?;
    append(out, &text)
}

fn upper(s: &str) -> Result<String> {
    charge(s.len().saturating_mul(3))?;
    Ok(s.to_uppercase())
}

fn place(n: u64) -> Result<&'static Value> {
    index(key(dictionary(3).ok_or(())?, "entries")?, n)
}
fn cell(row: &Value, n: u64) -> Result<&str> { item_text(index(row, n)?) }

fn equipment(packed: u64, model: bool, out: &mut String) -> Result<()> {
    let cats = key(dictionary(0).ok_or(())?, "categories")?.as_object().ok_or(())?;
    charge(cats.len())?;
    let (family, cat) = cats.iter().find(|(_, v)| v.get("cat").and_then(Value::as_u64) == Some(packed & 15)).ok_or(())?;
    let entry = index(key(cat, "entries")?, packed >> 4)?;
    let optional = |k| text(entry, k).unwrap_or_default();
    let (name, make, m) = (optional("name"), optional("make"), optional("model"));
    if model { return append(out, if m.is_empty() { name } else { m }); }
    if !matches!(family.as_str(), "rig" | "antenna" | "amplifier" | "tuner" | "power" | "interface" | "accessory" | "rotator") {
        return append(out, if name.is_empty() { m } else { name });
    }
    charge(make.len().saturating_add(m.len()))?;
    if make.is_empty() || m.to_lowercase().starts_with(&make.to_lowercase()) {
        append(out, if m.is_empty() { make } else { m })
    } else {
        append(out, make)?;
        if !m.is_empty() {
            append(out, " ")?;
            append(out, m)?;
        }
        Ok(())
    }
}

fn segments(r: &mut R<'_>, n: u64, upper_names: bool, phrases: bool, out: &mut String) -> Result<()> {
    if n > u64::try_from(r.end.saturating_sub(r.p)).map_err(|_| ())? { return Err(()); }
    for _ in 0..n {
        let code = num(r)?;
        if code == 0 { literal(r, out)?; continue; }
        if code & 4 != 0 { append(out, " ")?; }
        let id = code >> 3;
        match code & 3 {
            1 => append(out, cell(index(key(dictionary(1).ok_or(())?, "terms")?, id)?, 0)?)?,
            2 => {
                let name = item_text(index(key(dictionary(2).ok_or(())?, "names")?, id)?)?;
                if upper_names { append(out, &upper(name)?)?; } else { append(out, name)?; }
            }
            3 => match id {
                0 | 1 => equipment(num(r)?, id == 1, out)?,
                2 => {
                    let packed = num(r)?;
                    let mut prefix = packed >> 1;
                    let mut chars = [0u8; 13];
                    let mut start = chars.len();
                    while prefix != 0 {
                        let digit = u8::try_from(prefix % 27).map_err(|_| ())?;
                        if digit == 0 { return Err(()); }
                        start = start.checked_sub(1).ok_or(())?;
                        *chars.get_mut(start).ok_or(())? = 64u8.checked_add(digit).ok_or(())?;
                        prefix /= 27;
                    }
                    append(out, std::str::from_utf8(chars.get(start..).ok_or(())?).map_err(|_| ())?)?;
                    let count = num(r)?;
                    append(out, &format!("-{count:0width$}", width = if packed & 1 != 0 { 5 } else { 4 }))?;
                }
                3 => {
                    let packed = num(r)?;
                    let row = place(packed >> 2)?;
                    match packed & 3 {
                        0 => append(out, cell(row, 2)?)?,
                        1 => append(out, cell(row, 1)?)?,
                        2 => {
                            append(out, cell(row, 2)?)?;
                            let qual = cell(row, 3)?;
                            if !qual.is_empty() { append(out, ", ")?; append(out, qual)?; }
                        }
                        _ => return Err(()),
                    }
                }
                4 if phrases => {
                    let packed = num(r)?;
                    let tpl = cell(index(key(dictionary(6).ok_or(())?, "phrases")?, packed >> 1)?, 0)?;
                    let upper_tpl;
                    let tpl = if packed & 1 != 0 { upper_tpl = upper(tpl)?; &upper_tpl } else { tpl };
                    let mut parts = tpl.split("{}");
                    append(out, parts.next().ok_or(())?)?;
                    for part in parts {
                        let count = num(r)?;
                        segments(r, count, upper_names, false, out)?;
                        append(out, part)?;
                    }
                }
                5 | 6 => {
                    let dict = if id == 5 { 5 } else { num(r)? };
                    if !matches!(dict, 4 | 5) { return Err(()); }
                    let entry = index(key(dictionary(dict).ok_or(())?, "texts")?, num(r)?)?;
                    append(out, cell(entry, 0)?)?;
                }
                _ => return Err(()),
            },
            _ => return Err(()),
        }
    }
    Ok(())
}

fn lex_text(r: &mut R<'_>) -> Result<String> {
    let head = num(r)?;
    let mut s = String::new();
    match head {
        0 => literal(r, &mut s)?,
        1 => return Err(()),
        _ => segments(r, head >> 1, head & 1 != 0, true, &mut s)?,
    }
    Ok(s)
}

fn date(mut days: u64) -> Result<String> {
    // A Gregorian 400-year cycle has 146097 days. The remaining search is
    // bounded to 400 years and charged for each visit, even for invalid input.
    let mut year = 2020u64.checked_add((days / 146_097).checked_mul(400).ok_or(())?).ok_or(())?;
    if year > 9999 { return Err(()); }
    days %= 146_097;
    let leap = |y: u64| y.is_multiple_of(4) && (!y.is_multiple_of(100) || y.is_multiple_of(400));
    loop {
        charge(1)?;
        let n = if leap(year) { 366 } else { 365 };
        if days < n { break; }
        days = days.checked_sub(n).ok_or(())?;
        year = year.checked_add(1).filter(|y| *y <= 9999).ok_or(())?;
    }
    for (i, m) in [31, if leap(year) { 29 } else { 28 }, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31].into_iter().enumerate() {
        charge(1)?;
        if days < m {
            let month = i.saturating_add(1);
            let day = days.saturating_add(1);
            return Ok(format!("{year:04}-{month:02}-{day:02}"));
        }
        days = days.checked_sub(m).ok_or(())?;
    }
    Err(())
}

fn clock(minutes: u64, zone: u64) -> Result<String> {
    let z = match zone { 0 => "", 1 => "L", 2 => "Z", _ => return Err(()) };
    if minutes >= 1440 { return Err(()); }
    Ok(format!("{:02}{:02}{z}", minutes / 60, minutes % 60))
}

fn number(n: i64) -> String {
    let u = n.unsigned_abs();
    format!("{}{}.{:05}", if n < 0 { "-" } else { "" }, u / 100_000, u % 100_000)
}

fn enum_value(name: &str, n: u64, forms: &'static Value) -> Result<&'static str> {
    let enum_list = key(key(forms, "enums")?, name)?;
    if enum_list.is_array() { return item_text(index(enum_list, n)?); }
    let source = item_text(enum_list)?;
    let (scope, name) = source.split_once(':').ok_or(())?;
    let (mut node, path) = if scope == "self" { (forms, name) } else if scope == "dict" {
        let (id, path) = name.split_once(':').ok_or(())?;
        (dictionary(id.parse().map_err(|_| ())?).ok_or(())?, path)
    } else { return Err(()); };
    for field in path.split('.') { node = key(node, field)?; }
    let row = index(node, n)?;
    row.as_str().map(Ok).unwrap_or_else(|| cell(row, if path == "beaufort" { 2 } else { 0 }))
}

fn value(r: &mut R<'_>, typ: &str, forms: &'static Value) -> Result<String> {
    if typ == "text" { return lex_text(r); }
    let tag = num(r)?;
    if tag & 1 != 0 { return lex_text(r); }
    let n = tag >> 1;
    match typ {
        "date" => date(n),
        "time" => clock(n >> 2, n & 3),
        "datetime" => {
            let minutes = n >> 2;
            Ok(format!("{} {}", date(minutes / 1440)?, clock(minutes % 1440, n & 3)?))
        }
        "int" => Ok(n.to_string()),
        "freq" if n % 10 == 0 => Ok(format!("{}.{:03}", n / 10_000, n % 10_000 / 10)),
        "freq" => Ok(format!("{}.{:04}", n / 10_000, n % 10_000)),
        "place" => {
            let row = place(n)?;
            let (code, name, qual) = (cell(row, 1)?, cell(row, 2)?, cell(row, 3)?);
            let airport = key(key(dictionary(3).ok_or(())?, "cats")?, "airport")?;
            if !qual.is_empty() && index(row, 0)? != airport {
                Ok(format!("{code}  ({name}, {qual})"))
            } else { Ok(format!("{code}  ({name})")) }
        }
        "latlon" => Ok(format!("{}, {}", number(r.s().map_err(|_| ())?), number(r.s().map_err(|_| ())?))),
        s if s.starts_with("enum:") => {
            let v = enum_value(s.strip_prefix("enum:").ok_or(())?, n, forms)?;
            charge(v.len())?;
            Ok(v.to_owned())
        }
        _ => Err(()),
    }
}

pub(crate) fn decode(bytes: &[u8]) -> Result<Record> {
    let mut r = R::new(bytes);
    if r.u8().map_err(|_| ())? != 1 { return Err(()); }
    let flags = r.u8().map_err(|_| ())?;
    if flags & !3 != 0 { return Err(()); }
    let mut box_value = [0; 4];
    let bounds = if flags & 1 != 0 {
        for v in &mut box_value { *v = u32::try_from(num(&mut r)?).map_err(|_| ())?; }
        Some(box_value)
    } else { None };
    if flags & 2 != 0 {
        let n = r.size().map_err(|_| ())?;
        if n > r.end.saturating_sub(r.p) / 2 { return Err(()); }
        for _ in 0..n {
            let id = num(&mut r)?;
            let version = num(&mut r)?;
            if dictionary(id).and_then(|d| d.get("version")).and_then(Value::as_u64).is_none_or(|v| v < version) {
                return Err(());
            }
        }
    }
    let forms = dictionary(4).ok_or(())?;
    let sc = rows(key(forms, "forms")?)?;
    charge(sc.len())?;
    let id = num(&mut r)?;
    let schema = sc.iter().find(|f| get_id(f) == Some(id)).ok_or(())?;
    let fields = rows(key(schema, "fields")?)?;
    let n = r.size().map_err(|_| ())?;
    if n > r.end.saturating_sub(r.p) / 2 { return Err(()); }
    let mut out = BTreeMap::new();
    for _ in 0..n {
        let id = num(&mut r)?;
        charge(fields.len())?;
        let (order, f) = fields.iter().enumerate().find(|(_, f)| get_id(f) == Some(id)).ok_or(())?;
        let typ = text(f, "type")?;
        let label = text(f, "label")?;
        let value = if typ == "table" {
            let cols = rows(key(f, "cols")?)?;
            let count = r.size().map_err(|_| ())?;
            if count > r.end.saturating_sub(r.p) { return Err(()); }
            charge(count.saturating_mul(cols.len()).saturating_add(cols.len()))?;
            let headers = cols.iter().map(|c| text(c, "label")).collect::<Result<_>>()?;
            let mut values = Vec::new();
            for _ in 0..count {
                let mut mask = num(&mut r)?;
                let mut cells = Vec::new();
                for col in cols {
                    cells.push(if mask & 1 != 0 { Some(value(&mut r, text(col, "type")?, forms)?) } else { None });
                    mask >>= 1;
                }
                if mask != 0 { return Err(()); }
                values.push(cells);
            }
            if values.is_empty() { continue; }
            Field::Table(headers, values)
        } else {
            let val = value(&mut r, typ, forms)?;
            if val.is_empty() { continue; }
            Field::Text(val)
        };
        out.insert(order, (label, value));
    }
    Ok(Record { code: text(schema, "code")?, title: text(schema, "title")?, bounds, fields: out.into_values().collect() })
}

use crate::hershey;

const MAX_LINES: usize = 64;
type Measured<'a> = Vec<Vec<(usize, &'a str, f64)>>;

pub(crate) struct Words<'a> {
    paragraphs: Measured<'a>,
    space: f64,
}

impl<'a> Words<'a> {
    pub(crate) fn new(s: &'a str) -> Result<Self> {
        charge(s.len().saturating_mul(4).saturating_add(1))?;
        let paragraphs = s.split('\n').map(|p| {
            let mut offset = 0usize;
            p.split(' ').map(|word| {
                let start = offset;
                offset = offset.saturating_add(word.len()).saturating_add(1);
                // Slice from this word's start through its intervening spaces.
                (start, p, hershey::advance_width(0, word, 1.0))
            }).collect()
        }).collect();
        Ok(Self { paragraphs, space: hershey::advance_width(0, " ", 1.0) })
    }

    // All callers walk measured advances, never prefixes or rebuilt strokes.
    pub(crate) fn walk(&self, max: f64, mut emit: impl FnMut(&'a str, f64)) -> Result<(usize, bool)> {
        let mut n = 0usize;
        for para in &self.paragraphs {
            let mut start = None;
            let mut width = 0.0;
            let mut paragraph = "";
            for &(byte, src, w) in para {
                charge(1)?;
                paragraph = src;
                if let Some(a) = start {
                    if width + self.space + w > max {
                        if n == MAX_LINES { return Ok((n, true)); }
                        let end = byte.saturating_sub(1);
                        emit(src.get(a..end).ok_or(())?, width);
                        n = n.saturating_add(1);
                        start = Some(byte);
                        width = w;
                        continue;
                    }
                }
                let nonempty = src.as_bytes().get(byte).is_some_and(|b| *b != b' ');
                if start.is_some() || nonempty {
                    width = if start.is_some() { width + self.space + w } else { w };
                    start = start.or(Some(byte));
                }
            }
            if n == MAX_LINES { return Ok((n, true)); }
            emit(paragraph.get(start.unwrap_or(paragraph.len())..).ok_or(())?, width);
            n = n.saturating_add(1);
        }
        Ok((n, false))
    }
}

// A first authoring slice for the existing ICS-213 schema (not a new wire form).
const ICS213_ID: u64 = 1;
const MAX_AUTHORED_FIELD: usize = 4096;

fn ics213_fields() -> Result<&'static [Value]> {
    let forms = dictionary(4).ok_or(())?;
    let form = rows(key(forms, "forms")?)?.iter().find(|f| get_id(f) == Some(ICS213_ID)).ok_or(())?;
    rows(key(form, "fields")?)
}

pub(crate) fn ics213_schema() -> Result<Value> {
    Ok(serde_json::json!({
        "fields": ics213_fields()?,
        "maxFieldBytes": MAX_AUTHORED_FIELD,
        "version": 1,
    }))
}

fn ics213_number(part: &str, width: usize) -> Option<u64> {
    (part.len() == width && part.bytes().all(|b| b.is_ascii_digit()))
        .then(|| part.parse::<u64>().ok()).flatten()
}

fn ics213_months(year: u64) -> [u64; 12] {
    let leap = year.is_multiple_of(4) && (!year.is_multiple_of(100) || year.is_multiple_of(400));
    [31, if leap { 29 } else { 28 }, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
}

fn ics213_days(s: &str) -> Option<u64> {
    let mut parts = s.split('-');
    let y = ics213_number(parts.next()?, 4)?;
    let m = ics213_number(parts.next()?, 2)?;
    let d = ics213_number(parts.next()?, 2)?;
    if !(2020..=9999).contains(&y) || !(1..=12).contains(&m) || parts.next().is_some() { return None; }
    let mi = usize::try_from(m.checked_sub(1)?).ok()?;
    let days = ics213_months(y);
    if !(1..=*days.get(mi)?).contains(&d) { return None; }
    let mut total = d.checked_sub(1)?;
    for year in 2020..y {
        if !fuel::charge(1) { return None; }
        for n in ics213_months(year) { total = total.checked_add(n)?; }
    }
    for &n in days.iter().take(mi) { total = total.checked_add(n)?; }
    Some(total)
}

/// HTML time (UTC in this authoring workflow), using the existing Z tag.
fn ics213_time(s: &str) -> Option<u64> {
    let (h, m) = s.split_once(':')?;
    let (h, m) = (ics213_number(h, 2)?, ics213_number(m, 2)?);
    if h >= 24 || m >= 60 { return None; }
    h.checked_mul(60)?.checked_add(m)?.checked_mul(4)?.checked_add(2)
}

pub(crate) fn author_ics213(spec: &Value) -> std::result::Result<Vec<u8>, String> {
    use crate::encode::{encode_doc_in_scope, W};
    let _author = fuel::AuthorScope::enter();
    let fallback = || "ICS-213 schema unavailable".to_owned();
    let fields = ics213_fields().map_err(|()| fallback())?;
    let values = spec.get("fields").and_then(Value::as_object).ok_or("Missing ICS-213 fields")?;
    let is_reply = spec.get("parent").is_some();
    let allowed: &[&str] = if is_reply {
        &["reply", "replied_name", "replied_position", "replied_datetime"]
    } else {
        &["incident_name", "to", "from", "subject", "date", "time", "message", "approved_name", "approved_position"]
    };
    if values.len() > allowed.len() { return Err("Too many fields for this editor".into()); }
    for (name, value) in values {
        let value = value.as_str().ok_or("A form field is not text")?;
        if !allowed.contains(&name.as_str()) || value.len() > MAX_AUTHORED_FIELD {
            return Err(format!("Unsupported or over-limit ICS-213 field: {name}"));
        }
        if !fuel::charge(value.len().saturating_add(name.len())) {
            return Err(fuel::active_exhausted().into());
        }
    }
    let required: &[&str] = if is_reply { &["reply", "replied_name"] }
        else { &["to", "from", "subject", "date", "time", "message"] };
    for name in required {
        if values.get(*name).and_then(Value::as_str).is_none_or(|value| value.trim().is_empty()) {
            return Err(format!("Required form field is empty: {name}"));
        }
    }
    let count = values.values().filter(|v| v.as_str().is_some_and(|s| !s.is_empty())).count();
    let mut w = W::new();
    w.u8(1); // ext 68 record version
    w.u8(3); // box and dictionary revision present
    for n in [12, 12, 396, 876, 1, 4, 1, ICS213_ID] { w.u(n); }
    w.u(u64::try_from(count).map_err(|_| "Field count overflow")?);
    for field in fields {
        let name = text(field, "key").map_err(|()| fallback())?;
        let Some(s) = values.get(name).and_then(Value::as_str).filter(|s| !s.is_empty()) else { continue };
        w.u(get_id(field).ok_or_else(fallback)?);
        match text(field, "type").map_err(|()| fallback())? {
            "text" => { w.u(0); w.tstr(s); } // one tstr, with existing STX when shorter
            "date" => w.u(ics213_days(s).and_then(|d| d.checked_mul(2)).ok_or("Use a valid date from 2020 onward")?),
            "time" => w.u(ics213_time(s).and_then(|v| v.checked_mul(2)).ok_or("Use a valid UTC time")?),
            "datetime" => {
                let (date, time) = s.split_once('T').ok_or("Use a valid UTC date and time")?;
                let minutes = ics213_days(date).and_then(|d| d.checked_mul(1440)).ok_or("Use a valid date from 2020 onward")?;
                let packed_time = ics213_time(time).ok_or("Use a valid UTC time")?;
                let packed = minutes.checked_mul(4).and_then(|v| v.checked_add(packed_time))
                    .and_then(|v| v.checked_mul(2)).ok_or("Date/time overflow")?;
                w.u(packed);
            }
            _ => return Err("Unsupported form type".into()),
        }
    }
    if fuel::denied() { return Err(fuel::active_exhausted().into()); }
    let mut chunks = vec![
        serde_json::json!({"type":"H","w":420,"h":900,"bg":0xffffff,"ops":[]}),
        serde_json::json!({"type":"x","ext_id":68,"data":{"$hex":crate::read::hex_encode(&w.b)}}),
    ];
    if is_reply {
        // The app supplies the reply4 value from the validated WASM receipt
        // of the opened original. This identifier is a link, not authority.
        let parent = spec.get("parent").and_then(Value::as_str).ok_or("Missing reply target")?;
        if parent.len() != 10 || !parent.starts_with("00") || !parent.bytes().all(|b| b.is_ascii_hexdigit()) {
            return Err("Invalid typed reply target".into());
        }
        chunks.push(serde_json::json!({"type":"p","data":{"$hex":parent}}));
    }
    encode_doc_in_scope(&serde_json::json!({"form":"file","version":1,"caps":0,"libset":0,"chunks":chunks}))
}

/// Return stable keys for an admitted, single typed ICS-213 file. Other
/// forms and version mismatches stay view/preserve-only in this slice.
pub(crate) fn inspect_ics213(bytes: &[u8], transfer_complete: bool) -> Result<Value> {
    let _scope = fuel::Scope::enter();
    let receipt = crate::refs::inspect(bytes, transfer_complete).map_err(|_| ())?;
    let doc = crate::decode::decode(bytes, crate::decode::Policy::Reject).map_err(|_| ())?;
    if !doc.complete_parse || fuel::denied() { return Err(()); }
    let mut found = None;
    for c in rows(key(&doc.value, "chunks")?)? {
        charge(1)?;
        if c.get("type").and_then(Value::as_str) != Some("x") || c.get("ext_id").and_then(Value::as_u64) != Some(68) {
            continue;
        }
        if found.is_some() { return Err(()); }
        let hex = text(key(c, "data")?, "$hex")?;
        charge(hex.len())?;
        let (pairs, remainder) = hex.as_bytes().as_chunks::<2>();
        if !remainder.is_empty() { return Err(()); }
        let body = pairs.iter().map(|pair| {
            let s = std::str::from_utf8(pair).map_err(|_| ())?;
            u8::from_str_radix(s, 16).map_err(|_| ())
        }).collect::<Result<Vec<_>>>()?;
        let record = decode(&body)?;
        if record.code != "ICS 213" { return Err(()); }
        let mut values = serde_json::Map::new();
        let fields = ics213_fields()?;
        for (label, field) in record.fields {
            charge(fields.len())?;
            let entry = fields.iter().find(|item| text(item,"label")==Ok(label)).ok_or(())?;
            let Field::Text(value) = field else { return Err(()); };
            charge(value.len())?;
            values.insert(text(entry,"key")?.into(), Value::String(value));
        }
        found = Some(Value::Object(values));
    }
    let values = found.ok_or(())?;
    let refs = receipt.to_json();
    if fuel::denied() { return Err(()); }
    Ok(serde_json::json!({"fields": values, "reply4": refs.get("reply4"), "references": refs.get("entries")}))
}
