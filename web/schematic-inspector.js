// These rows describe the binary SCHEM command. They never become document operations.
const cache = new WeakMap();

function enclosing(bounds) {
  return bounds.reduce(([l,t,r,b], box) =>
    [Math.min(l,box[0]), Math.min(t,box[1]), Math.max(r,box[2]), Math.max(b,box[3])],
  [Infinity, Infinity, -Infinity, -Infinity]);
}

export function schematicRows(roots, api, hidden) {
  const groups = new Map(), details = new Map(), sources = new Map();
  for (const chunk of roots) {
    let ordinal = 0;
    function visit(nodes, omitted = false) {
      for (const node of nodes) {
        // filterHidden removes complete top-level command spans before encoding.
        const skipped = omitted || (!node.id.includes(".b") && hidden.has(node.id));
        if (node.op[0] !== "SCHEM") { visit(node.children || [], skipped); continue; }
        let scene = cache.get(node.op);
        if (!scene) {
          try { scene = JSON.parse(api.schematic_info(node.op[1].$hex)); }
          catch { scene = { parts: [], nets: [] }; }
          cache.set(node.op, scene);
        }
        const parts = scene.parts.map((part, i) => ({
          id: node.id + "/part/" + i, name: part.reference || part.kind || "Part " + (i + 1),
          args: [part.reference ? part.kind : part.grid.join(", "), part.value].filter(Boolean).join(" · "),
          kind: "component", data: part, placements: [],
        }));
        const children = [...parts];
        for (const [i, net] of scene.nets.entries()) {
          const pins = net.pins.map(({part, pin}) => parts[part].name + "." + pin);
          children.push({id: node.id + "/net/" + i, name: net.name || "Net " + (i + 1),
            args: pins.join(", "), kind: "net", data: net});
        }
        for (const row of children) details.set(row.id, row);
        const group = {scene, children, parts, box: null};
        groups.set(node.id, group);
        if (!skipped) sources.set(chunk.chunk + "/" + ordinal++, group);
      }
    }
    visit(chunk.children);
  }
  return {groups, details, sources, targets: []};
}

export function placeSchematics(index, rendered) {
  const {groups, sources, targets} = index;
  targets.length = 0;
  for (const group of groups.values()) {
    group.box = null;
    for (const row of group.parts) row.placements.length = 0;
  }
  for (const part of rendered) {
    const group = sources.get(part.source?.join("/"));
    const row = group?.parts[part.index];
    if (!row) continue;
    const placement = {id: row.id, instance: row.placements.length, box: part.bounds, labels: part.labels, data: part};
    row.placements.push(placement);
    targets.push(placement);
    group.box = group.box ? enclosing([group.box, part.bounds]) : part.bounds;
  }
}

// Prefer a direct symbol hit, then the printed label, then a padded touch target.
// Within each category choose the nearest body, breaking ties in drawing order.
export function partAt(targets, x, y) {
  let best = null, rank = Infinity;
  const distance = ([l,t,r,b]) => Math.hypot(Math.max(l-x, 0, x-r), Math.max(t-y, 0, y-b));
  for (const part of targets) {
    const d = distance(part.box);
    const score = d === 0 ? 0 : part.labels.some(b => distance(b) === 0) ? 1 + d / (1+d) : d <= 12 ? 2 + d : Infinity;
    if (score < Infinity && score <= rank) { best = part; rank = score; }
  }
  return best;
}

export function describePart(host, row) {
  const p = row.data;
  const fields = row.kind === "net" ? [["Net", row.name], ["Connected pins", row.args || "None"]] :
    [["Reference", p.reference || "Unnumbered"], ["Kind", p.kind], ["Value", p.value || "—"],
     ["Grid X", p.grid[0]], ["Grid Y", p.grid[1]], ["Rotation", p.rotation + "°"], ["Mirrored", p.mirror ? "Yes" : "No"]];
  const list = document.createElement("dl");
  for (const [key, value] of fields) {
    const term = document.createElement("dt"), description = document.createElement("dd");
    term.textContent = key;
    description.textContent = value;
    list.append(term, description);
  }
  host.append(list);
}
