//! Native text fallback keeps graph labels and edges available on small receivers.
use crate::read::{ReadError, R};
fn invalid() -> ReadError {
    ReadError("diagram bounds".into())
}
fn label(r: &mut R) -> Result<String, ReadError> {
    let n = r.u()?;
    if n > 256 || n > (r.end - r.p) as u64 {
        return Err(invalid());
    }
    let s = std::str::from_utf8(r.raw(n as usize)?).map_err(|_| invalid())?;
    if s.split('\n').count() > 6 {
        return Err(invalid());
    }
    Ok(s.into())
}
pub(crate) fn summary(bytes: &[u8]) -> Result<Vec<String>, ReadError> {
    let mut r = R::new(bytes);
    let tmpl = r.u()?;
    let mask = r.u()?;
    if mask & !127 != 0 {
        return Err(invalid());
    }
    if mask & 1 != 0 {
        r.u()?;
        r.u()?;
    }
    if mask & 2 != 0 {
        r.u8()?;
    }
    if mask & 4 != 0 {
        r.u()?;
        r.u()?;
    }
    if mask & 8 != 0 {
        r.u()?;
    }
    if mask & 16 != 0 {
        r.u8()?;
    }
    let title = if mask & 32 != 0 {
        label(&mut r)?
    } else {
        [
            "Diagram",
            "Flowchart",
            "Organization chart",
            "Network topology",
            "Station block diagram",
            "Signal chain",
            "State machine",
        ]
        .get(tmpl as usize)
        .unwrap_or(&"Diagram")
        .to_string()
    };
    if mask & 64 != 0 {
        r.u()?;
    }
    let n = r.u()?;
    if n > 256 {
        return Err(invalid());
    }
    let mut names = Vec::new();
    for i in 0..n {
        let f = r.u8()?;
        names.push(if f & 32 != 0 {
            label(&mut r)?
        } else {
            format!("Node {}", i + 1)
        });
        if f & 64 != 0 && (r.s()?.unsigned_abs() > 32767 || r.s()?.unsigned_abs() > 32767) {
            return Err(invalid());
        }
        if f & 128 != 0 {
            r.u()?;
        }
    }
    let m = r.u()?;
    if m > 1024 {
        return Err(invalid());
    }
    let mut lines = vec![format!("{title} ({n} nodes, {m} connections)")];
    lines.extend(
        names
            .iter()
            .enumerate()
            .map(|(i, s)| format!("{}. {s}", i + 1)),
    );
    for _ in 0..m {
        let (a, b, f) = (r.u()?, r.u()?, r.u8()?);
        if a >= n || b >= n {
            return Err(invalid());
        }
        if f & 4 != 0 {
            r.u()?;
        }
        if f & 8 != 0 {
            r.u8()?;
        }
        let note = if f & 16 != 0 {
            format!(" ({})", label(&mut r)?)
        } else {
            String::new()
        };
        if f & 64 != 0 {
            r.u8()?;
        }
        lines.push(format!(
            "{} → {}{note}",
            names[a as usize], names[b as usize]
        ));
    }
    Ok(lines)
}
