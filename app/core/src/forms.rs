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
    pub recovery: Value,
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
                7.. => {
                    let n = r.size().map_err(|_| ())?;
                    r.raw(n).map_err(|_| ())?;
                    append(out, &format!("[lex #{id}]"))?;
                }
                _ => return Err(()),
            },
            _ => return Err(()),
        }
    }
    Ok(())
}

fn lex_text(r: &mut R<'_>, invalid: &mut bool) -> Result<String> {
    let head = num(r)?;
    let mut s = String::new();
    match head {
        0 => {
            let tag = num(r)?;
            let n = usize::try_from(tag >> 1).map_err(|_| ())?;
            let bytes = r.raw(n).map_err(|_| ())?;
            match crate::decode::tagged_string(tag, bytes) {
                Ok(value) => append(&mut s, &value)?,
                Err(_) if !fuel::denied() => { *invalid = true; return Ok("[unreadable field]".into()); }
                Err(_) => return Err(()),
            }
        }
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

fn value(r: &mut R<'_>, typ: &str, forms: &'static Value, invalid: &mut bool) -> Result<String> {
    if typ == "text" { return lex_text(r, invalid); }
    let tag = num(r)?;
    if tag & 1 != 0 { return lex_text(r, invalid); }
    let n = tag >> 1;
    if typ == "latlon" {
        return Ok(format!("{}, {}", number(r.s().map_err(|_| ())?), number(r.s().map_err(|_| ())?)));
    }
    let scalar = (|| match typ {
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
        s if s.starts_with("enum:") => {
            let v = enum_value(s.strip_prefix("enum:").ok_or(())?, n, forms)?;
            charge(v.len())?;
            Ok(v.to_owned())
        }
        _ => Err(()),
    })();
    match scalar {
        Err(()) if !fuel::denied() => { *invalid = true; Ok("[unreadable field]".into()) }
        result => result,
    }
}

pub(crate) fn decode(bytes: &[u8]) -> Result<Record> {
    read_record(bytes, None)
}

#[derive(Default)]
struct FieldSpans {
    count_at: usize,
    end: usize,
    rows: Vec<Value>,
}

/// Data-entry clients use the receiver's values and exact field extents so an
/// edit can copy every other value, dictionary declaration and layout byte.
pub fn editor_info(bytes: &[u8]) -> Value {
    let _scope = fuel::Scope::enter();
    if bytes.is_empty() {
        return dictionary(4).map(|schema| serde_json::json!({
            "forms":schema.get("forms"), "enums":schema.get("enums")
        })).unwrap_or(Value::Null);
    }
    let mut spans = FieldSpans::default();
    if bytes.len() > crate::MAX_INPUT_BYTES { return Value::Null; }
    match read_record(bytes, Some(&mut spans)) {
        Ok(record) => serde_json::json!({"code":record.code,"fields":spans.rows,
            "countAt":spans.count_at,"end":spans.end}),
        Err(_) => Value::Null,
    }
}

fn read_record(bytes: &[u8], mut spans: Option<&mut FieldSpans>) -> Result<Record> {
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
    if let Some(inspect) = spans.as_deref_mut() { inspect.count_at = r.p; }
    let mut out = BTreeMap::new();
    let mut rendered = Vec::new();
    let mut notices = Vec::new();
    let mut slot = None;
    let mut stopped = Value::Null;
    let result = (|| {
        let n = r.size().map_err(|_| ())?;
        for ordinal in 0..n {
            slot = None;
            let start = r.p;
            let id = num(&mut r)?;
            slot = Some(id);
            charge(fields.len().saturating_add(128))?;
            let (order, f) = fields.iter().enumerate().find(|(_, f)| get_id(f) == Some(id)).ok_or(())?;
            let label = text(f, "label")?;
            let typ = text(f, "type")?;
            let mut invalid = false;
            let (field, display) = if typ == "table" {
                let cols = rows(key(f, "cols")?)?;
                let count = r.size().map_err(|_| ())?;
                let headers = cols.iter().map(|c| text(c, "label")).collect::<Result<_>>()?;
                let mut values = Vec::new();
                let mut json_rows = Vec::new();
                for _ in 0..count {
                    let row = (|| {
                        charge(cols.len().saturating_add(1))?;
                        let mut mask = num(&mut r)?;
                        let mut cells = Vec::new();
                        let mut object = serde_json::Map::new();
                        for col in cols {
                            let cell = if mask & 1 != 0 {
                                let v = value(&mut r, text(col, "type")?, forms, &mut invalid)?;
                                object.insert(text(col, "key")?.to_owned(), Value::String(v.clone()));
                                Some(v)
                            } else { None };
                            cells.push(cell);
                            mask >>= 1;
                        }
                        if mask != 0 { return Err(()); }
                        Ok((cells, Value::Object(object)))
                    })();
                    match row {
                        Ok((cells, object)) => { values.push(cells); json_rows.push(object); }
                        Err(()) => {
                            out.insert(order, (label, Field::Table(headers, values)));
                            return Err(());
                        }
                    }
                }
                (Field::Table(headers, values), Value::Array(json_rows))
            } else {
                let v = value(&mut r, typ, forms, &mut invalid)?;
                (Field::Text(v.clone()), Value::String(v))
            };
            if let Some(inspect) = spans.as_deref_mut() {
                if invalid { return Err(()); }
                let editor = match &field {
                    Field::Table(_, rows) => serde_json::json!(rows),
                    Field::Text(_) => display.clone(),
                };
                inspect.rows.push(serde_json::json!({"id":id,"from":start,"to":r.p,"value":editor}));
            }
            if invalid {
                if !notices.contains(&"some fields could not be read") { notices.push("some fields could not be read"); }
                rendered.push(serde_json::json!({"ordinal":ordinal,"slot":id,"error":"unreadable field"}));
            } else {
                rendered.push(serde_json::json!({"ordinal":ordinal,"slot":id,"value":display}));
            }
            match &field {
                Field::Text(text) if text.is_empty() => { out.remove(&order); }
                Field::Table(_, rows) if rows.is_empty() => { out.remove(&order); }
                _ => { out.insert(order, (label, field)); }
            }
        }
        slot = None;
        if r.more() { return Err(()); }
        Ok(())
    })();
    if result.is_err() {
        if spans.is_some() || fuel::denied() { return Err(()); }
        stopped = serde_json::json!({"ordinal":rendered.len(), "slot":slot});
        notices.push("damaged card");
    }
    if let Some(inspect) = spans { inspect.end = r.p; }
    let recovery = serde_json::json!({"rendered":rendered, "stopped_at":stopped, "notices":notices,
        "verification": if notices.is_empty() { "unchecked" } else { "unverified" }});
    Ok(Record { code: text(schema, "code")?, title: text(schema, "title")?, bounds, fields: out.into_values().collect(), recovery })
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
