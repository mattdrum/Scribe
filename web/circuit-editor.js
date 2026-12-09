import { appendOps, resolve } from "./model.js";

const el = (id) => document.getElementById("circuit-" + id);
const human = (name) => name.replaceAll("_", " ");

export function editComponent(host, row, commit) {
  const p = row.data,
    form = document.createElement("form");
  function field(name, type, value) {
    const label = document.createElement("label");
    const input = document.createElement(type === "angle" ? "select" : "input");
    if (type === "angle") for (const deg of [0, 90, 180, 270]) input.add(new Option(deg + "°", deg));
    else input.type = type;
    if (type === "checkbox") input.checked = value;
    else input.value = value;
    if (type === "number") {
      input.required = true;
      input.min = -4096;
      input.max = 4096;
    }
    label.append(name, input);
    form.append(label);
    return input;
  }
  const value = field("Edit value", "text", p.value);
  const x = field("Component grid X", "number", p.grid[0]),
    y = field("Component grid Y", "number", p.grid[1]);
  const angle = field("Component rotation", "angle", p.rotation);
  const mirror = field("Mirrored component", "checkbox", p.mirror);
  const flip = field("Alternate component label placement", "checkbox", p.flip);
  const apply = document.createElement("button");
  apply.textContent = "Apply component changes";
  form.append(apply);
  const error = document.createElement("p");
  error.setAttribute("role", "status");
  form.append(error);
  form.onsubmit = (ev) => {
    ev.preventDefault();
    try {
      commit({
        value: value.value,
        grid: [x.valueAsNumber, y.valueAsNumber],
        rotation: Number(angle.value),
        mirror: mirror.checked,
        flip: flip.checked,
      });
    } catch (e) {
      error.textContent = String(e);
    }
  };
  host.append(form);
}

export function circuitEditor(state, { snapshot, refresh, inspectDetail, markTool, drawOverlay, setStatus }) {
  const catalog = JSON.parse(state.api.schematic_palette());
  let active = "",
    firstPin = null;
  function message(text) {
    el("message").textContent = text;
    setStatus(text);
  }
  function run(fn) {
    return () => {
      try {
        fn();
      } catch (e) {
        message(String(e));
      }
    };
  }
  function tool(name) {
    state.tool = name;
    state.draft = null;
    state.points = [];
    markTool();
    drawOverlay();
    if (name === "part" || name === "wire") document.getElementById("view").scrollIntoView({block:"nearest"});
  }
  function listSymbols() {
    const query = el("search").value.trim().toLowerCase();
    const menu = el("symbol"),
      selected = menu.value,
      groups = new Map();
    menu.replaceChildren();
    for (const s of catalog) {
      if (!(human(s.name) + " " + s.name + " " + s.group + " " + s.prefix).toLowerCase().includes(query))
        continue;
      if (!groups.has(s.group)) {
        const group = document.createElement("optgroup");
        group.label = human(s.group);
        groups.set(s.group, group);
        menu.append(group);
      }
      groups.get(s.group).append(new Option(human(s.name), s.id));
    }
    if ([...menu.options].some((o) => o.value === selected)) menu.value = selected;
    el("at").disabled = el("place").disabled = !menu.options.length;
  }
  function group() {
    return state.schematics.groups.get(active);
  }
  function updatePins() {
    const opts = [];
    for (const [i, p] of (group()?.scene.parts || []).entries()) {
      p.pins.forEach((pin, j) =>
        opts.push([p.reference || human(p.kind) + " #" + (i + 1), pin.name || j + 1, i + "," + j])
      );
    }
    for (const id of ["from", "to"]) {
      const select = el(id),
        before = select.value;
      select.replaceChildren(...opts.map(([part, pin, id]) => new Option(part + " · " + pin, id)));
      if (opts.some((o) => o[2] === before)) select.value = before;
      else if (id === "to" && opts.length > 1) select.selectedIndex = 1;
    }
    el("wire").disabled = opts.length < 2;
    connectState();
  }
  function connectState() {
    el("connect").disabled = !el("from").value || !el("to").value || el("from").value === el("to").value;
  }
  function target(id) {
    if (active !== id) {
      active = id;
      firstPin = null;
    }
    el("target").value = active;
    updatePins();
  }
  function update() {
    const ids = [...state.schematics.groups.keys()];
    el("target").replaceChildren(...ids.map((id, i) => new Option("Schematic " + (i + 1) + " · " + id, id)));
    target(ids.includes(active) ? active : ids.at(-1) || "");
  }
  function settings() {
    const [x, y, step] = ["ox", "oy", "step"].map((id) => el(id).valueAsNumber);
    if (
      ![x, y].every((n) => Number.isInteger(n) && Math.abs(n) <= 2147483647) ||
      !Number.isInteger(step) ||
      step < 1 ||
      step > 128
    ) {
      throw Error("Enter whole-number origins and grid spacing from 1 to 128.");
    }
    return { origin: [x, y], step, iec: el("style").value === "IEC" };
  }
  function emptyCircuit() {
    const { origin, step, iec } = settings();
    return state.api.schematic_new(...origin, step, iec);
  }
  function newCircuit(hex) {
    const title = el("title").value.trim();
    if (title)
      appendOps(state.doc, [
        ["TALIGN", 0],
        ["TSIZE", 10],
        ["WIDTH", 2],
        ["TEXT", [8, 18], title],
        ["TALIGN", 0],
        ["TSIZE", 6],
        ["WIDTH", 1],
      ], state.page);
    return appendOps(state.doc, [["SCHEM", { $hex: hex }]], state.page);
  }
  function apply(id, change, selectIndex) {
    const node = resolve(state.doc, id);
    if (!node || node.op[0] !== "SCHEM") throw Error("Select a schematic first.");
    const original = node.op[1].$hex;
    const hex = state.api.schematic_change(original, JSON.stringify(change));
    if (hex === original) {
      message("The component is already up to date.");
      return;
    }
    snapshot();
    node.list[node.index] = ["SCHEM", { $hex: hex }];
    active = id;
    refresh("Schematic updated.");
    if (selectIndex != null) inspectDetail(id + "/part/" + selectIndex);
  }
  function add(at) {
    const val = el("symbol").value;
    if (val === "") throw Error("Choose a library component.");
    const change = {
      action: "add",
      type: Number(val),
      grid: at,
      rotation: Number(el("angle").value),
      mirror: el("mirror").checked,
      flip: el("flip").checked,
      value: el("value").value,
    };
    const n = group()?.parts.length || 0;
    if (!active) {
      // Validate before starting history or creating a drawing command.
      const hex = state.api.schematic_change(emptyCircuit(), JSON.stringify(change));
      snapshot();
      active = newCircuit(hex);
      refresh("Component placed.");
      inspectDetail(active + "/part/0");
    } else apply(active, change, n);
    message(el("symbol").selectedOptions[0].textContent + " placed.");
  }
  function connect(a, b) {
    apply(active, {
      action: "connect",
      from: a.split(",").map(Number),
      to: b.split(",").map(Number),
      name: el("net").value,
    });
    firstPin = null;
    message("Pins connected.");
    drawOverlay();
  }
  function matrix(placement) {
    return new DOMMatrix(placement?.data.matrix || [1, 0, 0, 1, 0, 0]);
  }
  function pinTargets() {
    const result = [],
      g = group();
    if (!g) return result;
    for (const [i, p] of g.parts.entries()) {
      for (const placement of p.placements) {
        const m = matrix(placement);
        p.data.pins.forEach((pin, j) => {
          const [gx, gy] = pin.grid,
            [ox, oy] = g.scene.origin;
          const pos = m.transformPoint(new DOMPoint(ox + gx * g.scene.step, oy + gy * g.scene.step));
          result.push({ x: pos.x, y: pos.y, key: i + "," + j });
        });
      }
    }
    return result;
  }
  function visibleCentreGrid() {
    const svg = document.querySelector("#picture svg"), view = document.getElementById("view").getBoundingClientRect();
    if (!svg) return [8, 8];
    const r = svg.getBoundingClientRect();
    const cx = (Math.max(r.left, view.left) + Math.min(r.right, view.right)) / 2, cy = (Math.max(r.top, view.top) + Math.min(r.bottom, view.bottom)) / 2;
    const w = Number(svg.getAttribute("width")) || r.width, h = Number(svg.getAttribute("height")) || r.height;
    const pt = [((cx - r.left) / r.width) * w, ((cy - r.top) / r.height) * h];
    const g = group(), scene = g?.scene || settings();
    const p = matrix(g?.parts[0]?.placements[state.placement || 0]).inverse().transformPoint(new DOMPoint(...pt));
    return [Math.round((p.x - scene.origin[0]) / scene.step), Math.round((p.y - scene.origin[1]) / scene.step)];
  }
  function canvasClick(pt) {
    try {
      if (state.tool === "part") {
        const g = group(),
          scene = g?.scene || settings();
        const placement = g?.parts[0]?.placements[state.placement || 0];
        const p = matrix(placement)
          .inverse()
          .transformPoint(new DOMPoint(...pt));
        add([
          Math.round((p.x - scene.origin[0]) / scene.step),
          Math.round((p.y - scene.origin[1]) / scene.step),
        ]);
        // The part tool stays on until Escape, like the other placement tools.
      } else {
        const pins = pinTargets()
          .map((pin) => ({ ...pin, distance: Math.hypot(pin.x - pt[0], pin.y - pt[1]) }))
          .sort((a, b) => a.distance - b.distance);
        if (!pins.length || pins[0].distance > 9 / state.mapZoom) throw Error("Tap a highlighted pin.");
        const key = pins[0].key;
        if (firstPin) {
          connect(firstPin, key);
          tool("select");
        } else {
          firstPin = key;
          el("from").value = key;
          message("Tap the second pin.");
          drawOverlay();
        }
      }
    } catch (e) {
      message(String(e));
    }
  }
  function move(gesture, pt, commit) {
    const row = state.schematics.details.get(gesture.hit.id);
    if (!row) return;
    const transform = matrix(gesture.hit);
    const inverse = transform.inverse();
    const start = inverse.transformPoint(new DOMPoint(...gesture.origin));
    const now = inverse.transformPoint(new DOMPoint(...pt));
    const step = group().scene.step;
    const dx = Math.round((now.x - start.x) / step),
      dy = Math.round((now.y - start.y) / step);
    if (commit) {
      if (dx || dy) run(() => edit(row.id, { grid: [row.data.grid[0] + dx, row.data.grid[1] + dy] }))();
      drawOverlay();
      return;
    }
    const offset = new DOMPoint(dx * step, dy * step, 0, 0).matrixTransform(transform);
    gesture.offset = [offset.x, offset.y];
    drawOverlay();
  }
  function edit(id, change) {
    const [parent, , index] = id.split("/");
    apply(parent, { action: "edit", index: Number(index), ...change }, Number(index));
  }
  function shortcut(key) {
    const row = state.schematics.details.get(state.inspected);
    if (!row || row.kind !== "component" || state.viewOnly) return false;
    const {
      grid: [x, y],
      rotation,
      mirror,
    } = row.data;
    const changes = {
      ArrowLeft: { grid: [x - 1, y] },
      ArrowRight: { grid: [x + 1, y] },
      ArrowUp: { grid: [x, y - 1] },
      ArrowDown: { grid: [x, y + 1] },
      r: { rotation: (rotation + 90) % 360 },
      m: { mirror: !mirror },
    };
    if (!Object.hasOwn(changes, key)) return false;
    run(() => edit(row.id, changes[key]))();
    return true;
  }
  el("new").onclick = run(() => {
    const hex = emptyCircuit();
    snapshot();
    active = newCircuit(hex);
    refresh("Schematic added.");
    message("Choose a component to place.");
  });
  // Blank grid fields mean the centre of the visible canvas.
  el("at").onclick = run(() => add(el("x").value !== "" && el("y").value !== "" ? [el("x").valueAsNumber, el("y").valueAsNumber] : visibleCentreGrid()));
  el("place").onclick = () => {
    tool("part");
    message("Tap the picture to place the component.");
  };
  el("wire").onclick = () => {
    firstPin = null;
    tool("wire");
    message("Tap the first highlighted pin.");
  };
  el("connect").onclick = run(() => connect(el("from").value, el("to").value));
  el("from").onchange = el("to").onchange = connectState;
  el("search").oninput = listSymbols;
  el("target").onchange = () => {
    target(el("target").value);
    drawOverlay();
  };
  listSymbols();
  const categories = new Map();
  for (const s of catalog) {
    if (!categories.has(s.group)) categories.set(s.group, []);
    categories.get(s.group).push([s.id, human(s.name)]);
  }
  return {
    refresh: update,
    target,
    canvasClick,
    edit,
    move,
    shortcut,
    sections: [...categories],
    choose(id) {
      el("tools").open = true;
      el("search").value = "";
      listSymbols();
      el("symbol").value = String(id);
      tool("part");
      message("Tap the picture to place " + el("symbol").selectedOptions[0].textContent + ".");
    },
    reset() {
      active = "";
      firstPin = null;
      if (["wire", "part"].includes(state.tool)) state.tool = "select";
    },
    drawPins(shapes) {
      for (const p of pinTargets())
        shapes.push(
          '<circle cx="' +
            p.x +
            '" cy="' +
            p.y +
            '" r="3" class="wire-pin' +
            (p.key === firstPin ? " picked" : "") +
            '"/>'
        );
    },
  };
}
