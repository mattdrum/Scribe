/** Shared loader for the preview WASM module. */

export const PALETTE = [
  "#000000", "#ffffff", "#808080", "#c0c0c0",
  "#ff0000", "#800000", "#ffff00", "#808000",
  "#00ff00", "#008000", "#00ffff", "#008080",
  "#0000ff", "#000080", "#ff00ff", "#800080",
];

const BASENAME = "https://raw.githubusercontent.com/mattdrum/Scribe/main/scribe/lib/ne_basemap.neb";

let corePromise = null;
let basemapPromise = null;

export function loadCore() {
  if (!corePromise) {
    corePromise = (async () => {
      const mod = await import("./pkg/scribe_preview.js");
      await mod.default();
      return mod;
    })().catch((err) => {
      corePromise = null;
      throw err;
    });
  }
  return corePromise;
}

export function paint(canvas, frame) {
  const rgba = frame.rgba;
  const w = frame.width;
  const h = frame.height;
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  const img = new ImageData(new Uint8ClampedArray(rgba), w, h);
  ctx.putImageData(img, 0, 0);
  return { w, h };
}

export function noticesOf(frame) {
  try {
    const list = JSON.parse(frame.notices || "[]");
    return Array.isArray(list) ? list : [];
  } catch (_) {
    return [];
  }
}

export function creditsOf(frame) {
  try {
    const list = JSON.parse(frame.credits || "[]");
    return Array.isArray(list) ? list.filter(Boolean) : [];
  } catch (_) {
    return [];
  }
}

export function showCredit(node, lines) {
  if (!node) return;
  const text = (lines || []).filter(Boolean).join(" · ");
  node.textContent = text;
  node.hidden = !text;
}

export function needsBasemap(doc) {
  for (const chunk of doc.chunks || []) {
    for (const op of chunk.ops || []) {
      if (op && op[0] === "MAPVIEW" && (Number(op[9]) & 15) === 2) return true;
    }
  }
  return false;
}

/** Fetch the Natural Earth pack once. About 3.8 MB, and only when a file asks for it. */
export function loadBasemap(api, onStatus) {
  if (!basemapPromise) {
    basemapPromise = (async () => {
      if (onStatus) onStatus("Loading Natural Earth land (about 3.8 MB)…");
      const res = await fetch(BASENAME);
      if (!res.ok) throw new Error("Natural Earth basemap HTTP " + res.status);
      const bytes = new Uint8Array(await res.arrayBuffer());
      api.set_basemap(bytes);
      if (onStatus) onStatus("Natural Earth land is loaded.");
      return bytes.length;
    })().catch((err) => {
      basemapPromise = null;
      throw err;
    });
  }
  return basemapPromise;
}

export function downloadBytes(name, bytes) {
  const blob = new Blob([bytes], { type: "application/vnd.scribe" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}

export function formatBytes(n) {
  return Number(n).toLocaleString("en-US") + " bytes";
}
