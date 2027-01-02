//! Browser API over the SCRIBE core: decode, rasterise, encode, and small edits.
//! The interactive preview includes the pinned Natural Earth basemap.

use scribe_core::decode::{decode, Policy};
use scribe_core::encode::{chunk_account, encode_doc};
use scribe_core::starter;
use scribe_core::view::{render_doc, render_with_opts, RenderOpts};
use scribe_core::{with_authoring_json, MAX_INPUT_BYTES};
use serde_json::{json, Value};
use wasm_bindgen::prelude::*;

/// Fallback for undated magnetic map annotations, in days since 2025-01-01.
#[wasm_bindgen]
pub fn set_preview_day(days: i32) {
    scribe_core::maps::set_preview_day(days);
}

/// Section 17 screen symbol, returned as a row-major square (1 = dark).
#[wasm_bindgen]
pub fn qr_modules(bytes: &[u8]) -> Result<Vec<u8>, String> {
    use qrcode::{bits::Bits, types::Mode, Color, EcLevel, QrCode, Version};
    for number in 1..=40 {
        let version = Version::Normal(number);
        let mut bits = Bits::new(version);
        let header = 4 + Mode::Byte.length_bits_count(version);
        let capacity = bits.max_len(EcLevel::L).map_err(|e| e.to_string())?;
        if bytes.len() > (capacity - header) / 8 {
            continue;
        }
        bits.push_byte_data(bytes).map_err(|e| e.to_string())?;
        bits.push_terminator(EcLevel::L).map_err(|e| e.to_string())?;
        let code = QrCode::with_bits(bits, EcLevel::L).map_err(|e| e.to_string())?;
        return Ok(code.into_colors().into_iter().map(|c| u8::from(c == Color::Dark)).collect());
    }
    Err("Too large for one QR code".into())
}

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

/// Rasterise with the core's default options: the credit plate is not painted.
/// `Rendered.credits` still lists the basemap lines for the About page.
pub fn render_rgba(bytes: &[u8]) -> Result<Rgba, String> {
    render_choice(bytes, RenderOpts::default())
}

fn render_choice(bytes: &[u8], opts: RenderOpts) -> Result<Rgba, String> {
    scribe_core::read::with_receive_scope(|| render_choice_scoped(bytes, opts))
}

fn render_choice_scoped(bytes: &[u8], opts: RenderOpts) -> Result<Rgba, String> {
    use scribe_core::read::admit_receive_work;
    let view = render_with_opts(bytes, &[], 0.0, 0, opts);
    if view.width <= 0 || view.height <= 0 {
        return Err("empty picture".into());
    }
    if view.width > 4096 || view.height > 4096 {
        return Err(format!(
            "picture is {}×{}, over the 4096 preview limit",
            view.width, view.height
        ));
    }
    if view.svg.len() > 8 * MAX_INPUT_BYTES || !admit_receive_work(view.svg.len()) {
        return Err("SVG output exceeds the receive work limit".into());
    }
    let tree = resvg::usvg::Tree::from_str(&view.svg, &resvg::usvg::Options::default())
        .map_err(|e| format!("svg: {e}"))?;
    let size = tree.size();
    let width = size.width().ceil() as u32;
    let height = size.height().ceil() as u32;
    if width == 0 || height == 0 || width > 4096 || height > 4096 {
        return Err(format!("raster size {width}×{height}"));
    }
    let pixels = usize::try_from(width).ok().zip(usize::try_from(height).ok())
        .and_then(|(w, h)| w.checked_mul(h)).ok_or("invalid raster area")?;
    if !admit_receive_work(pixels) {
        return Err("preview raster exceeds the receive work limit".into());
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
        credits: view.credits,
    })
}

/// Unmodified core SVG. Credits are listed, not painted, unless `attributions` is set.
pub fn render_svg(bytes: &[u8]) -> String {
    render_doc(bytes, 0.0, 0).svg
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
    with_authoring_json([doc_json], |[doc]| encode_doc(&doc))
}

pub fn card_bytes(spec_json: &str) -> Result<Vec<u8>, String> {
    with_authoring_json([spec_json], |[spec]| starter::card(&spec))
}

pub fn palette_json() -> String {
    starter::palette().to_string()
}

pub fn blank_doc(w: u32, h: u32) -> String {
    json!({
        "form": "file",
        "grammar": 2,
        "version": 2,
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
    if kind.len() > 7 { return Err("unknown edit".into()); }
    with_authoring_json([doc_json, args_json], |[doc, args]| edit_value(doc, kind, args))
}

fn edit_value(mut doc: Value, kind: &str, args: Value) -> Result<String, String> {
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
                    [x.checked_add(w / 2).ok_or("x coordinate exceeds range")?, y.checked_add(h / 2).ok_or("y coordinate exceeds range")?],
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
    /// Basemap credit lines for the About page. They are not in the pixels.
    #[wasm_bindgen(getter)]
    pub fn credits(&self) -> String {
        self.credits.clone()
    }
}

fn err(e: String) -> JsValue {
    JsValue::from_str(&e)
}

fn frame_of(pic: Rgba) -> Frame {
    let notices = serde_json::to_string(&pic.notices).unwrap_or_else(|_| "[]".into());
    let credits = serde_json::to_string(&pic.credits).unwrap_or_else(|_| "[]".into());
    Frame { width: pic.width, height: pic.height, rgba: pic.pixels, notices, credits }
}

fn check_hex_size(hex: &str) -> Result<(), String> {
    if hex.len() > MAX_INPUT_BYTES.saturating_mul(2) {
        Err("hex payload exceeds SCRIBE input limit".into())
    } else {
        Ok(())
    }
}

#[wasm_bindgen]
pub fn schematic_info(hex: &str) -> Result<String, JsValue> {
    check_hex_size(hex).map_err(err)?;
    scribe_core::schem::inspect(hex).map(|v| v.to_string()).map_err(err)
}

#[wasm_bindgen]
pub fn schematic_new(x: i32, y: i32, step: u32, iec: bool) -> Result<String, JsValue> {
    scribe_core::schem::editor::empty([x,y],step,iec).map_err(err)
}

#[wasm_bindgen]
pub fn schematic_change(hex: &str, change: &str) -> Result<String, JsValue> {
    check_hex_size(hex).map_err(err)?;
    with_authoring_json([change], |[change]| scribe_core::schem::editor::change(hex, &change)).map_err(err)
}

#[wasm_bindgen]
pub fn schematic_palette() -> String {
    scribe_core::schem::editor::palette().to_string()
}

#[wasm_bindgen]
pub fn command_sizes(ops_json: &str) -> Result<Vec<u32>, JsValue> {
    with_authoring_json([ops_json], |[ops]| scribe_core::encode::command_sizes(&ops)).map_err(err)
}

#[wasm_bindgen]
pub fn render(bytes: &[u8]) -> Result<Frame, JsValue> {
    render_rgba(bytes).map(frame_of).map_err(err)
}

/// Same picture as [`render`]. Parity calls this name so it cannot drift onto a filtered path.
#[wasm_bindgen]
pub fn render_full(bytes: &[u8]) -> Result<Frame, JsValue> {
    render(bytes)
}

fn view_json(bytes: &[u8], t_sec: f64, page: u32, opts: RenderOpts) -> String {
    let view = render_with_opts(bytes, &[], t_sec, page, opts);
    json!({
        "svg": view.svg,
        "width": view.width,
        "height": view.height,
        "notices": view.notices,
        "extra_fields": view.extra_fields,
        "audio": view.audio,
        "timeline": view.timeline,
        "pages": view.pages,
        "links": view.links,
        "components": view.components,
        "projections": view.projections,
        "tiles": view.tiles,
        "spice": view.spice,
        "verified": view.verified,
        "signature": view.signature,
        "credits": view.credits,
    })
    .to_string()
}

/// What a receiver draws from the encoded file at `t_sec` seconds.
/// Credits are listed, not painted. The SVG is the same one the desktop viewer shows.
#[wasm_bindgen]
pub fn receiver(bytes: &[u8], t_sec: f64) -> String {
    view_json(bytes, t_sec, 0, RenderOpts::default())
}

/// The current frame, including a local orbit. `hide_badge` leaves the signature mark out.
#[wasm_bindgen]
pub fn receiver_export(
    bytes: &[u8],
    t_sec: f64,
    hide_badge: bool,
    yaw_add: f64,
    pitch_add: f64,
    distance_mul: f64,
    page: Option<u32>,
) -> String {
    view_json(
        bytes,
        t_sec,
        page.unwrap_or(0),
        RenderOpts {
            hide_badge,
            yaw_add,
            pitch_add,
            distance_mul,
            ..RenderOpts::default()
        },
    )
}

/// Same picture as [`receiver`], plus a local 3D orbit that is not stored in the file.
#[wasm_bindgen]
pub fn receiver_view(bytes: &[u8], t_sec: f64, yaw_add: f64, pitch_add: f64, distance_mul: f64, page: Option<u32>, field_titles: Option<bool>) -> String {
    view_json(
        bytes,
        t_sec,
        page.unwrap_or(0),
        RenderOpts { local_maps: true, yaw_add, pitch_add, distance_mul, field_titles: field_titles.unwrap_or(false), ..RenderOpts::default() },
    )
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
pub fn reply_info(bytes: &[u8], transport_sender: Option<String>) -> String {
    scribe_core::refs::reply_info_with_transport(bytes, transport_sender.as_deref()).to_string()
}

#[wasm_bindgen]
pub fn encode(doc_json: &str) -> Result<Vec<u8>, JsValue> {
    encode_json(doc_json).map_err(err)
}

#[wasm_bindgen]
pub fn encode_for_air(doc_json: &str) -> Result<Vec<u8>, JsValue> {
    with_authoring_json([doc_json], |[doc]| scribe_core::encode_for_air(&doc)).map_err(err)
}

#[wasm_bindgen]
pub fn starter_card(spec_json: &str) -> Result<Vec<u8>, JsValue> {
    card_bytes(spec_json).map_err(err)
}

#[wasm_bindgen]
pub fn unbind_station(raw: &[u8]) -> Result<Vec<u8>, JsValue> {
    starter::unbind_station(raw).map_err(|e| err(e.to_string()))
}

#[wasm_bindgen]
pub fn starter_read(payload: &str) -> Result<String, JsValue> {
    check_hex_size(payload).map_err(err)?;
    starter::read_card(payload).map(|spec| spec.to_string()).map_err(err)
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

/// Incremental GIF export keeps only the current RGBA frame and the compressed output.
#[wasm_bindgen]
pub struct GifWriter {
    encoder: gif::Encoder<Vec<u8>>,
    width: u16,
    height: u16,
}

#[wasm_bindgen]
impl GifWriter {
    #[wasm_bindgen(constructor)]
    pub fn new(width: u16, height: u16, looping: bool) -> Result<GifWriter, JsValue> {
        if width == 0 || height == 0 || width > 4096 || height > 4096 {
            return Err(err("GIF dimensions exceed the preview limit".into()));
        }
        let mut encoder = gif::Encoder::new(Vec::new(), width, height, &[])
            .map_err(|e| err(e.to_string()))?;
        if looping {
            encoder.set_repeat(gif::Repeat::Infinite).map_err(|e| err(e.to_string()))?;
        }
        Ok(Self { encoder, width, height })
    }

    pub fn append(&mut self, mut rgba: Vec<u8>, delay_cs: u16) -> Result<(), JsValue> {
        if rgba.len() != usize::from(self.width) * usize::from(self.height) * 4 {
            return Err(err("GIF frame size changed".into()));
        }
        if self.encoder.get_ref().len() > 64 * 1024 * 1024 {
            return Err(err("GIF exceeds the 64 MiB export limit".into()));
        }
        let mut frame = gif::Frame::from_rgba_speed(self.width, self.height, &mut rgba, 10);
        frame.delay = delay_cs.max(1);
        self.encoder.write_frame(&frame).map_err(|e| err(e.to_string()))
    }

    pub fn finish(self) -> Result<Vec<u8>, JsValue> {
        self.encoder.into_inner().map_err(|e| err(e.to_string()))
    }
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
        for by_ref in [false, true] {
            let spec = json!({
                "template": 1, "theme": 2, "by_ref": by_ref,
                "slots": {"call": "K2XYZ", "name": "Cameron", "grid": "FN31pr", "their_call": "W1AW"}
            });
            let bytes = card_bytes(&spec.to_string()).unwrap();
            assert_eq!(&bytes[..8], b"\x89SCRB\r\n\x1a");
            assert_eq!(bytes[8] & 7, 2);
            let pic = render_rgba(&bytes).unwrap();
            assert!(pic.width >= 320, "{}", pic.width);
        }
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

    /// Drops elements tagged `scribe-attribution`, and clip paths referenced only by those elements.
    /// Attribution and ordinary drawing can share a map clip. Remove only
    /// attribution-only definitions, including newly orphaned clip ancestors.
    fn strip_attribution(svg: &str) -> String {
        let class = format!("class=\"{}\"", scribe_core::ATTRIBUTION_CLASS);
        let mut drop_clips = Vec::new();
        let mut rest = svg;
        while let Some(i) = rest.find(&class) {
            let start = rest[..i].rfind('<').unwrap_or(0);
            let tag = &rest[start..i];
            if let Some(id) = attr_url(tag, "clip-path") {
                drop_clips.push(id);
            }
            rest = &rest[i + class.len()..];
        }
        let mut more = drop_clips.clone();
        while let Some(id) = more.pop() {
            let marker = format!("<clipPath id=\"{id}\"");
            if let Some(i) = svg.find(&marker) {
                let end = svg[i..].find("</clipPath>").map(|n| i + n).unwrap_or(svg.len());
                if let Some(parent) = attr_url(&svg[i..end], "clip-path") {
                    if !drop_clips.contains(&parent) {
                        drop_clips.push(parent.clone());
                        more.push(parent);
                    }
                }
            }
        }
        let mut out = svg.to_string();
        loop {
            let Some(i) = out.find(&class) else { break };
            let start = out[..i].rfind('<').unwrap_or(0);
            let end = if out[start..].starts_with("<path ") {
                out[start..].find("/>").map(|n| start + n + 2).unwrap_or(out.len())
            } else {
                out[start..].find("</text>").map(|n| start + n + "</text>".len()).unwrap_or(out.len())
            };
            out.replace_range(start..end, "");
        }
        loop {
            let mut removed = false;
            for id in &drop_clips {
                let usage = format!("clip-path=\"url(#{id})\"");
                if out.contains(&usage) { continue; }
                let marker = format!("<clipPath id=\"{id}\"");
                let Some(i) = out.find(&marker) else { continue };
                let Some(end) = out[i..].find("</clipPath>") else { continue };
                out.replace_range(i..i + end + "</clipPath>".len(), "");
                removed = true;
            }
            if !removed { break; }
        }
        out
    }

    fn attr_url(tag: &str, name: &str) -> Option<String> {
        let key = format!("{name}=\"url(#");
        let i = tag.find(&key)?;
        let rest = &tag[i + key.len()..];
        let end = rest.find(')')?;
        Some(rest[..end].to_string())
    }

    fn tagged(svg: &str, start: &str, end: &str) -> Vec<String> {
        let mut out = Vec::new();
        let mut rest = svg;
        while let Some(i) = rest.find(start) {
            rest = &rest[i..];
            let stop = rest.find(end).unwrap_or(rest.len());
            out.push(rest[..stop + end.len()].to_string());
            rest = &rest[stop + end.len()..];
        }
        out
    }

    #[test]
    fn attribution_removal_preserves_shared_clip_definitions() {
        let class = scribe_core::ATTRIBUTION_CLASS;
        let svg = format!(concat!(
            r##"<svg><defs><clipPath id="shared"><path d="M0 0"/></clipPath>"##,
            r##"<clipPath id="private"><g clip-path="url(#shared)"><path d="M1 1"/></g></clipPath></defs>"##,
            r##"<path clip-path="url(#shared)" d="M2 2"/><path clip-path="url(#private)" class="{}" d="M3 3"/></svg>"##,
        ), class);
        let kept = strip_attribution(&svg);
        assert!(kept.contains("id=\"shared\""));
        assert!(kept.contains("d=\"M2 2\""));
        assert!(!kept.contains("id=\"private\""));
        assert!(!kept.contains(class));
    }

    #[test]
    fn attribution_flag_adds_only_marked_credits() {
        let bytes = read_sample("scribe/samples/p2/map_overlay.sbrd");
        let plain = scribe_core::render_doc(&bytes, 0.0, 0);
        let painted = scribe_core::render_with_opts(
            &bytes,
            &[],
            0.0,
            0,
            scribe_core::RenderOpts { attributions: true, ..scribe_core::RenderOpts::default() },
        );
        assert!(!plain.credits.is_empty());
        assert_eq!(painted.credits, plain.credits);
        assert!(!plain.svg.contains(scribe_core::ATTRIBUTION_CLASS));
        let class = format!("class=\"{}\"", scribe_core::ATTRIBUTION_CLASS);
        let kept = strip_attribution(&painted.svg);
        assert!(painted.svg.contains(&class));
        assert!(!kept.contains(&class));
        assert_eq!(tagged(&kept, "<path ", "/>"), tagged(&plain.svg, "<path ", "/>"));
        assert_eq!(tagged(&kept, "<text ", "</text>"), tagged(&plain.svg, "<text ", "</text>"));
        assert_ne!(kept, painted.svg, "the flag should have painted a credit plate");
        let bad = b"\x89SCRB\r\n\x00not-a-body";
        let err_plain = scribe_core::render_doc(bad, 0.0, 0);
        let err_painted = scribe_core::render_with_opts(bad, &[], 0.0, 0, scribe_core::RenderOpts { attributions: true, ..scribe_core::RenderOpts::default() });
        assert_eq!(err_plain.svg, err_painted.svg);
        assert!(err_plain.svg.contains("<text"));
        assert!(!err_plain.svg.contains(scribe_core::ATTRIBUTION_CLASS));
        let card = card_bytes(r#"{"template":1,"theme":1,"by_ref":false,"slots":{"call":"N0SIM"}}"#).unwrap();
        let as_text = String::from_utf8_lossy(&card);
        assert!(!as_text.contains("USGS"));
        assert!(!as_text.contains("Natural Earth"));
    }
}


#[wasm_bindgen]
pub fn edit_frame(frame: &[u8], chunk: &str) -> Result<Vec<u8>, JsValue> {
    scribe_core::encode::edit_frame(frame,chunk).map_err(err)
}

#[wasm_bindgen]
pub fn edit_admitted(bytes: &[u8]) -> bool {
    scribe_core::decode::editable_receipt(bytes)
}

#[wasm_bindgen]
pub fn form_info(bytes: &[u8]) -> String {
    scribe_core::form_editor_info(bytes).to_string()
}

#[wasm_bindgen]
pub fn encode_custom_form(form: &str, with_schema_hash: bool) -> Result<Vec<u8>, JsValue> {
    scribe_core::with_authoring_json([form], |[form]| {
        scribe_core::encode_custom_form(&form, with_schema_hash)
    }).map_err(err)
}

#[wasm_bindgen]
pub fn set_trusted_keys(json: &str) {
    scribe_core::sig::set_trusted_keys(json);
}
