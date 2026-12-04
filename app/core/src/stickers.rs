//! Library 11. The packed source artwork is compiled by tools/build_sticker_library.py.
use crate::geom::{mul, Pt};
use crate::view::Interp;
use flate2::read::ZlibDecoder;
use serde_json::Value;
use std::{io::Read, sync::OnceLock};

fn table() -> &'static Value {
    static TABLE: OnceLock<Value> = OnceLock::new();
    TABLE.get_or_init(|| {
        let mut bytes = Vec::new();
        ZlibDecoder::new(&include_bytes!("../../../spec/parametric/sticker-ops-v1.zlib")[..])
            .read_to_end(&mut bytes)
            .unwrap();
        serde_json::from_slice(&bytes).unwrap()
    })
}

impl Interp {
    pub(crate) fn sticker(&mut self, sid: u64, p: Pt, sc: f64) -> bool {
        if !(1024..2048).contains(&sid) {
            return false;
        }
        let tint = sid >= 1536;
        let id = if tint { sid - 512 } else { sid };
        let t = table();
        let (base, tone) = if (1280..1370).contains(&id) {
            let idx = (id - 1280) as usize;
            (t["tones"][idx / 5].as_u64().unwrap(), Some(idx % 5))
        } else {
            (id, None)
        };
        let Some(ops) = t["symbols"]
            .get((base - 1024) as usize)
            .and_then(Value::as_array)
        else {
            return false;
        };
        let mut ops = ops.clone();
        let ink = self.color_of(self.st.tcolor);
        const SKIN: [[[u8; 3]; 2]; 5] = [
            [[248, 220, 194], [226, 176, 136]],
            [[234, 194, 155], [208, 153, 108]],
            [[207, 159, 110], [178, 124, 76]],
            [[165, 112, 74], [133, 82, 47]],
            [[107, 70, 48], [78, 49, 31]],
        ];
        for op in &mut ops {
            if op[0] != "COLOR" {
                continue;
            }
            let mut c = [
                op[2].as_u64().unwrap() as u8,
                op[3].as_u64().unwrap() as u8,
                op[4].as_u64().unwrap() as u8,
            ];
            if let Some(k) = tone {
                if c == [255, 203, 43] {
                    c = SKIN[k][0];
                } else if c == [224, 155, 10] {
                    c = SKIN[k][1];
                }
            }
            if tint {
                let l = (299 * c[0] as u32 + 587 * c[1] as u32 + 114 * c[2] as u32 + 500) / 1000;
                let k = (1150 * (255 - l) / 255).min(1000);
                c = [ink.0, ink.1, ink.2]
                    .map(|v| ((255 * (1000 - k) + v as u32 * k + 500) / 1000) as u8);
            }
            for i in 0..3 {
                op[2 + i] = c[i].into();
            }
        }
        let palette = self.slots.clone();
        let state = self.st.clone();
        let k = sc / 32.;
        self.st.m = mul(state.m, [k, 0., 0., k, p.0 - 64. * k, p.1 - 64. * k]);
        self.exec(&ops);
        self.slots = palette;
        self.st = state;
        true
    }
}
