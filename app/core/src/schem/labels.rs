//! Canvas label anchors from the reference schematic expander.
use super::{tf_xy, Pin};

pub(super) fn anchors<'a>(
    reference: &'a str,
    value: &'a str,
    side: &str,
    rotation: u8,
    mirror: bool,
    flip: bool,
    kind: &str,
    class: &str,
    pins: &[Pin],
    bounds: [f64; 4],
    center: [f64; 2],
    step: f64,
    size: f64,
) -> Vec<(f64, f64, &'a str, u8)> {
    if side.is_empty() || class == "anno" {
        return vec![];
    }
    let [cx, cy] = center;
    if kind == "block" && !value.is_empty() {
        return vec![(cx, cy, value, 5)];
    }
    if kind == "net_label" && !value.is_empty() {
        return vec![(cx + 0.3 * step, cy - 0.35 * step, value, 0)];
    }
    let (x, y) = match side {
        "n" => (0., -1.),
        "s" => (0., 1.),
        "e" => (1., 0.),
        "w" => (-1., 0.),
        _ => return vec![],
    };
    let (mut x, mut y) = tf_xy(x, y, rotation, mirror);
    let split = y != 0.
        && class == "part"
        && !reference.is_empty()
        && !value.is_empty()
        && pins.len() == 2
        && pins.iter().any(|p| p.dir == "L")
        && pins.iter().any(|p| p.dir == "R");
    let [l, t, r, b] = bounds;
    let mid = (l + r) / 2.;
    let gap = 0.35 * step;
    let line = size * 1.45;
    if split && !flip {
        let (above, below) = if y < 0. {
            (reference, value)
        } else {
            (value, reference)
        };
        return vec![(mid, t - gap, above, 1), (mid, b + gap + size, below, 1)];
    }
    if !split && flip {
        x = -x;
        y = -y;
    }
    let lines: Vec<_> = [reference, value]
        .into_iter()
        .filter(|s| !s.is_empty())
        .collect();
    let top = cy - (lines.len() as f64 * line - (line - size)) / 2. + size;
    lines
        .iter()
        .enumerate()
        .map(|(i, &s)| {
            let dy = i as f64 * line;
            if y < 0. {
                (mid, t - gap - (lines.len().saturating_sub(1).saturating_sub(i)) as f64 * line, s, 1)
            } else if y > 0. {
                (mid, b + gap + size + dy, s, 1)
            } else if x > 0. {
                (r + gap, top + dy, s, 0)
            } else {
                (l - gap, top + dy, s, 2)
            }
        })
        .collect()
}
