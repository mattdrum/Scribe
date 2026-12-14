use super::*;
type Names<'a> = std::collections::HashSet<&'a str>;
fn expr(n: &Node, names: &Names) -> Result<()> {
    match n {
        Node::Num(_) | Node::Int(_) => Ok(()),
        Node::Text(s) => {
            let expression = s.expression.get_or_init(|| expr::parse(&s.text).ok());
            if expression.as_ref().is_some_and(|e| e.names_valid(names)) {
                Ok(())
            } else {
                Err(Invalid)
            }
        }
        _ => Err(Invalid),
    }
}
fn fields(n: &Node, required: &str, optional: &str, names: &Names) -> Result<()> {
    for k in required.split_whitespace() {
        expr(n.key(k)?, names)?;
    }
    for k in optional.split_whitespace() {
        if let Some(v) = n.get(k) {
            expr(v, names)?;
        }
    }
    Ok(())
}
fn bind<'a>(n: &'a Node, key: &str, names: &mut Names<'a>) -> Result<()> {
    for (name, v) in n.members(key)? {
        expr(v, names)?;
        names.insert(name);
    }
    Ok(())
}
fn coords(n: &Node, size: usize, names: &Names) -> Result<()> {
    let v = n.arr()?;
    if v.len() != size {
        return Err(Invalid);
    }
    for x in v {
        expr(x, names)?;
    }
    Ok(())
}
fn stops(n: &Node, names: &Names) -> Result<()> {
    for pair in n.key("stops")?.arr()? {
        coords(pair, 2, names)?;
    }
    Ok(())
}
fn paint(n: &Node, names: &Names, warp: bool) -> Result<()> {
    if matches!(n, Node::Null) {
        return Ok(());
    }
    if let Node::Object(items) = n {
        let [(kind, grad)] = items.as_slice() else {
            return Err(Invalid);
        };
        match kind.as_str() {
            "linear" => {
                for k in ["p0", "p1"] {
                    coords(grad.key(k)?, 2, names)?;
                }
            }
            "radial" => {
                coords(grad.key("c")?, 2, names)?;
                fields(grad, "r", "", names)?;
                if let Some(f) = grad.get("f") {
                    coords(f, 2, names)?;
                }
            }
            "across" if warp => (),
            _ => return Err(Invalid),
        }
        stops(grad, names)
    } else {
        expr(n, names)
    }
}
fn rail(n: &Node, names: &Names) -> Result<()> {
    fields(n, "stroke", "start end w alpha step", names)?;
    let mut local = names.clone();
    local.extend(["t", "u", "mv"]);
    bind(n, "sample", &mut local)?;
    fields(n, "d", "", &local)
}
fn layers<'a>(items: &'a [Node], names: &Names<'a>, warp: bool, sorted: bool) -> Result<()> {
    for n in items {
        fields(n, "", if sorted { "order when" } else { "when" }, names)?;
        if let Some(group) = n.get("group") {
            group.obj()?;
            for k in ["translate", "scale"] {
                if let Some(p) = group.get(k) {
                    coords(p, 2, names)?;
                }
            }
            if warp && (group.get("shift").is_some() || group.get("offset").is_some()) {
                return Err(Invalid);
            }
            fields(group, "", "rotate shift offset", names)?;
            if !matches!(
                group.get("rot").map_or(Ok("local"), Node::text)?,
                "local" | "fixed"
            ) {
                return Err(Invalid);
            }
            let mut local = names.clone();
            bind(n, "let", &mut local)?;
            layers(n.key("layers")?.arr()?, &local, warp, n.flag("sort"))?;
            continue;
        }
        let shape = n.word("shape")?;
        if shape == "rail" && !warp {
            rail(n, names)?;
            continue;
        }
        let keys = match shape {
            "circle" => "x y r",
            "ellipse" => "x y rx ry",
            "rect" => "x y w2 h",
            "line" => "x1 y1 x2 y2",
            "cell" if warp => "",
            "cell_edge" if warp => "d in",
            "speckle" if warp => "n r",
            "polyline" | "spine_line" if !warp || shape == "polyline" => {
                for p in n.key("pts")?.arr()? {
                    coords(p, if shape == "polyline" { 2 } else { 3 }, names)?;
                }
                ""
            }
            "path" => {
                let path = n.key("path")?.arr()?;
                for (i, cmd) in path.iter().enumerate() {
                    let (op, args) = cmd.arr()?.split_first().ok_or(Invalid)?;
                    let op = op.text()?;
                    if i == 0 && op != "M"
                        || args.len()
                            != match op {
                                "M" | "L" => 2,
                                "C" => 6,
                                "Z" => 0,
                                _ => return Err(Invalid),
                            }
                    {
                        return Err(Invalid);
                    }
                    for arg in args {
                        expr(arg, names)?;
                    }
                }
                if path.is_empty() {
                    return Err(Invalid);
                }
                ""
            }
            _ => return Err(Invalid),
        };
        fields(n, keys, "w alpha", names)?;
        if shape == "rect" {
            fields(n, "", "r", names)?;
        }
        if let Some(stroke) = n.get("stroke").filter(|v| !matches!(v, Node::Null)) {
            expr(stroke, names)?;
        }
        if let Some(fill) = n.get("fill") {
            paint(fill, names, warp)?;
        }
    }
    Ok(())
}
fn lib_name(n: &Node) -> Result<&str> {
    n.text().or_else(|_| n.word("lib"))
}
pub(super) fn entry(n: &Node) -> Result<u64> {
    let kind = u64::try_from(n.key("kind")?.literal_int()?).map_err(|_| Invalid)?;
    if n.key("v")?.literal_int()? != 1 || n.word("tier")? != "recipe" {
        return Err(Invalid);
    }
    n.word("name")?;
    n.key("controls")?.obj()?;
    let mut names = Names::from([
        "P", "S", "W", "GAP", "SD", "KIND", "L", "origin", "period", "mv", "phase",
    ]);
    for (name, spec) in n.members("ramps")? {
        material(lib_name(spec)?)?;
        names.insert(name);
    }
    bind(n, "let", &mut names)?;
    for cr in n.items("carrier")?.iter().chain(n.items("carrier_top")?) {
        match cr.word("type")? {
            "stroke" => rail(cr, &names)?,
            "ribbon" => {
                let mut local = names.clone();
                local.insert("t");
                fields(cr, "d0 d1", "", &local)?;
                fields(cr, "step", "", &names)?;
                coords(cr.key("gradient")?, 2, &names)?;
                stops(cr, &names)?;
            }
            "stripe" => fields(cr, "every dx d0 d1 w fill", "alpha shift", &names)?,
            "band" => fields(cr, "d0 d1 fill", "alpha", &names)?,
            "edges" => {
                fields(cr, "stroke w", "", &names)?;
                for d in cr.key("d")?.arr()? {
                    expr(d, &names)?;
                }
            }
            "sag" => fields(cr, "depth w ramp", "", &names)?,
            "rope3" => fields(cr, "pitch w ramp", "amplitude phase", &names)?,
            _ => return Err(Invalid),
        }
    }
    match n.items("detours")? {
        [] => (),
        [d] if d.word("curve")? == "overhand" => fields(d, "size every", "", &names)?,
        _ => return Err(Invalid),
    }
    for u in n.items("units")? {
        let mut local = names.clone();
        fields(u, "", "every rows", &local)?;
        let warp = match u.get("space").map_or(Ok("rigid"), Node::text)? {
            "rigid" => false,
            "warp" => true,
            _ => return Err(Invalid),
        };
        if !matches!(
            u.get("rot").map_or(Ok("tangent"), Node::text)?,
            "tangent" | "fixed"
        ) {
            return Err(Invalid);
        }
        if warp {
            u.key("rows")?.number()?.int()?;
            u.key("stagger")?.number()?;
            fields(u, "d0 d1 gap", "", &local)?;
        } else {
            local.insert("row");
            fields(u, "", "at from until phase", &local)?;
        }
        local.extend(["j", "k", "r1", "r2", "r3", "r4"]);
        for (role, spec) in n.members("cycles")? {
            cycle(lib_name(spec)?)?;
            fields(spec, "", "index", &local)?;
            local.insert(role);
        }
        if !warp {
            local.extend(["s", "next_visible"]);
        }
        bind(u, "let", &mut local)?;
        if !warp {
            fields(u, "", "shift offset advance", &local)?;
        }
        layers(u.key("layers")?.arr()?, &local, warp, false)?;
    }
    if ["units", "carrier", "carrier_top"]
        .iter()
        .all(|k| n.items(k).is_ok_and(|v| v.is_empty()))
    {
        return Err(Invalid);
    }
    Ok(kind)
}
