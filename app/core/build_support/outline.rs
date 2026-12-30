#[cfg(feature = "bundled-outline-fonts")]
use flate2::{write::DeflateEncoder, Compression};
use serde_json::Value;
#[cfg(feature = "bundled-outline-fonts")]
use sha2::{Digest, Sha256};
use std::{collections::BTreeMap, fs, path::Path};
#[cfg(feature = "bundled-outline-fonts")]
use std::{io::Write, path::PathBuf};

#[cfg(feature = "bundled-outline-fonts")]
const STUDIO_IDS: &[u64] = &[
    28, 29, 36, 37, 64, 65, 66, 76, 77, 80, 96, 97, 104, 105, 176, 177, 188, 189,
];

fn json(path: &Path) -> Value {
    println!("cargo:rerun-if-changed={}", path.display());
    serde_json::from_slice(&fs::read(path).unwrap()).unwrap()
}

pub fn generate(out: &Path) {
    let packs = Path::new("../../scribe/fonts/outline-packs");
    let catalog = json(&packs.join("catalog.json"));
    // Lite needs the same fallback for every allocated style, including aliases.
    let mut fallbacks = BTreeMap::new();
    for family in catalog.get("families").unwrap().as_array().unwrap() {
        for (style, id) in family["ids"].as_object().unwrap() {
            fallbacks.insert(
                id.as_u64().unwrap(),
                family["hershey_fallback"]
                    .get(style)
                    .unwrap()
                    .as_u64()
                    .unwrap(),
            );
        }
    }
    let last = *fallbacks.keys().last().unwrap();
    let fallback: Vec<_> = (20..=last)
        .map(|id| fallbacks.get(&id).copied().unwrap_or(0))
        .collect();
    let mut table = format!("const FALLBACK: &[u8] = &{fallback:?};\n");
    #[cfg(feature = "bundled-outline-fonts")]
    let (blobs, entries, metadata) = studio_tables(packs, &catalog, out);
    #[cfg(not(feature = "bundled-outline-fonts"))]
    let (blobs, entries, metadata) = (
        Vec::<String>::new(),
        Vec::<String>::new(),
        Vec::<String>::new(),
    );
    table.push_str(&format!(
        "const BLOBS: &[&[u8]] = &[{}];\n",
        blobs.join(",")
    ));
    table.push_str(&format!(
        "const METADATA: &[&[GlyphMeta]] = &[{}];\n",
        metadata.join(",")
    ));
    table.push_str(&format!(
        "const FACES: &[(usize, usize, u16)] = &[{}];\n",
        entries.join(",")
    ));
    fs::write(out.join("outline_fonts.rs"), table).unwrap();
}

#[cfg(feature = "bundled-outline-fonts")]
fn studio_tables(
    packs: &Path,
    catalog: &Value,
    out: &Path,
) -> (Vec<String>, Vec<String>, Vec<String>) {
    let mut blobs = Vec::new();
    let mut metadata = Vec::new();
    let mut entries = Vec::new();
    let mut faces = BTreeMap::new();
    let mut aliases = BTreeMap::new();
    for group in catalog.get("style_groups").unwrap().as_array().unwrap() {
        let dir = packs.join(group["dir"].as_str().unwrap());
        let manifest = json(&dir.join("manifest.json"));
        for rec in manifest.get("faces").unwrap().as_array().unwrap() {
            let path = dir.join(rec["file"].as_str().unwrap());
            faces.insert(rec["id"].as_u64().unwrap(), (path, rec.clone()));
        }
        for (alias, id) in manifest.get("aliases").unwrap().as_object().unwrap() {
            aliases.insert(alias.parse::<u64>().unwrap(), id.as_u64().unwrap());
        }
    }
    let mut indices = BTreeMap::<PathBuf, usize>::new();
    for id in STUDIO_IDS {
        let (path, rec) = faces
            .get(aliases.get(id).unwrap_or(id))
            .expect("Art Studio face");
        let index = indices.entry(path.clone()).or_insert_with(|| {
            println!("cargo:rerun-if-changed={}", path.display());
            let raw = fs::read(path).unwrap();
            assert_eq!(
                format!("{:x}", Sha256::digest(&raw)),
                rec["sha256"].as_str().unwrap(),
                "outline font SHA-256 mismatch for {}",
                path.display()
            );
            metadata.push(glyph_metadata(&raw));
            let index = blobs.len();
            let name = format!("outline-{index}.deflate");
            let mut encoder = DeflateEncoder::new(
                fs::File::create(out.join(&name)).unwrap(),
                Compression::best(),
            );
            encoder.write_all(&raw).unwrap();
            encoder.finish().unwrap();
            blobs.push(format!(
                "include_bytes!(concat!(env!(\"OUT_DIR\"), \"/{name}\"))"
            ));
            index
        });
        let cap = rec["cap_height"].as_u64().unwrap_or_default();
        entries.push(format!("({id}, {index}, {cap})"));
    }
    (blobs, entries, metadata)
}

// ttf-parser exposes segments, but not which quadratic endpoints are implied.
// Record the reference pen's contour start and an expansion cost before shipping.
#[cfg(feature = "bundled-outline-fonts")]
fn glyph_metadata(bytes: &[u8]) -> String {
    use read_fonts::{
        tables::{
            glyf::{Glyf, Glyph},
            loca::Loca,
        },
        types::GlyphId,
        FontRef, TableProvider,
    };

    fn visit(loca: &Loca, glyf: &Glyf, id: GlyphId, depth: usize, turns: &mut Vec<u16>) -> usize {
        assert!(depth < 32, "unexpected composite glyph depth");
        match loca.get(id, glyf).expect("pinned glyph").into_glyph() {
            None => 0,
            Some(Glyph::Composite(g)) => g
                .components()
                .map(|c| visit(loca, glyf, c.glyph, depth.saturating_add(1), turns))
                .sum(),
            Some(Glyph::Simple(g)) => {
                let points: Vec<_> = g.points().collect();
                let mut start = 0;
                for end in g.end_pts_of_contours() {
                    let next = usize::from(end.get()).saturating_add(1);
                    let contour = points.get(start..next).expect("pinned contour");
                    let first = contour
                        .iter()
                        .position(|p| p.on_curve)
                        .unwrap_or(contour.len());
                    turns.push(u16::try_from(first.saturating_sub(1)).unwrap());
                    start = next;
                }
                // A quadratic point can produce both a control and an implied endpoint.
                points
                    .len()
                    .saturating_mul(2)
                    .saturating_add(g.end_pts_of_contours().len())
            }
        }
    }

    let font = FontRef::new(bytes).unwrap();
    let loca = font.loca(None).unwrap();
    let glyf = font.glyf().unwrap();
    let mut records = Vec::new();
    for id in 0..font.maxp().unwrap().num_glyphs() {
        let mut turns = Vec::new();
        let cost = visit(&loca, &glyf, GlyphId::from(id), 0, &mut turns);
        while turns.last() == Some(&0) {
            turns.pop();
        }
        records.push(format!("GlyphMeta {{ points: {cost}, turns: &{turns:?} }}"));
    }
    format!("&[{}]", records.join(","))
}
