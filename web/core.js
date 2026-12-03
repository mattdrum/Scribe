/** Shared loader for the preview WASM module. */

export const PALETTE = [
  "#000000", "#ffffff", "#808080", "#c0c0c0",
  "#ff0000", "#800000", "#ffff00", "#808000",
  "#00ff00", "#008000", "#00ffff", "#008080",
  "#0000ff", "#000080", "#ff00ff", "#800080",
];

let corePromise = null;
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

export function downloadBytes(name, bytes, type = "application/vnd.scribe") {
  const blob = new Blob([bytes], { type });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}

export function formatBytes(n) {
  return Number(n).toLocaleString("en-US") + " bytes";
}
