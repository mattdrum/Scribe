//! The registry's scalar Q16 field functions. Parameters are read once per
//! paint, outside the pixel loop. Coordinates use explicit wrapping at the
//! unbounded translations/products, as in the reference's int64 arrays.
//! Other arithmetic combines bounded fractions, cell differences, and fixed
//! constants from the bundled registry (wire amounts have an 8-bit domain).
use serde_json::Value;
use std::sync::LazyLock;

pub(super) const Q: i64 = 65536;
const MAX: i64 = Q - 1;
const HEXH: i64 = 56756;
pub(super) static SIN: LazyLock<Vec<i32>> = LazyLock::new(|| {
    serde_json::from_str(include_str!("../../../../spec/v02/sin1024.json"))
        .expect("bundled sine table")
});

pub(super) fn sin(angle: i64) -> i64 {
    i64::from(
        *SIN.get(usize::try_from(angle & 1023).unwrap())
            .expect("1024 sine entries"),
    )
}

pub(super) fn rotate(u: i64, v: i64, angle: i64) -> (i64, i64) {
    let (c, s) = (sin(angle.wrapping_add(256)), sin(angle));
    (
        u.wrapping_mul(c).wrapping_add(v.wrapping_mul(s)) >> 15,
        v.wrapping_mul(c).wrapping_sub(u.wrapping_mul(s)) >> 15,
    )
}

pub(super) fn lowbias(mut x: u32) -> u32 {
    x = (x ^ (x >> 16)).wrapping_mul(0x7feb352d);
    x = (x ^ (x >> 15)).wrapping_mul(0x846ca68b);
    x ^ (x >> 16)
}
pub(super) fn hash(a: i64, b: i64, c: i64, d: i64) -> u32 {
    let word = |x: i64| u32::try_from(x & 0xffff_ffff).unwrap();
    let mix = |x: i64, k: u32, h: u32| lowbias(word(x).wrapping_mul(k).wrapping_add(h));
    let h = lowbias(word(d).wrapping_add(0x165667b1));
    mix(a, 0x9e3779b1, mix(b, 0x85ebca77, mix(c, 0xc2b2ae3d, h)))
}
fn h16(i: i64, j: i64, seed: i64, salt: i64) -> i64 {
    i64::from(hash(i, j, seed, salt) >> 16)
}
fn h8(i: i64, j: i64, seed: i64, salt: i64) -> i64 {
    i64::from(hash(i, j, seed, salt) >> 24)
}
// Multiply signed Q16 values with the reference's arithmetic right shift.
fn q16_mul(a: i64, b: i64) -> i64 {
    a.wrapping_mul(b) >> 16
}
fn clamp(v: i64) -> i64 {
    v.clamp(0, MAX)
}
fn cov(b: bool) -> i64 {
    if b {
        MAX
    } else {
        0
    }
}
fn tri(p: i64) -> i64 {
    MAX.wrapping_sub((p & MAX).wrapping_mul(2).wrapping_sub(MAX).abs())
}
fn radius(x: i64, y: i64) -> i64 {
    x.wrapping_mul(x)
        .wrapping_add(y.wrapping_mul(y))
        .max(0)
        .isqrt()
}
fn noise(u: i64, v: i64, seed: i64, salt: i64) -> i64 {
    let (i, j) = (u >> 16, v >> 16);
    let smooth = |f: i64| {
        f.wrapping_mul(f)
            .wrapping_mul(196608i64.wrapping_sub(f.wrapping_mul(2)))
            >> 32
    };
    let lerp = |a: i64, b: i64, t: i64| a.wrapping_add(q16_mul(b.wrapping_sub(a), t));
    let wx = smooth(u & MAX);
    let row = |j| {
        lerp(
            h16(i, j, seed, salt),
            h16(i.wrapping_add(1), j, seed, salt),
            wx,
        )
    };
    lerp(row(j), row(j.wrapping_add(1)), smooth(v & MAX))
}
fn fbm(u: i64, v: i64, seed: i64, salt: i64, oct: i64) -> i64 {
    let sum: i64 = (0..oct)
        .map(|k| noise(u << k, v << k, seed, salt.wrapping_add(k)) >> k.wrapping_add(1))
        .sum();
    MAX.min(
        sum.wrapping_mul(Q)
            .checked_div(Q.wrapping_sub(Q >> oct))
            .expect("positive octave count"),
    )
}
fn curve(v: i64, gain: i64, bias: i64, power: i64) -> i64 {
    let mut v = clamp(
        (v.wrapping_sub(32768).wrapping_sub(bias).wrapping_mul(gain) >> 4).wrapping_add(32768),
    );
    for _ in 1..power {
        v = q16_mul(v, v);
    }
    v
}
pub(super) type Sample = (i64, i64, i64); // value, channel, tint
pub(super) type Field = Box<dyn Fn(i64, i64, i64) -> Sample>;
pub(super) fn compile(
    f: &str,
    p: &'static Value,
    amount: Option<u8>,
    variant: Option<u8>,
) -> Field {
    let n = |key: &str, default| p[key].as_i64().unwrap_or(default);
    let s = |key: &str| p[key].as_str().unwrap_or("");
    let b = |key: &str| p[key].as_bool().unwrap_or(false);
    let amount = amount.map(i64::from);
    let gain = n("gain", 16);
    let bias = n("bias", 0);
    let power = n("power", 1);
    let warp = n("warp", 0);
    let kind = s("kind");
    match f {
        "N" => {
            let (aspect, oct, salt, post) =
                (n("aspect", 16), n("oct", 3), n("salt", 0), n("post", 0));
            let mode = s("mode");
            let gain = amount.map_or(gain, |a| a / 4);
            let iso = p["iso"].get("levels").and_then(Value::as_i64);
            let lw = p["iso"].get("lw").and_then(Value::as_i64).unwrap_or(0);
            Box::new(move |mut u, v, seed| {
                let v = v.wrapping_mul(aspect) >> 4;
                if warp != 0 {
                    let offset = noise((u >> 1).wrapping_add(101 << 16), v >> 1, seed, 77)
                        .wrapping_sub(32768);
                    u = u.wrapping_add(warp.wrapping_mul(offset) >> 15);
                }
                let v = fbm(u, v, seed, salt, oct);
                let v = match mode {
                    "ridged" => MAX.wrapping_sub(v.wrapping_mul(2).wrapping_sub(MAX).abs()),
                    "turb" => v.wrapping_mul(2).wrapping_sub(MAX).abs(),
                    _ => v,
                };
                let v = curve(v, gain, bias, power);
                if let Some(levels) = iso {
                    let t = v.wrapping_mul(levels);
                    let idx = t >> 16;
                    let width = if idx % 5 == 0 { lw.wrapping_mul(2) } else { lw };
                    (cov((t & MAX) < width), idx.wrapping_mul(8) & 255, 0)
                } else {
                    (v, q16_mul(v, post), 0)
                }
            })
        }
        "C" => {
            let jit = amount.map_or(n("jit", 58982), |a| a.wrapping_mul(257));
            let (mode, mul, edge, joint) =
                (n("mode", 0), n("mul", 16), n("edge", 0), b("jointcov"));
            Box::new(move |u, v, seed| {
                let (i, j) = (u >> 16, v >> 16);
                let mut nearest = Nearest::new();
                for dj in -1..=1 {
                    for di in -1..=1 {
                        let (a, b) = (i.wrapping_add(di), j.wrapping_add(dj));
                        let dx = (u & MAX)
                            .wrapping_sub(di.wrapping_mul(Q))
                            .wrapping_sub(q16_mul(h16(a, b, seed, 0), jit));
                        let dy = (v & MAX)
                            .wrapping_sub(dj.wrapping_mul(Q))
                            .wrapping_sub(q16_mul(h16(a, b, seed, 1), jit));
                        nearest.visit(dx, dy, a, b);
                    }
                }
                let (d1, d2) = (nearest.first.isqrt(), nearest.second.isqrt());
                let (a, b) = nearest.cell;
                let e = MAX.min(d2.wrapping_sub(d1).wrapping_mul(MAX) / 92682);
                let val = match mode {
                    0 => MAX.min(d1.wrapping_mul(MAX) / 92682),
                    1 => e,
                    2 => h16(a, b, seed, 5),
                    _ => MAX.min(d2.wrapping_mul(MAX) / 92682),
                };
                let val = curve(clamp(val.wrapping_mul(mul) >> 4), gain, bias, power);
                let val = if edge == 0 {
                    val
                } else if joint {
                    if e < edge {
                        MAX.wrapping_sub(
                            e.wrapping_mul(MAX)
                                .checked_div(edge)
                                .expect("positive width"),
                        )
                    } else {
                        0
                    }
                } else if e < edge {
                    0
                } else {
                    val.max(1)
                };
                let tint = h8(a, b, seed, 6);
                (val, tint, tint)
            })
        }
        "L" => lattice(p, amount, variant),
        "S" => {
            let (rot, k, wfu, wfv, woct) = (
                n("rot", 0),
                n("k", if kind == "zigzag" { 30000 } else { 40000 }),
                n("wfu", 16),
                n("wfv", 16),
                n("woct", 2),
            );
            let prof = s("prof");
            let duty = amount
                .filter(|_| prof == "square")
                .map_or(n("duty", 32768), |a| a.wrapping_mul(257));
            let lw = amount
                .filter(|_| prof == "hatch")
                .map_or(n("lw", 8000), |a| a.wrapping_mul(64));
            let gain = amount
                .filter(|_| !matches!(prof, "hatch" | "square"))
                .map_or(gain, |a| a / 4);
            let (pair, altdash, cross) = (n("pair", 0), b("altdash"), p["cross"].as_i64());
            let (g, gs, gv, band) = (n("g", 0), n("gs", 8), n("gv", 4), b("tintband"));
            Box::new(move |u, v, seed| {
                let (mut u, v) = if rot != 0 { rotate(u, v, rot) } else { (u, v) };
                if kind == "zigzag" {
                    u = u.wrapping_add(q16_mul(tri(v), k));
                }
                let mut uw = u;
                if warp != 0 {
                    let n = fbm(
                        u.wrapping_mul(wfu) >> 4,
                        v.wrapping_mul(wfv) >> 4,
                        seed,
                        31,
                        woct,
                    );
                    uw = uw.wrapping_add(warp.wrapping_mul(n.wrapping_sub(32768)) >> 15);
                }
                let p = match kind {
                    "radial" => radius(uw, v),
                    "cathedral" => {
                        let y = (v & MAX).wrapping_sub(32768);
                        uw.wrapping_add(q16_mul(k, q16_mul(y, y)))
                    }
                    _ => uw,
                } & MAX;
                let mut val = match prof {
                    "saw" => p,
                    "sine" => clamp(sin(p >> 6).wrapping_add(32768)),
                    "square" => cov(p < duty),
                    "hatch" => cov((p < lw || pair != 0 && (p.wrapping_sub(pair) & MAX) < lw)
                        && (!altdash || v & MAX < 40000 || (uw >> 16) & 1 == 0)),
                    _ => tri(p),
                };
                if let Some(angle) = cross {
                    val = val.max(cov(rotate(u, v, angle).0 & MAX < lw));
                }
                if g != 0 {
                    let x = u.wrapping_mul(gs);
                    let y = v.wrapping_mul(gv);
                    let grain = noise(x, y >> 4, seed, 41).wrapping_add(noise(
                        x.wrapping_mul(2),
                        y >> 3,
                        seed,
                        42,
                    )) >> 1;
                    val = val
                        .wrapping_mul(255i64.wrapping_sub(g))
                        .wrapping_add(grain.wrapping_mul(g))
                        / 255;
                }
                (
                    curve(val, gain, bias, power),
                    if band { (uw >> 16) & 255 } else { 0 },
                    if band { h8(uw >> 16, 0, seed, 8) } else { 0 },
                )
            })
        }
        "W" => {
            let (pat, rough, sheen, fade) = (s("pat"), n("rough", 0), b("sheen"), b("fade"));
            let gap = amount.map_or(n("gap", 4000), |a| a.wrapping_mul(128));
            let (a, b) = (
                p["ab"].get(0).and_then(Value::as_i64).unwrap_or(2),
                p["ab"].get(1).and_then(Value::as_i64).unwrap_or(1),
            );
            Box::new(move |u, v, seed| {
                let (i, j) = (u >> 16, v >> 16);
                let over = match pat {
                    "twill" => i.wrapping_sub(j).rem_euclid(a.wrapping_add(b)) < a,
                    "basket" => (i >> 1).wrapping_add(j >> 1) & 1 == 0,
                    _ => i.wrapping_add(j) & 1 == 0,
                };
                let (across, along, index) = if over {
                    (u & MAX, v & MAX, i)
                } else {
                    (v & MAX, u & MAX, j)
                };
                let half = across.wrapping_sub(32768).abs();
                let jit = h8(index, i64::from(!over), seed, 9)
                    .wrapping_sub(128)
                    .wrapping_mul(rough)
                    >> 7;
                let open = half.wrapping_add(jit) > 32768i64.wrapping_sub(gap);
                let mut val = q16_mul(
                    clamp(MAX.wrapping_sub(half.wrapping_mul(2))),
                    45000i64.wrapping_add(q16_mul(tri(along), 20535)),
                );
                if sheen {
                    val = clamp(val.wrapping_add(
                        noise(u.wrapping_mul(2), v.wrapping_mul(2), seed, 51).wrapping_sub(32768)
                            >> 3,
                    ));
                }
                val = if open { 0 } else { val.max(8000) };
                if fade {
                    val = q16_mul(val, MAX.wrapping_sub(fbm(u >> 1, v >> 1, seed, 61, 3) >> 2));
                }
                (
                    val,
                    if over { 0 } else { 255 },
                    h8(if over { i } else { j.wrapping_add(777) }, 0, seed, 5),
                )
            })
        }
        "X" => scatter(p, amount),
        "T" => {
            let lw = amount.map_or(n("lw", 6554), |a| a.wrapping_mul(Q / 4) / 255);
            Box::new(move |u, v, _| (cov(tiling(u, v, kind, lw)), 0, 0))
        }
        "FLAT" => Box::new(|_, _, _| (0, 0, 0)),
        _ => unreachable!("unknown bundled family"),
    }
}

struct Nearest {
    first: i64,
    second: i64,
    cell: (i64, i64),
}
impl Nearest {
    fn new() -> Self {
        Self {
            first: 1 << 40,
            second: 1 << 40,
            cell: (0, 0),
        }
    }
    fn visit(&mut self, dx: i64, dy: i64, i: i64, j: i64) {
        let d = dx.wrapping_mul(dx).wrapping_add(dy.wrapping_mul(dy));
        if d < self.first {
            self.second = self.first;
            self.first = d;
            self.cell = (i, j);
        } else {
            self.second = self.second.min(d);
        }
    }
}

fn lattice(p: &'static Value, amount: Option<i64>, variant: Option<u8>) -> Field {
    let kind = p["kind"].as_str().expect("lattice kind");
    let kind = if kind.starts_with("brick_") {
        match variant {
            Some(0) => "brick_running",
            Some(1) => "brick_stack",
            Some(2) => "brick_herringbone",
            Some(3) => "brick_flemish",
            _ => kind,
        }
    } else {
        kind
    };
    let key = if !p["w"].is_null() {
        "w"
    } else if !p["r"].is_null() {
        "r"
    } else {
        "m"
    };
    let n = |k: &str, default| {
        amount.filter(|_| key == k).map_or_else(
            || p[k].as_i64().unwrap_or(default),
            |a| a.wrapping_mul(128).max(1),
        )
    };
    let m = n(
        "m",
        match kind {
            "hex" => 5000,
            k if k.starts_with("brick_") => 6000,
            _ => 6554,
        },
    );
    let r = n("r", if kind == "htdot" { 38000 } else { 22000 });
    let w = n("w", 9000);
    let light = n("light", 20000);
    let k = n("k", 32768);
    let prob = n("p", 200);
    let len = n("len", 4);
    let inv = p["inv"].as_bool().unwrap_or(false);
    let stagger = matches!(kind, "hole" | "dome" | "slit") && p["stag"].as_bool().unwrap_or(true);
    Box::new(move |u, v, seed| {
        let j = v >> 16;
        let uu = if stagger && j & 1 != 0 {
            u.wrapping_add(32768)
        } else {
            u
        };
        let (i, fx, fy) = (uu >> 16, uu & MAX, v & MAX);
        let (dx, dy) = (fx.wrapping_sub(32768), fy.wrapping_sub(32768));
        let mut tint_cell = (i, j);
        let mut channel = 0;
        let val = match kind {
            "rect" => cov(dx.abs().max(dy.abs()) < 32768i64.wrapping_sub(m / 2)),
            "diamond" => {
                let d = dx.abs().wrapping_add(dy.abs());
                if d < r {
                    clamp(
                        MAX.wrapping_sub(
                            d.wrapping_mul(MAX).checked_div(r).expect("positive width") / 2,
                        )
                        .wrapping_sub(q16_mul(dx.wrapping_add(dy), light)),
                    )
                } else {
                    0
                }
            }
            "hole" | "dot" | "dome" => {
                let d = radius(dx, dy);
                match kind {
                    "hole" => cov(d >= r),
                    "dot" => cov(d < r),
                    _ if d < r => clamp(
                        MAX.wrapping_sub(clamp(
                            d.wrapping_mul(MAX).checked_div(r).expect("positive width"),
                        ))
                        .wrapping_sub(q16_mul(dx.wrapping_add(dy), light)),
                    ),
                    _ => 0,
                }
            }
            "chevron" => {
                let t = dy
                    .wrapping_add(q16_mul(dx.abs(), k))
                    .wrapping_sub(k >> 2)
                    .abs();
                if t < w {
                    clamp(MAX.wrapping_sub(t.wrapping_mul(3)))
                } else {
                    0
                }
            }
            "wire" => {
                let d = fx
                    .min(MAX.wrapping_sub(fx))
                    .min(fy.min(MAX.wrapping_sub(fy)));
                if d < w {
                    MAX.wrapping_sub(
                        d.wrapping_mul(MAX).checked_div(w).expect("positive width") / 2,
                    )
                } else {
                    0
                }
            }
            "bars" => {
                if dy.abs() < w || dx.abs() < w / 3 && j & 3 == 0 {
                    clamp(MAX.wrapping_sub(dy.abs().wrapping_mul(2)))
                } else {
                    0
                }
            }
            "slit" => {
                let d = (dx.abs().wrapping_mul(5) / 3).wrapping_add(dy.abs().wrapping_mul(2));
                if d < r {
                    0
                } else {
                    MAX.wrapping_sub(d.wrapping_mul(MAX) / 70000).max(16000)
                }
            }
            "hex" => {
                let mut nearest = Nearest::new();
                for dj in -2..=2 {
                    for di in -2..=2 {
                        let (a, b) = (i.wrapping_add(di), j.wrapping_add(dj));
                        nearest.visit(
                            fx.wrapping_sub(di.wrapping_mul(Q))
                                .wrapping_sub((b & 1).wrapping_mul(32768))
                                .wrapping_sub(32768),
                            v.wrapping_sub(b.wrapping_mul(HEXH).wrapping_add(32768)),
                            a,
                            b,
                        );
                    }
                }
                let d1 = nearest.first.max(0).isqrt();
                tint_cell = nearest.cell;
                if nearest.second.max(0).isqrt().wrapping_sub(d1) > m {
                    MAX.wrapping_sub(d1.min(30000) / 2)
                } else {
                    0
                }
            }
            "blocks" => cov(fx > m
                && fx < MAX.wrapping_sub(m)
                && fy > m
                && fy < MAX.wrapping_sub(m)
                && h8(i, j, seed, 3) < prob),
            "htdot" => {
                let tone = fbm(
                    (i << 16).wrapping_add(32768) >> 2,
                    (j << 16).wrapping_add(32768) >> 2,
                    seed,
                    71,
                    3,
                );
                cov(radius(dx, dy) < q16_mul(curve(tone, 40, 0, 1), r))
            }
            "planks" => {
                let x = u.wrapping_add(h16(j, 0, seed, 11).wrapping_mul(4));
                tint_cell.0 = x.div_euclid(len.wrapping_mul(Q));
                cov((fy < m || x.rem_euclid(len.wrapping_mul(Q)) < m) == inv)
            }
            "brick_running" | "brick_stack" => {
                let x = u.wrapping_add(if kind == "brick_running" {
                    (j & 1).wrapping_mul(Q)
                } else {
                    0
                });
                let fx = x.rem_euclid(2 * Q);
                tint_cell.0 = x.div_euclid(2 * Q);
                cov(fx
                    .min((2 * Q).wrapping_sub(fx))
                    .min(fy.min(MAX.wrapping_sub(fy)))
                    >= m)
            }
            "brick_flemish" => {
                let x = u.wrapping_add((j & 1).wrapping_mul(98304));
                let t = x.rem_euclid(3 * Q);
                let header = t >= 2 * Q;
                let (fx, width) = if header {
                    (t.wrapping_sub(2 * Q), Q)
                } else {
                    (t, 2 * Q)
                };
                tint_cell.0 = x
                    .div_euclid(3 * Q)
                    .wrapping_mul(2)
                    .wrapping_add(i64::from(header));
                channel = if header { 255 } else { 0 };
                cov(fx
                    .min(width.wrapping_sub(fx))
                    .min(fy.min(MAX.wrapping_sub(fy)))
                    >= m)
            }
            "brick_herringbone" => {
                let phase = i.wrapping_add(j) & 3;
                let (ax, ay) = (
                    i.wrapping_sub(i64::from(phase == 1)),
                    j.wrapping_sub(i64::from(phase == 3)),
                );
                let (lx, ly) = (
                    fx.wrapping_add(i.wrapping_sub(ax).wrapping_mul(Q)),
                    fy.wrapping_add(j.wrapping_sub(ay).wrapping_mul(Q)),
                );
                let (wx, wy) = if phase < 2 { (2 * Q, Q) } else { (Q, 2 * Q) };
                tint_cell = (ax, ay);
                cov(lx.min(wx.wrapping_sub(lx)).min(ly.min(wy.wrapping_sub(ly))) >= m)
            }
            _ => unreachable!("unknown lattice recipe"),
        };
        (val, channel, h8(tint_cell.0, tint_cell.1, seed, 5))
    })
}

fn scatter(p: &'static Value, amount: Option<i64>) -> Field {
    let n = |k: &str, default| p[k].as_i64().unwrap_or(default);
    let shape = p["shape"].as_str().unwrap_or("disc");
    let (sd, jx, q) = (n("sd", 0), n("jx", 256), n("q", 16));
    let (rmin, rmax, dome, light) = (
        n("rmin", 9000),
        n("rmax", 22000),
        n("dome", 0),
        n("light", 0),
    );
    let theta = p["theta"].as_i64();
    let prob = amount.unwrap_or(n("p", 255));
    let count = amount.map_or(n("K", 1), |a| 1i64.wrapping_add(a.wrapping_mul(3) >> 8));
    Box::new(move |u, v, seed| {
        let seed = seed.wrapping_add(sd);
        let mut sample = (0, 0, 0);
        for dj in -1..=1 {
            for di in -1..=1 {
                let (a, b) = ((u >> 16).wrapping_add(di), (v >> 16).wrapping_add(dj));
                for m in 0..count {
                    let salt = m.wrapping_mul(4);
                    if h8(a, b, seed, 15i64.wrapping_add(salt)) >= prob {
                        continue;
                    }
                    let dx = (u & MAX)
                        .wrapping_sub(di.wrapping_mul(Q))
                        .wrapping_sub(32768)
                        .wrapping_sub(
                            h16(a, b, seed, 10i64.wrapping_add(salt))
                                .wrapping_sub(32768)
                                .wrapping_mul(jx)
                                >> 8,
                        );
                    let dy = (v & MAX)
                        .wrapping_sub(dj.wrapping_mul(Q))
                        .wrapping_sub(32768)
                        .wrapping_sub(
                            h16(a, b, seed, 11i64.wrapping_add(salt))
                                .wrapping_sub(32768)
                                .wrapping_mul(jx)
                                >> 8,
                        );
                    let r = rmin
                        .wrapping_add(q16_mul(
                            rmax.wrapping_sub(rmin),
                            h16(a, b, seed, 12i64.wrapping_add(salt)),
                        ))
                        .max(1);
                    let mut th = h16(a, b, seed, 13i64.wrapping_add(salt)) >> 6;
                    if shape == "blade" {
                        th = (th & 63).wrapping_sub(32) & 1023;
                    }
                    if let Some(theta) = theta {
                        th = theta.wrapping_add(th & 31).wrapping_sub(16);
                    }
                    let (x, y) = rotate(dx, dy, th);
                    let mut shade = MAX;
                    let covered = match shape {
                        "disc" | "ellipse" | "chip" | "blade" | "needle" => {
                            let (rx, ry) = match shape {
                                "needle" => ((r / 14).max(1200), r),
                                "blade" => ((r / 8).max(1500), r),
                                "ellipse" => (r, (r.wrapping_mul(q) >> 4).max(1)),
                                "chip" => (r, (r.wrapping_mul(10) >> 4).max(1)),
                                _ => (r, r),
                            };
                            let (xq, yq) = ((x << 16).div_euclid(rx), (y << 16).div_euclid(ry));
                            let d2 = xq.wrapping_mul(xq).wrapping_add(yq.wrapping_mul(yq));
                            if dome != 0 {
                                shade = clamp(MAX.wrapping_sub(d2.isqrt().wrapping_mul(dome) >> 8));
                                shade = clamp(shade.wrapping_sub(
                                    x.wrapping_add(y).wrapping_mul(light).div_euclid(r) >> 4,
                                ))
                                .max(1);
                            }
                            d2 <= 1 << 32
                        }
                        "ring" => radius(x, y).wrapping_sub(r).abs() < (r / 6).max(800),
                        "tree" => {
                            let d = radius(x, y);
                            let w = (r / 7).max(900);
                            d.wrapping_sub(r).abs() < w || d < w
                        }
                        "tuft" => {
                            let w = (r / 9).max(700);
                            [
                                (r.wrapping_neg().div_euclid(2), r),
                                (0, r.wrapping_mul(5) / 4),
                                (r / 2, r),
                            ]
                            .into_iter()
                            .any(|(off, h)| {
                                x.wrapping_sub(off).abs() < w
                                    && y <= r / 2
                                    && y > (r / 2).wrapping_sub(h)
                            }) || (0i64..3).any(|k| {
                                y.wrapping_sub(r / 2)
                                    .wrapping_sub(r / 4)
                                    .wrapping_sub(k.wrapping_mul(r / 3))
                                    .abs()
                                    < (w / 2).wrapping_add(200)
                                    && x.abs() < r.wrapping_mul(4i64.wrapping_sub(k)) / 4
                            })
                        }
                        "tri" => {
                            let yy = y.wrapping_add(r);
                            yy >= 0
                                && yy < r.wrapping_mul(2)
                                && x.abs().wrapping_mul(2) < (yy.wrapping_mul(3) >> 2)
                        }
                        _ => unreachable!("unknown stamp"),
                    };
                    if covered {
                        let tint = h8(a, b, seed, 14i64.wrapping_add(salt));
                        sample = (shade, tint, tint);
                    }
                }
            }
        }
        sample
    })
}

fn line_distance(t: i64, pitch: i64) -> i64 {
    let phase = t.rem_euclid(pitch);
    phase.min(pitch.wrapping_sub(phase))
}
fn hex_distance(u: i64, v: i64) -> i64 {
    let third = |n: i64| {
        n.signum()
            .wrapping_mul(n.abs().wrapping_mul(2).wrapping_add(3) / 6)
    };
    let x = third(u.wrapping_mul(2));
    let z = third(u.wrapping_neg()).wrapping_add(q16_mul(v, 37837));
    let y = x.wrapping_neg().wrapping_sub(z);
    let round = |a: i64| a.wrapping_add(Q / 2) >> 16;
    let (rx, ry, rz) = (round(x), round(y), round(z));
    let (dx, dy, dz) = (
        rx.wrapping_mul(Q).wrapping_sub(x).abs(),
        ry.wrapping_mul(Q).wrapping_sub(y).abs(),
        rz.wrapping_mul(Q).wrapping_sub(z).abs(),
    );
    let fix_x = dx > dy && dx > dz;
    let fx = x.wrapping_sub(
        (if fix_x {
            ry.wrapping_neg().wrapping_sub(rz)
        } else {
            rx
        })
        .wrapping_mul(Q),
    );
    let fz = z.wrapping_sub(
        (if !fix_x && dy <= dz {
            rx.wrapping_neg().wrapping_sub(ry)
        } else {
            rz
        })
        .wrapping_mul(Q),
    );
    let fy = fx.wrapping_neg().wrapping_sub(fz);
    let edge = fx
        .wrapping_sub(fy)
        .abs()
        .max(fy.wrapping_sub(fz).abs())
        .max(fz.wrapping_sub(fx).abs());
    q16_mul(Q.wrapping_sub(edge), HEXH).max(0)
}
pub(super) fn tiling(u: i64, v: i64, kind: &str, lw: i64) -> bool {
    let line = |angle| line_distance(rotate(u, v, angle).1, Q).wrapping_mul(2) <= lw;
    match kind {
        "checker" => (u >> 16).wrapping_add(v >> 16) & 1 != 0,
        "brick" => {
            line_distance(u.wrapping_add(((v >> 16) & 1).wrapping_mul(Q)), 2 * Q)
                .min(line_distance(v, Q))
                .wrapping_mul(2)
                <= lw
        }
        "square-grid" => line(0) || line(256),
        "diamond" => line(128) || line(896),
        "triangle" => {
            let base = q16_mul(u, 113512).wrapping_neg();
            line(0)
                || [base.wrapping_add(v) >> 1, base.wrapping_sub(v) >> 1]
                    .into_iter()
                    .any(|c| {
                        q16_mul(line_distance(q16_mul(c, 75674), Q), HEXH).wrapping_mul(2) <= lw
                    })
        }
        "honeycomb" => hex_distance(u, v).wrapping_mul(2) <= lw,
        "wave" | "zigzag" => {
            let phase = u & MAX;
            let i = phase >> 6;
            let amp = if kind == "wave" {
                sin(i)
                    .wrapping_add(
                        sin(i.wrapping_add(1))
                            .wrapping_sub(sin(i))
                            .wrapping_mul(phase & 63)
                            >> 6,
                    )
                    .wrapping_mul(2)
            } else if phase < Q / 2 {
                phase.wrapping_mul(4).wrapping_sub(Q)
            } else {
                (3 * Q).wrapping_sub(phase.wrapping_mul(4))
            };
            line_distance(v.wrapping_sub(Q / 2).wrapping_sub(amp >> 2), Q).wrapping_mul(2) <= lw
        }
        "scales" => (-1..=1).any(|dj| {
            let row = v.div_euclid(Q / 2).wrapping_add(dj);
            let dx = (u
                .wrapping_sub((row & 1).wrapping_mul(Q / 2))
                .wrapping_add(Q / 2)
                & MAX)
                .wrapping_sub(Q / 2);
            let dy = v.wrapping_sub(row.wrapping_mul(Q / 2));
            dy >= 0 && radius(dx, dy).wrapping_sub(Q / 2).abs().wrapping_mul(2) <= lw
        }),
        "basketweave" => {
            let pitch = 2 * Q;
            let horizontal = u.div_euclid(pitch).wrapping_add(v.div_euclid(pitch)) & 1 == 0;
            let divider = (if horizontal { v } else { u })
                .rem_euclid(pitch)
                .wrapping_sub(Q)
                .abs();
            divider
                .min(line_distance(u, pitch))
                .min(line_distance(v, pitch))
                .wrapping_mul(2)
                <= lw
        }
        _ => unreachable!("unknown tiling"),
    }
}
