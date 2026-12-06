import { fitStroke, wrap, dist } from "./fit.mjs";
import { recognize } from "./recognize.mjs";
import { traceRegion } from "./bucket.mjs";
import { corpus } from "./corpus.mjs";
import { benchmark, strokeDoc } from "./bench.mjs";

export function openFreehand({
  encode,
  render,
  background,
  width,
  height,
  accept,
  undo,
}) {
  const dialog = document.createElement("dialog");
  dialog.className = "freehand-study";
  dialog.innerHTML = `<header><h2>Freehand study</h2><button data-k="close">Close</button></header>
 <div class="fh-controls"><label>Tool <select data-k="tool"><option>Pen</option><option>Bucket fill</option></select></label>
 <label><input type="checkbox" data-k="multi"> Group pen strokes</label><label><input type="checkbox" data-k="snap"> Suggest shapes</label>
 <label>Example <select data-k="example"><option value="">Draw on card</option></select></label></div>
 <svg data-k="stage" role="img" aria-label="Draw a stroke or tap an enclosed region" xmlns="http://www.w3.org/2000/svg"><g data-k="base"></g><g data-k="fit"></g><g data-k="raw"></g><g data-k="suggestion"></g></svg>
 <div class="fh-controls"><label>Tolerance <input data-k="tol" type="range" min="1" max="10" step=".25" value="2"><output data-k="tolOut">2 grid units</output></label>
 <label>Simplify <select data-k="method"><option>RDP</option><option>VW</option></select></label>
 <label>Fill <select data-k="fill"><option value="13">Blue</option><option value="5">Red</option><option value="1">Black</option></select></label></div>
 <p data-k="metrics" aria-live="polite">Draw a stroke to fit it.</p><p data-k="offer"></p>
 <div class="fh-controls"><button data-k="keep" disabled>Accept curve</button><button data-k="shape" hidden>Keep shape</button><button data-k="undo" disabled>Undo accepted stroke</button></div>
 <details><summary>Phone benchmark</summary><p>Runs both simplifiers and the fixed recognition corpus with the packaged encoder on this device.</p><button data-k="bench">Run benchmark</button><p data-k="progress"></p><textarea data-k="report" hidden readonly aria-label="Benchmark JSON"></textarea><button data-k="save" hidden>Save benchmark JSON</button></details>`;
  document.body.append(dialog);
  const el = (k) => dialog.querySelector('[data-k="' + k + '"]');
  const ns = "http://www.w3.org/2000/svg",
    stage = el("stage");
  stage.setAttribute("viewBox", `0 0 ${width} ${height}`);
  let strokes = [],
    closed = [],
    bucket = false,
    active = null,
    fitOps = null,
    snap = null,
    timer = 0,
    commits = 0,
    result = null,
    epoch = 0,
    running = false;
  const size = (ops) => encode(strokeDoc(ops)).length;
  el("snap").checked = localStorage.getItem("freehand-snap") === "on";
  corpus.forEach((c, i) => el("example").add(new Option(c.name, String(i))));
  function svgFor(str) {
    const parsed = new DOMParser().parseFromString(
      str,
      "image/svg+xml",
    ).documentElement;
    if (parsed.localName !== "svg") throw Error("Preview unavailable.");
    return parsed;
  }
  function underlay() {
    el("base").replaceChildren(...svgFor(background()).children);
  }
  function rawInk() {
    const group = el("raw");
    group.replaceChildren();
    for (const stroke of strokes) {
      const p = document.createElementNS(ns, "polyline");
      p.setAttribute("points", stroke.map((s) => s.xy.join(",")).join(" "));
      p.setAttribute("fill", "none");
      p.setAttribute("stroke", "#73808a");
      p.setAttribute("opacity", ".6");
      p.setAttribute("stroke-width", Math.max(2, width / 180));
      group.append(p);
    }
  }
  function styled(ops) {
    return ops.map((op) =>
      op[0] === "FILL" && op[1] ? ["FILL", Number(el("fill").value)] : op,
    );
  }
  function proof(group, ops, ghost) {
    const out = el(group);
    out.replaceChildren();
    if (!ops) return;
    const svg = svgFor(render(ops));
    svg.querySelector('rect[width="100%"]')?.remove();
    const paper = svg.querySelector("path");
    if (
      paper?.getAttribute("d") ===
        `M0 0L${width} 0L${width} ${height}L0 ${height}Z` &&
      paper.getAttribute("stroke") === "none"
    )
      paper.remove();
    if (ghost)
      for (const n of svg.querySelectorAll("[stroke],[fill]")) {
        if (n.hasAttribute("stroke") && n.getAttribute("stroke") !== "none") {
          n.setAttribute("stroke", "#ae4b0a");
          n.setAttribute("stroke-dasharray", "5 3");
          n.setAttribute("stroke-width", "2.5");
        }
        if (n.hasAttribute("fill") && n.getAttribute("fill") !== "none")
          n.setAttribute("fill", "#df8d36");
      }
    out.setAttribute("opacity", ghost ? ".65" : ".85");
    out.append(...svg.children);
  }
  function compute() {
    window.clearTimeout(timer);
    fitOps = null;
    snap = null;
    el("keep").disabled = true;
    el("shape").hidden = true;
    el("tolOut").textContent = el("tol").value + " grid units";
    proof("fit");
    proof("suggestion");
    el("offer").textContent = "";
    if (!strokes.length) {
      el("metrics").textContent = "Draw a stroke to fit it.";
      return;
    }
    try {
      const points = strokes.map((s) => s.map((p) => p.xy));
      if (points.some((p) => p.length < 2)) return;
      const canSnap = !bucket && el("snap").checked;
      if (canSnap)
        snap = recognize(points, closed.length > 0 && closed.every(Boolean));
      const fits = points.map((p, i) =>
        fitStroke(p, {
          closed: closed[i],
          method: el("method").value,
          tolerance: +el("tol").value,
          size,
        }),
      );
      if (fits.some((f) => !f.best))
        throw Error(
          "No quantized curve meets this tolerance. Increase it or redraw.",
        );
      // Group paths with different fill semantics separately. Bucket holes share a single even-odd fill.
      const ops = bucket
        ? wrap(
            fits.map((f) => f.best.ops),
            true,
          )
        : fits.flatMap((f, i) => wrap([f.best.ops], closed[i]));
      fitOps = styled(ops);
      proof("fit", fitOps);
      el("keep").disabled = false;
      const bounds = fits.map((f) => f.best.bound),
        pointsN = points.reduce((n, p) => n + p.length, 0);
      el("metrics").textContent =
        `${size(fitOps)} B fitted · max error ≤ ${Math.max(...bounds).toFixed(2)} grid units · ${pointsN} captured points · ${[...new Set(fits.map((f) => f.best.family))].join(" / ")}`;
      if (snap?.offered) {
        snap.ops = styled(snap.ops);
        proof("suggestion", snap.ops, true);
        el("shape").hidden = false;
        el("offer").textContent =
          `Suggested ${snap.label} · ${size(snap.ops)} B · dashed ghost`;
        el("keep").textContent = "Keep my drawing";
      } else {
        el("keep").textContent = "Accept curve";
        el("offer").textContent = canSnap ? "No confident shape match." : "";
      }
    } catch (e) {
      el("metrics").textContent = e.message;
    }
  }
  function invalidate() {
    fitOps = null;
    snap = null;
    el("keep").disabled = true;
    el("shape").hidden = true;
  }
  function schedule() {
    invalidate();
    clearTimeout(timer);
    timer = setTimeout(compute, 80);
  }
  function point(e) {
    const r = stage.getScreenCTM();
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(r.inverse());
    return {
      xy: [
        Math.max(0, Math.min(width, p.x)),
        Math.max(0, Math.min(height, p.y)),
      ],
      pressure: e.pressure,
      t: e.timeStamp,
    };
  }
  let dropped = false;
  function collect(e) {
    if (!active || active.id !== e.pointerId || dropped) return;
    for (const ev of [...(e.getCoalescedEvents?.() || []), e]) {
      if (active.samples.length >= 4096) {
        dropped = true;
        break;
      }
      active.samples.push(point(ev));
    }
    rawInk();
  }
  async function bucketAt(p) {
    const token = ++epoch,
      scale = Math.min(1, 512 / Math.max(width, height)),
      canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(width * scale));
    canvas.height = Math.max(1, Math.round(height * scale));
    const img = new Image();
    img.src =
      "data:image/svg+xml;charset=utf-8," + encodeURIComponent(background());
    await img.decode();
    if (token !== epoch || !dialog.open) return;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    const [sx, sy] = [canvas.width / width, canvas.height / height];
    const rings = traceRegion(
      ctx.getImageData(0, 0, canvas.width, canvas.height),
      p[0] * sx,
      p[1] * sy,
    );
    strokes = rings.map((r) => r.map(([x, y]) => ({ xy: [x / sx, y / sy] })));
    closed = strokes.map(() => true);
    bucket = true;
    rawInk();
    compute();
  }
  stage.onpointerdown = (e) => {
    if (active || running) return;
    clearTimeout(timer);
    e.preventDefault();
    ++epoch;
    if (el("tool").value === "Bucket fill") {
      invalidate();
      proof("fit");
      proof("suggestion");
      bucketAt(point(e).xy).catch(
        (err) => (el("metrics").textContent = err.message),
      );
      return;
    }
    if (!el("multi").checked || bucket) {
      strokes = [];
      closed = [];
    }
    bucket = false;
    dropped = false;
    const samples = [];
    strokes.push(samples);
    closed.push(false);
    active = { id: e.pointerId, samples };
    el("keep").disabled = true;
    el("shape").hidden = true;
    proof("fit");
    proof("suggestion");
    stage.setPointerCapture(e.pointerId);
    collect(e);
  };
  stage.onpointermove = collect;
  stage.onpointerup = (e) => {
    if (!active || e.pointerId !== active.id) return;
    collect(e);
    const p = active.samples;
    active = null;
    if (dropped) {
      strokes.pop();
      closed.pop();
      rawInk();
      compute();
      el("metrics").textContent =
        "Stroke exceeds the 4,096-sample study limit.";
      return;
    }
    const length = p.slice(1).reduce((n, v, i) => n + dist(v.xy, p[i].xy), 0);
    closed[closed.length - 1] =
      p.length >= 4 &&
      length > 12 &&
      dist(p[0].xy, p.at(-1).xy) <=
        Math.max(
          1.5,
          Math.min(length * 0.045, Math.max(width, height) * 0.025),
        );
    compute();
  };
  stage.onpointercancel = () => {
    if (active) {
      strokes.pop();
      closed.pop();
      active = null;
      rawInk();
      compute();
    }
  };
  el("tol").oninput = schedule;
  el("method").onchange = compute;
  el("fill").onchange = compute;
  el("snap").onchange = () => {
    localStorage.setItem("freehand-snap", el("snap").checked ? "on" : "off");
    compute();
  };
  el("example").onchange = () => {
    ++epoch;
    const v = el("example").value;
    bucket = false;
    if (v === "") {
      strokes = [];
      closed = [];
    } else {
      const c = corpus[+v];
      strokes = [
        c.points.map((p, i) => ({
          xy: [(p[0] * width) / 320, (p[1] * height) / 200],
          t: i * 8,
          pressure: 0.5,
        })),
      ];
      closed = [c.closed];
    }
    rawInk();
    compute();
  };
  async function apply(ops) {
    if (!ops || running) return;
    running = true;
    try {
      if (!(await accept(ops))) return;
      commits++;
      strokes = [];
      closed = [];
      underlay();
      rawInk();
      compute();
      el("metrics").textContent = "Accepted into the current SCRIBE document.";
      el("undo").disabled = false;
    } finally {
      running = false;
    }
  }
  el("keep").onclick = () => apply(fitOps);
  el("shape").onclick = () => apply(snap?.offered ? snap.ops : null);
  el("undo").onclick = () => {
    if (!commits) return;
    undo();
    commits--;
    el("undo").disabled = !commits;
    underlay();
  };
  el("bench").onclick = async () => {
    el("bench").disabled = true;
    try {
      const human = await (
        await fetch(new URL("./gesture-evaluation.json", import.meta.url))
      ).json();
      result = await benchmark(
        encode,
        human,
        (t) => (el("progress").textContent = t),
      );
      el("progress").textContent = "Complete · timings from this device";
      el("report").value = JSON.stringify(result, null, 2);
      el("report").hidden = el("save").hidden = false;
    } catch (e) {
      el("progress").textContent = e.message;
    } finally {
      el("bench").disabled = false;
    }
  };
  el("save").onclick = async () => {
    const name = "freehand-benchmark.json";
    const json = JSON.stringify(result, null, 2);
    if (
      window.__TAURI_INTERNALS__?.invoke &&
      /Android/i.test(navigator.userAgent)
    ) {
      const bytes = new TextEncoder().encode(json);
      let binary = "";
      for (let i = 0; i < bytes.length; i += 8192)
        binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
      el("save").disabled = true;
      try {
        const saved = await window.__TAURI_INTERNALS__.invoke(
          "save_android_document",
          { name, bytes: btoa(binary) },
        );
        el("progress").textContent = saved
          ? "Saved benchmark JSON."
          : "Save cancelled.";
      } catch (error) {
        el("progress").textContent = error.message || String(error);
      } finally {
        el("save").disabled = false;
      }
      return;
    }
    const u = URL.createObjectURL(
      new Blob([json], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = u;
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(u), 1000);
  };
  el("close").onclick = () => dialog.close();
  dialog.onclose = () => {
    ++epoch;
    clearTimeout(timer);
    dialog.remove();
    strokes = [];
  };
  dialog.onkeydown = (e) => e.stopPropagation();
  dialog.showModal();
  underlay();
}
