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
    pub id: u64,
    pub code: &'static str,
    pub title: &'static str,
    pub bounds: Option<[u32; 4]>,
    pub fields: Vec<(&'static str, &'static str, Field)>,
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

fn enum_rows<'a>(name: &str, forms: &'a Value) -> Result<(&'a [Value], usize)> {
    let enum_list = key(key(forms, "enums")?, name)?;
    if let Some(list) = enum_list.as_array() { return Ok((list.as_slice(), 0)); }
    let source = item_text(enum_list)?;
    let (scope, name) = source.split_once(':').ok_or(())?;
    let (mut node, path) = if scope == "self" { (forms, name) } else if scope == "dict" {
        let (id, path) = name.split_once(':').ok_or(())?;
        (dictionary(id.parse().map_err(|_| ())?).ok_or(())?, path)
    } else { return Err(()); };
    for field in path.split('.') { node = key(node, field)?; }
    Ok((rows(node)?, if path == "beaufort" { 2 } else { 0 }))
}

fn enum_label(row: &Value, col: usize) -> Result<&str> {
    row.as_str().map(Ok).unwrap_or_else(|| item_text(row.get(col).ok_or(())?))
}

fn enum_value(name: &str, n: u64, forms: &'static Value) -> Result<&'static str> {
    let (list, col) = enum_rows(name, forms)?;
    enum_label(list.get(usize::try_from(n).map_err(|_| ())?).ok_or(())?, col)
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
        out.insert(order, (text(f, "key")?, label, value));
    }
    Ok(Record { id, code: text(schema, "code")?, title: text(schema, "title")?, bounds, fields: out.into_values().collect() })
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

// Editor metadata is local; ext 68 still carries only the existing form id
// and values. Replies are deliberately opt-in per schema rather than inferred
// from a human-readable label. This is not a new registry or wire field.
const MAX_AUTHORED_FIELD: usize = 4096;
const MAX_AUTHORED_ROWS: usize = 64;
const FORM_ID_ICS213: u64 = 1;
const FORM_SIGNATURES: &[&str] = &["approved_signature", "replied_signature"];
const ICS213_REQUIRED: &[&str] = &["to", "from", "subject", "date", "time", "message"];
const ICS213_REPLY: &[&str] = &["reply", "replied_name", "replied_position", "replied_datetime"];
const ICS213_REPLY_REQUIRED: &[&str] = &["reply", "replied_name"];

fn form_def(id: u64) -> Result<&'static Value> {
    rows(key(dictionary(4).ok_or(())?, "forms")?)?.iter().find(|f| get_id(f) == Some(id)).ok_or(())
}

fn reply_keys(id: u64) -> &'static [&'static str] {
    if id == FORM_ID_ICS213 { ICS213_REPLY } else { &[] }
}

fn allowed_editor_field(name: &str, id: u64, reply: bool) -> bool {
    !FORM_SIGNATURES.contains(&name) && (reply_keys(id).contains(&name) == reply)
}

fn field_description(desc: &'static Value, id: u64) -> Result<Value> {
    let name = text(desc, "key")?;
    let typ = text(desc, "type")?;
    let mut info = serde_json::json!({
        "key": name, "type": typ, "label": text(desc, "label")?,
        "long": desc.get("long").and_then(Value::as_bool).unwrap_or(false),
        "required": id == FORM_ID_ICS213 && (ICS213_REQUIRED.contains(&name) || ICS213_REPLY_REQUIRED.contains(&name)),
        "reply": reply_keys(id).contains(&name),
        "writable": !FORM_SIGNATURES.contains(&name),
    });
    let obj = info.as_object_mut().ok_or(())?;
    if let Some(enum_name) = typ.strip_prefix("enum:") {
        let (choices, col) = enum_rows(enum_name, dictionary(4).ok_or(())?)?;
        let options = choices.iter().enumerate().map(|(i, row)| {
            Ok(serde_json::json!({"id":i,"label":enum_label(row,col)?}))
        }).collect::<Result<Vec<_>>>()?;
        obj.insert("choices".into(), serde_json::json!(options));
    }
    if typ == "table" {
        let cols = rows(key(desc,"cols")?)?.iter().map(|d| field_description(d, 0)).collect::<Result<Vec<_>>>()?;
        obj.insert("cols".into(), serde_json::json!(cols));
    }
    Ok(info)
}

pub(crate) fn editor_schema() -> Result<Value> {
    let all = dictionary(4).ok_or(())?;
    let forms = rows(key(all,"forms")?)?.iter().map(|form| {
        let id = get_id(form).ok_or(())?;
        let fields = rows(key(form,"fields")?)?.iter().map(|f| field_description(f,id)).collect::<Result<Vec<_>>>()?;
        Ok(serde_json::json!({"id":id,"code":text(form,"code")?,"title":text(form,"title")?,
            "fields":fields,"hasReply":!reply_keys(id).is_empty()}))
    }).collect::<Result<Vec<_>>>()?;
    Ok(serde_json::json!({"forms":forms,"version":key(all,"version")?,
        "maxFieldBytes":MAX_AUTHORED_FIELD,"maxRows":MAX_AUTHORED_ROWS}))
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

fn parse_fixed(input: &str, places: u32, signed: bool) -> Option<i64> {
    let s = input.trim();
    let (negative, s) = match s.strip_prefix('-') {
        Some(p) if signed => (true, p),
        Some(_) => return None,
        None => (false, s.strip_prefix('+').unwrap_or(s)),
    };
    let (whole, frac) = s.split_once('.').unwrap_or((s, ""));
    let digits = u32::try_from(frac.len()).ok()?;
    if whole.is_empty() || digits > places || !whole.bytes().chain(frac.bytes()).all(|b| b.is_ascii_digit()) {
        return None;
    }
    let factor = 10_i64.checked_pow(places)?;
    let tail = if frac.is_empty() { 0 } else { frac.parse::<i64>().ok()? };
    let pad = 10_i64.checked_pow(places.checked_sub(digits)?)?;
    let value = whole.parse::<i64>().ok()?.checked_mul(factor)?.checked_add(tail.checked_mul(pad)?)?;
    if negative { value.checked_neg() } else { Some(value) }
}

fn field_string<'a>(v: &'a Value, name: &str) -> std::result::Result<&'a str, String> {
    let s = v.as_str().ok_or_else(|| format!("{name}: expected text"))?;
    if s.len() > MAX_AUTHORED_FIELD || s.chars().any(|ch| ch.is_control() && !matches!(ch, '\n' | '\t')) {
        return Err(format!("{name}: unsupported characters or field exceeds {MAX_AUTHORED_FIELD} bytes"));
    }
    if !fuel::charge(s.len().saturating_add(name.len())) { return Err(fuel::active_exhausted().into()); }
    Ok(s)
}

fn put_editor_value(w: &mut crate::encode::W, field: &'static Value, v: &Value) -> std::result::Result<(), String> {
    let label = text(field,"label").map_err(|()| "Form field label unavailable")?;
    let s = field_string(v,label)?;
    let typ = text(field,"type").map_err(|()| "Form field type unavailable")?;
    let invalid = || format!("{label}: enter a valid {typ} value");
    let num = match typ {
        "text" => { w.u(0); w.tstr(s); return Ok(()); }
        // The frozen format permits literal place names as a distinct form.
        // Never guess a compact index from a possibly ambiguous place code.
        "place" => { w.u(1); w.u(0); w.tstr(s); return Ok(()); }
        "date" => ics213_days(s).ok_or_else(invalid)?,
        "time" => ics213_time(s).ok_or_else(invalid)?,
        "datetime" => {
            let (date,time) = s.split_once('T').ok_or_else(invalid)?;
            let t = ics213_time(time).ok_or_else(invalid)?;
            ics213_days(date).and_then(|d| d.checked_mul(5760)).and_then(|m| m.checked_add(t)).ok_or_else(invalid)?
        }
        "int" => {
            if !s.bytes().all(|b| b.is_ascii_digit()) { return Err(invalid()); }
            s.parse::<u64>().map_err(|_| invalid())?
        }
        "freq" => {
            let f = parse_fixed(s,4,false).filter(|n| *n > 0).ok_or_else(invalid)?;
            u64::try_from(f).map_err(|_| invalid())?
        }
        "latlon" => {
            let (lat,lon) = s.split_once(',').ok_or_else(invalid)?;
            let y = parse_fixed(lat,5,true).filter(|p| (-9_000_000..=9_000_000).contains(p)).ok_or_else(invalid)?;
            let x = parse_fixed(lon,5,true).filter(|p| (-18_000_000..=18_000_000).contains(p)).ok_or_else(invalid)?;
            w.u(0);
            w.s(y); w.s(x);
            return Ok(());
        }
        v if v.starts_with("enum:") => {
            let i = s.parse::<u64>().map_err(|_| invalid())?;
            enum_value(v.strip_prefix("enum:").ok_or_else(invalid)?,i,dictionary(4).ok_or_else(invalid)?)
                .map_err(|()| invalid())?;
            i
        }
        _ => return Err("Unsupported form type".into()),
    };
    w.u(num.checked_mul(2).ok_or_else(invalid)?);
    Ok(())
}

fn put_editor_table(w: &mut crate::encode::W, field: &'static Value, v: &Value) -> std::result::Result<(),String> {
    let cols = field.get("cols").and_then(Value::as_array).ok_or("Missing form columns")?;
    if cols.is_empty() || cols.len() > 32 { return Err("Unsupported form table width".into()); }
    let rows = v.as_array().ok_or("Expected form table rows")?;
    if rows.is_empty() || rows.len() > MAX_AUTHORED_ROWS { return Err("Unsupported form row count".into()); }
    w.u(u64::try_from(rows.len()).map_err(|_| "Form row count overflow")?);
    for row in rows {
        if !fuel::charge(cols.len().saturating_mul(2)) { return Err(fuel::active_exhausted().into()); }
        let cells = row.as_object().ok_or("Each form row must be an object")?;
        let mut mask = 0u64;
        let mut found = 0usize;
        let mut encoded = crate::encode::W::new();
        for (i,col) in cols.iter().enumerate() {
            let name = text(col,"key").map_err(|()| "Missing form column key")?;
            if let Some(value) = cells.get(name) {
                found = found.saturating_add(1);
                if value.as_str() == Some("") { continue; }
                let bit = u32::try_from(i).map_err(|_| "Form column overflow")?;
                mask |= 1_u64.checked_shl(bit).ok_or("Form column overflow")?;
                put_editor_value(&mut encoded,col,value)?;
            }
        }
        if found != cells.len() || mask == 0 { return Err("Unknown column or empty form row".into()); }
        w.u(mask);
        w.raw(&encoded.b);
    }
    Ok(())
}

pub(crate) fn author_form(spec: &Value) -> std::result::Result<Vec<u8>, String> {
    use crate::encode::{encode_doc_in_scope, W};
    let _author = fuel::AuthorScope::enter();
    let id = spec.get("form").and_then(Value::as_u64).ok_or("Choose a form")?;
    let form = form_def(id).map_err(|()| "Form schema unavailable")?;
    let fields = rows(key(form,"fields").map_err(|()| "Missing form fields")?).map_err(|()| "Invalid form fields")?;
    let values = spec.get("fields").and_then(Value::as_object).ok_or("Missing form fields")?;
    let is_reply = spec.get("parent").is_some();
    if is_reply && reply_keys(id).is_empty() { return Err("This form has no reply workflow".into()); }
    if values.len() > fields.len() { return Err("Too many form fields".into()); }
    for (name,_) in values {
        if !allowed_editor_field(name,id,is_reply) || !fields.iter().any(|f| text(f,"key")==Ok(name.as_str())) {
            return Err(format!("Unsupported form field: {name}"));
        }
    }
    let required = if id != FORM_ID_ICS213 { &[] } else if is_reply { ICS213_REPLY_REQUIRED } else { ICS213_REQUIRED };
    for name in required {
        if values.get(*name).and_then(Value::as_str).is_none_or(|value| value.trim().is_empty()) {
            return Err(format!("Required form field is empty: {name}"));
        }
    }
    let omitted = |v: &Value| v.as_str()==Some("") || v.as_array().is_some_and(Vec::is_empty);
    let count = values.values().filter(|v| !omitted(v)).count();
    if count == 0 { return Err("Enter at least one form value".into()); }
    let mut w = W::new();
    w.u8(1); w.u8(3); // existing record version, box, dictionary version list
    for n in [12, 12, 396, 876, 1, 4, 1, id] { w.u(n); }
    w.u(u64::try_from(count).map_err(|_| "Field count overflow")?);
    for field in fields {
        let name = text(field,"key").map_err(|()| "Form field key unavailable")?;
        let Some(v) = values.get(name).filter(|v| !omitted(v)) else { continue };
        w.u(get_id(field).ok_or("Invalid field id")?);
        if text(field,"type")==Ok("table") { put_editor_table(&mut w, field,v)?; }
        else { put_editor_value(&mut w,field,v)?; }
    }
    if fuel::denied() { return Err(fuel::active_exhausted().into()); }
    let mut chunks = vec![
        serde_json::json!({"type":"H","w":420,"h":900,"bg":0xffffff,"ops":[]}),
        serde_json::json!({"type":"x","ext_id":68,"data":{"$hex":crate::read::hex_encode(&w.b)}}),
    ];
    if is_reply {
        let parent = spec.get("parent").and_then(Value::as_str).ok_or("Missing reply target")?;
        if parent.len() != 10 || !parent.starts_with("00") || !parent.bytes().all(|b| b.is_ascii_hexdigit()) {
            return Err("Invalid typed reply target".into());
        }
        chunks.push(serde_json::json!({"type":"p","data":{"$hex":parent}}));
    }
    encode_doc_in_scope(&serde_json::json!({"form":"file","version":1,"caps":0,"libset":0,"chunks":chunks}))
}

/// Return keyed values for a single intact, supported typed form.
pub(crate) fn inspect_form(bytes: &[u8], transfer_complete: bool) -> Result<Value> {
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
        let fields = rows(key(form_def(record.id)?,"fields")?)?;
        let mut values = serde_json::Map::new();
        for (name, _, field) in record.fields {
            let v = match field {
                Field::Text(value) => { charge(value.len())?; Value::String(value) }
                Field::Table(_, cells) => {
                    charge(fields.len())?;
                    let desc = fields.iter().find(|f| text(f,"key")==Ok(name)).ok_or(())?;
                    let cols = rows(key(desc,"cols")?)?;
                    let mut out = Vec::new();
                    for row in cells {
                        charge(cols.len())?;
                        let mut object = serde_json::Map::new();
                        for (col,val) in cols.iter().zip(row) {
                            if let Some(value) = val {
                                charge(value.len())?;
                                object.insert(text(col,"key")?.into(), Value::String(value));
                            }
                        }
                        out.push(Value::Object(object));
                    }
                    Value::Array(out)
                }
            };
            values.insert(name.into(), v);
        }
        found = Some((record.id, Value::Object(values)));
    }
    let (form, values) = found.ok_or(())?;
    let refs = receipt.to_json();
    if fuel::denied() { return Err(()); }
    let can_reply = !reply_keys(form).is_empty() && values.get("message").is_some();
    Ok(serde_json::json!({"form":form,"fields":values,"reply4":if can_reply { refs.get("reply4") } else { None },"references":refs.get("entries")}))
}
