//! Browser API over the SCRIBE core: decode, rasterise, encode, and small edits.
//! The Natural Earth pack is not inside this binary. Call [`set_basemap`] with the
//! `NEB1` bytes when a map asks for basemap 2.

use scribe_core::decode::{decode, Policy};
use scribe_core::encode::{chunk_account, encode_doc};
use scribe_core::starter;
use scribe_core::view::render_doc;
use serde_json::{json, Value};
use wasm_bindgen::prelude::*;

pub struct Rgba {
    pub width: u32,
    pub height: u32,
    pub pixels: Vec<u8>,
    pub notices: Vec<String>,
    pub credits: Vec<String>,
}

fn unpremultiply(px: &mut [u8]) {
    for p in px.chunks_exact_mut(4) {
        let a = p[3] as u32;
        if a == 0 {
            p[0] = 0;
            p[1] = 0;
            p[2] = 0;
        } else if a < 255 {
            p[0] = ((p[0] as u32 * 255 + a / 2) / a).min(255) as u8;
            p[1] = ((p[1] as u32 * 255 + a / 2) / a).min(255) as u8;
            p[2] = ((p[2] as u32 * 255 + a / 2) / a).min(255) as u8;
        }
    }
}

/// The core paints a basemap credit onto the picture. The native app shows that SVG.
/// This preview takes the credit off the raster and returns the wording for the page.
fn strip_attribution(svg: &str) -> (String, Vec<String>) {
    let mut credits = Vec::new();
    let mut out = String::with_capacity(svg.len());
    let mut i = 0;
    while i < svg.len() {
        let rest = &svg[i..];
        if rest.starts_with("<text ") {
            if let Some(rel) = rest.find("</text>") {
                let tag = &rest[..rel];
                if let Some(gt) = tag.find('>') {
                    let text = unescape(&tag[gt + 1..]);
                    if !text.is_empty() {
                        credits.push(text);
                    }
                }
                i += rel + "</text>".len();
                continue;
            }
        }
        if rest.starts_with("<path ") {
            if let Some(rel) = rest.find("/>") {
                let tag = &rest[..rel];
                // The credit plate is the only white fill at alpha 215 with no stroke.
                if tag.contains("fill=\"rgba(255,255,255,0.8431)\"") && tag.contains("stroke=\"none\"") {
                    i += rel + 2;
                    continue;
                }
            }
        }
        if let Some(rel) = rest[1..].find('<') {
            let n = rel + 1;
            out.push_str(&rest[..n]);
            i += n;
        } else {
            out.push_str(rest);
            break;
        }
    }
    (out, credits)
}

fn unescape(s: &str) -> String {
    s.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
}

fn document_credits(bytes: &[u8]) -> Vec<String> {
    let Ok(doc) = decode(bytes, Policy::BestEffort) else {
        return Vec::new();
    };
    let mut tile = false;
    let mut land = false;
    for chunk in doc.value["chunks"].as_array().into_iter().flatten() {
        for op in chunk["ops"].as_array().into_iter().flatten() {
            if op.get(0).and_then(|v| v.as_str()) != Some("MAPVIEW") {
                continue;
            }
            let bm = op.get(9).and_then(|v| v.as_u64()).unwrap_or(0) & 15;
            if bm == 1 {
                tile = true;
            } else if bm == 2 {
                land = true;
            }
        }
    }
    let mut out = Vec::new();
    if tile {
        out.push("Basemap: USGS The National Map, public domain".into());
    }
    if land {
        out.push("Natural Earth (public domain)".into());
    }
    out
}

fn credits_for(bytes: &[u8], from_svg: &[String]) -> Vec<String> {
    let mut out = document_credits(bytes);
    for line in from_svg {
        if !out.iter().any(|have| have == line) {
            out.push(line.clone());
        }
    }
    out
}

/// Rasterise a document to straight (unpremultiplied) RGBA.
/// Basemap credits are removed from the pixels and returned in `credits`.
pub fn render_rgba(bytes: &[u8]) -> Result<Rgba, String> {
    let view = render_doc(bytes, 0.0, 0);
    if view.width <= 0 || view.height <= 0 {
        return Err("empty picture".into());
    }
    if view.width > 4096 || view.height > 4096 {
        return Err(format!(
            "picture is {}×{}, over the 4096 preview limit",
            view.width, view.height
        ));
    }
    let (svg, from_svg) = strip_attribution(&view.svg);
    let credits = credits_for(bytes, &from_svg);
    let tree = resvg::usvg::Tree::from_str(&svg, &resvg::usvg::Options::default())
        .map_err(|e| format!("svg: {e}"))?;
    let size = tree.size();
    let width = size.width().ceil() as u32;
    let height = size.height().ceil() as u32;
    if width == 0 || height == 0 || width > 4096 || height > 4096 {
        return Err(format!("raster size {width}×{height}"));
    }
    let mut pixmap = resvg::tiny_skia::Pixmap::new(width, height).ok_or("pixmap")?;
    resvg::render(
        &tree,
        resvg::tiny_skia::Transform::default(),
        &mut pixmap.as_mut(),
    );
    let mut pixels = pixmap.take();
    unpremultiply(&mut pixels);
    Ok(Rgba {
        width,
        height,
        pixels,
        notices: view.notices,
        credits,
    })
}

/// SVG used for the preview raster: the core picture, without basemap credit paint.
pub fn render_svg(bytes: &[u8]) -> String {
    strip_attribution(&render_doc(bytes, 0.0, 0).svg).0
}

pub fn credits_json(bytes: &[u8]) -> String {
    let (_, from_svg) = strip_attribution(&render_doc(bytes, 0.0, 0).svg);
    serde_json::to_string(&credits_for(bytes, &from_svg)).unwrap_or_else(|_| "[]".into())
}

pub fn decode_doc(bytes: &[u8]) -> Result<String, String> {
    match decode(bytes, Policy::BestEffort) {
        Ok(doc) => Ok(doc.value.to_string()),
        Err(e) => Err(e.to_string()),
    }
}

pub fn inspect_json(bytes: &[u8]) -> String {
    let (warnings, undecodable, reject) = match decode(bytes, Policy::BestEffort) {
        Ok(doc) => (
            doc.value["warnings"].clone(),
            doc.value["undecodable"].clone(),
            doc.value["reject"].clone(),
        ),
        Err(e) => (json!([e.to_string()]), json!([]), json!(e.to_string())),
    };
    let chunks: Vec<Value> = chunk_account(bytes)
        .into_iter()
        .map(|(t, n)| json!({"type": t.to_string(), "bytes": n}))
        .collect();
    let accounted: u64 = chunks
        .iter()
        .map(|c| c["bytes"].as_u64().unwrap_or(0))
        .sum();
    json!({
        "bytes": bytes.len(),
        "header_bytes": (bytes.len() as u64).saturating_sub(accounted),
        "warnings": warnings,
        "undecodable": undecodable,
        "reject": reject,
        "chunks": chunks,
    })
    .to_string()
}

pub fn encode_json(doc_json: &str) -> Result<Vec<u8>, String> {
    let doc: Value = serde_json::from_str(doc_json).map_err(|e| e.to_string())?;
    encode_doc(&doc)
}

pub fn card_bytes(spec_json: &str) -> Result<Vec<u8>, String> {
    let spec: Value = serde_json::from_str(spec_json).map_err(|e| e.to_string())?;
    starter::card(&spec)
}

pub fn palette_json() -> String {
    starter::palette().to_string()
}

pub fn blank_doc(w: u32, h: u32) -> String {
    json!({
        "form": "file",
        "version": 1,
        "caps": 1,
        "libset": 1,
        "libs": [],
        "chunks": [
            {"type": "H", "w": w, "h": h, "bg": 0x00ffffff, "ops": [], "cmode": 0},
            {"type": "D", "pass": 0, "ops": [], "cmode": 0}
        ]
    })
    .to_string()
}

fn i_arg(args: &Value, key: &str) -> i64 {
    args.get(key)
        .and_then(|v| v.as_i64().or_else(|| v.as_f64().map(|f| f.round() as i64)))
        .unwrap_or(0)
}

/// Append one drawing operation to the last draw chunk.
/// `kind` is `line`, `rect`, `ellipse`, or `text`.
pub fn edit_doc(doc_json: &str, kind: &str, args_json: &str) -> Result<String, String> {
    let mut doc: Value = serde_json::from_str(doc_json).map_err(|e| e.to_string())?;
    let args: Value = serde_json::from_str(args_json).map_err(|e| e.to_string())?;
    let chunks = doc
        .get_mut("chunks")
        .and_then(|c| c.as_array_mut())
        .ok_or("document has no chunks")?;
    if !chunks
        .iter()
        .any(|c| c.get("type").and_then(|t| t.as_str()) == Some("D"))
    {
        chunks.push(json!({"type": "D", "pass": 0, "ops": [], "cmode": 0}));
    }
    let draw = chunks
        .iter_mut()
        .rev()
        .find(|c| c.get("type").and_then(|t| t.as_str()) == Some("D"))
        .unwrap();
    let ops = draw
        .get_mut("ops")
        .and_then(|o| o.as_array_mut())
        .ok_or("draw chunk has no ops")?;
    match kind {
        "line" => {
            let width = i_arg(&args, "width").max(1);
            let stroke = i_arg(&args, "stroke").clamp(0, 16);
            ops.push(json!(["STROKE", stroke]));
            ops.push(json!(["FILL", 0]));
            ops.push(json!(["WIDTH", width]));
            ops.push(json!(["MOVE", [i_arg(&args, "x1"), i_arg(&args, "y1")]]));
            ops.push(json!(["LINE", [i_arg(&args, "x2"), i_arg(&args, "y2")]]));
        }
        "rect" | "ellipse" => {
            let width = i_arg(&args, "width").max(1);
            let stroke = i_arg(&args, "stroke").clamp(0, 16);
            let fill = i_arg(&args, "fill").clamp(0, 16);
            ops.push(json!(["STROKE", stroke]));
            ops.push(json!(["FILL", fill]));
            ops.push(json!(["WIDTH", width]));
            let x = i_arg(&args, "x");
            let y = i_arg(&args, "y");
            let w = i_arg(&args, "w").max(1);
            let h = i_arg(&args, "h").max(1);
            if kind == "rect" {
                ops.push(json!(["RECT", [x, y], w, h]));
            } else {
                ops.push(json!([
                    "ELLIPSE",
                    [x + w / 2, y + h / 2],
                    (w / 2).max(1),
                    (h / 2).max(1)
                ]));
            }
        }
        "text" => {
            let text = args
                .get("text")
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .trim()
                .to_string();
            if text.is_empty() {
                return Err("text is empty".into());
            }
            if text.len() > 200 {
                return Err("text is longer than 200 bytes".into());
            }
            let size = i_arg(&args, "size").clamp(8, 96);
            let color = i_arg(&args, "color").clamp(1, 16);
            ops.push(json!(["TSIZE", size]));
            ops.push(json!(["TCOLOR", color]));
            ops.push(json!([
                "TEXT",
                [i_arg(&args, "x"), i_arg(&args, "y")],
                text
            ]));
        }
        other => return Err(format!("unknown edit {other}")),
    }
    let caps = doc.get("caps").and_then(|v| v.as_u64()).unwrap_or(1) | 1;
    doc["caps"] = json!(caps);
    Ok(doc.to_string())
}

pub fn install_basemap(bytes: &[u8]) -> Result<(), String> {
    scribe_core::nebase::set_basemap(bytes)
}

#[wasm_bindgen]
pub struct Frame {
    width: u32,
    height: u32,
    rgba: Vec<u8>,
    notices: String,
    credits: String,
}

#[wasm_bindgen]
impl Frame {
    #[wasm_bindgen(getter)]
    pub fn width(&self) -> u32 {
        self.width
    }
    #[wasm_bindgen(getter)]
    pub fn height(&self) -> u32 {
        self.height
    }
    #[wasm_bindgen(getter)]
    pub fn rgba(&self) -> Vec<u8> {
        self.rgba.clone()
    }
    #[wasm_bindgen(getter)]
    pub fn notices(&self) -> String {
        self.notices.clone()
    }
    #[wasm_bindgen(getter)]
    pub fn credits(&self) -> String {
        self.credits.clone()
    }
}

fn err(e: String) -> JsValue {
    JsValue::from_str(&e)
}

#[wasm_bindgen]
pub fn render(bytes: &[u8]) -> Result<Frame, JsValue> {
    let pic = render_rgba(bytes).map_err(err)?;
    let notices = serde_json::to_string(&pic.notices).unwrap_or_else(|_| "[]".into());
    let credits = serde_json::to_string(&pic.credits).unwrap_or_else(|_| "[]".into());
    Ok(Frame {
        width: pic.width,
        height: pic.height,
        rgba: pic.pixels,
        notices,
        credits,
    })
}

#[wasm_bindgen]
pub fn svg(bytes: &[u8]) -> String {
    render_svg(bytes)
}

#[wasm_bindgen]
pub fn decode_json(bytes: &[u8]) -> Result<String, JsValue> {
    decode_doc(bytes).map_err(err)
}

#[wasm_bindgen]
pub fn inspect(bytes: &[u8]) -> String {
    inspect_json(bytes)
}

#[wasm_bindgen]
pub fn encode(doc_json: &str) -> Result<Vec<u8>, JsValue> {
    encode_json(doc_json).map_err(err)
}

#[wasm_bindgen]
pub fn starter_card(spec_json: &str) -> Result<Vec<u8>, JsValue> {
    card_bytes(spec_json).map_err(err)
}

#[wasm_bindgen]
pub fn starter_palette() -> String {
    palette_json()
}

#[wasm_bindgen]
pub fn blank(w: u32, h: u32) -> String {
    blank_doc(w, h)
}

#[wasm_bindgen]
pub fn edit(doc_json: &str, kind: &str, args_json: &str) -> Result<String, JsValue> {
    edit_doc(doc_json, kind, args_json).map_err(err)
}

#[wasm_bindgen]
pub fn set_basemap(bytes: &[u8]) -> Result<(), JsValue> {
    install_basemap(bytes).map_err(err)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn read_sample(rel: &str) -> Vec<u8> {
        let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../..")
            .join(rel);
        std::fs::read(&path).unwrap_or_else(|e| panic!("{}: {e}", path.display()))
    }

    #[test]
    fn qsl_raster_has_ink() {
        let bytes = read_sample("scribe/samples/qsl.sbrd");
        let pic = render_rgba(&bytes).unwrap();
        assert!(pic.width >= 100 && pic.height >= 100);
        assert_eq!(
            pic.pixels.len(),
            pic.width as usize * pic.height as usize * 4
        );
        let ink = pic
            .pixels
            .chunks(4)
            .filter(|p| p[3] > 0 && (p[0] < 250 || p[1] < 250 || p[2] < 250))
            .count();
        assert!(ink > 500, "ink pixels {ink}");
        assert!(render_svg(&bytes).contains("<svg"));
    }

    #[test]
    fn text_edit_round_trips() {
        let bytes = read_sample("scribe/samples/diagram.sbrd");
        let doc = decode_doc(&bytes).unwrap();
        let edited = edit_doc(
            &doc,
            "text",
            r#"{"x":24,"y":36,"text":"ALPHA","size":18,"color":5}"#,
        )
        .unwrap();
        let out = encode_json(&edited).unwrap();
        assert!(out.starts_with(b"\x89SCRB"));
        let pic = render_rgba(&out).unwrap();
        assert!(pic.width > 0);
        let info: Value = serde_json::from_str(&inspect_json(&out)).unwrap();
        assert!(info["bytes"].as_u64().unwrap() as usize == out.len());
        assert!(info["chunks"].as_array().unwrap().len() >= 1);
    }

    #[test]
    fn starter_card_draws() {
        let spec = r#"{"template":1,"theme":2,"by_ref":false,"slots":{"call":"K4MBD","name":"Matthew","grid":"EM86pe","their_call":"W1AW"}}"#;
        let bytes = card_bytes(spec).unwrap();
        let pic = render_rgba(&bytes).unwrap();
        assert!(pic.width >= 320, "{}", pic.width);
        let palette: Value = serde_json::from_str(&palette_json()).unwrap();
        assert!(palette["templates"].as_array().unwrap().len() >= 20);
        assert!(palette["themes"].as_array().unwrap().len() >= 10);
        assert_eq!(palette["ext_id"], 67);
    }

    #[test]
    fn line_on_a_blank_card() {
        let doc = blank_doc(320, 200);
        let doc = edit_doc(
            &doc,
            "line",
            r#"{"x1":10,"y1":10,"x2":200,"y2":80,"stroke":5,"width":3}"#,
        )
        .unwrap();
        let doc = edit_doc(
            &doc,
            "rect",
            r#"{"x":40,"y":40,"w":80,"h":50,"fill":7,"stroke":1,"width":2}"#,
        )
        .unwrap();
        let bytes = encode_json(&doc).unwrap();
        let pic = render_rgba(&bytes).unwrap();
        assert_eq!((pic.width, pic.height), (320, 200));
        let red = pic
            .pixels
            .chunks(4)
            .any(|p| p[0] > 200 && p[1] < 40 && p[2] < 40);
        assert!(red, "the red stroke should be visible");
    }

    #[test]
    fn basemap_credit_is_not_in_the_preview_picture() {
        let bytes = read_sample("scribe/samples/p2/map_overlay.sbrd");
        let core = scribe_core::view::render_doc(&bytes, 0.0, 0);
        assert!(
            core.svg.contains("<text"),
            "the native renderer still paints the credit into its SVG"
        );
        assert!(core.svg.contains("Basemap: USGS The National Map, public domain"));
        let web = render_svg(&bytes);
        assert!(!web.contains("<text"), "{web}");
        assert!(!web.contains("rgba(255,255,255,0.8431)"));
        assert!(web.contains("<svg"));
        let credits: Vec<String> = serde_json::from_str(&credits_json(&bytes)).unwrap();
        assert_eq!(credits, vec!["Basemap: USGS The National Map, public domain".to_string()]);
        let pic = render_rgba(&bytes).unwrap();
        assert_eq!(pic.credits, credits);
        let qsl = credits_json(&read_sample("scribe/samples/qsl.sbrd"));
        assert_eq!(qsl, "[]");
        let ham = credits_json(&read_sample("scribe/samples/p3/ham.sbrd"));
        assert!(ham.contains("Natural Earth"), "{ham}");
        assert!(!render_svg(&read_sample("scribe/samples/p3/ham.sbrd")).contains("Natural Earth"));
        let card = card_bytes(
            r#"{"template":1,"theme":1,"by_ref":false,"slots":{"call":"K4MBD"}}"#,
        )
        .unwrap();
        let as_text = String::from_utf8_lossy(&card);
        assert!(!as_text.contains("USGS"));
        assert!(!as_text.contains("Natural Earth"));
    }
}
