//! Reading order and sender-authored descriptions for SVG exports and the web view.
use serde_json::Value;
#[derive(Default)]
struct Item {
    op: Value,
    role: u64,
    order: Option<u64>,
    text: String,
    children: Vec<Item>,
}
fn implied(op: &Value) -> String {
    let name = op[0].as_str().unwrap_or("Figure");
    match name {
        "TEXT" => op[2].as_str().unwrap_or("").to_string(),
        "CHARTX" => op[2]["text"]["title"]
            .as_str()
            .unwrap_or("Chart")
            .to_string(),
        "DIAGRAM" => crate::encode::hex_bytes(&op[2])
            .ok()
            .and_then(|b| crate::diagram::summary(&b).ok())
            .map(|v| v.join(". "))
            .unwrap_or_else(|| "Diagram".into()),
        "MATH" => op[2]["fallback"]
            .as_str()
            .map(str::to_owned)
            .or_else(|| {
                crate::encode::hex_bytes(&op[3])
                    .ok()
                    .and_then(|b| crate::mathop::linear(&b).ok())
            })
            .unwrap_or_else(|| "Equation".into()),
        "PRIM" => op[3]["text"]
            .as_str()
            .map(str::to_owned)
            .unwrap_or_else(|| format!("Widget {}", op[1])),
        _ => name.to_lowercase(),
    }
}
pub(crate) fn descriptions(ops: &[Value]) -> Vec<String> {
    let mut items: Vec<Item> = vec![];
    let mut groups = vec![];
    let mut prev = false;
    let mut count = 0;
    for op in ops {
        match op[0].as_str().unwrap_or("") {
            "ALT" => {
                count += 1;
                if !prev || count > 256 {
                    continue;
                }
                if let Some(last) = items.last_mut() {
                    last.role = op[1].as_u64().unwrap_or(0);
                    last.order = op[2].as_u64();
                    last.text = op[3].as_str().unwrap_or("").to_owned();
                }
            }
            "PUSH" | "OBJ" => {
                groups.push(items.len());
                prev = false;
            }
            "POP" | "ENDOBJ" => {
                if let Some(i) = groups.pop() {
                    let children = items.split_off(i);
                    items.push(Item {
                        op: serde_json::json!(["group"]),
                        children,
                        ..Default::default()
                    });
                    prev = true;
                } else {
                    prev = false;
                }
            }
            "TEXT" | "CHART" | "CHARTX" | "PRIM" | "MATH" | "DIAGRAM" | "USE" | "POLYGON"
            | "POLYLINE" | "RECT" | "RRECT" | "CIRCLE" | "ELLIPSE" | "QR" | "IMAGE" | "TABLE"
            | "ARC" | "PIE" | "LINE" => {
                items.push(Item {
                    op: op.clone(),
                    ..Default::default()
                });
                prev = true;
            }
            _ => prev = false,
        }
    }
    let mut ordered = Vec::new();
    // Iterative flattening also bounds stack use for long flat push/pop streams.
    let mut todo: Vec<_> = items.into_iter().rev().collect();
    while let Some(item) = todo.pop() {
        if item.role == 4 {
            continue;
        }
        if item.text.is_empty()
            && item.role == 0
            && item.order.is_none()
            && !item.children.is_empty()
        {
            todo.extend(item.children.into_iter().rev());
            continue;
        }
        ordered.push((
            item.order,
            if item.text.is_empty() {
                implied(&item.op)
            } else {
                item.text
            },
        ));
    }
    ordered.sort_by_key(|(o, _)| o.unwrap_or(256));
    ordered.into_iter().map(|(_, s)| s).collect()
}
