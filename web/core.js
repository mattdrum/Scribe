import {mapStyle} from "./map-types.js";
/** Shared loader for the preview WASM module. */

import { onlineFirst } from "./maps.js";

export const PALETTE = [
  "#000000", "#ffffff", "#808080", "#c0c0c0",
  "#ff0000", "#800000", "#ffff00", "#808000",
  "#00ff00", "#008000", "#00ffff", "#008080",
  "#0000ff", "#000080", "#ff00ff", "#800080",
];

let corePromise = null;
let basemapPromise = null;
let basemapPin = null;

async function pin() {
  if (!basemapPin) {
    const res = await fetch("basemap.json");
    if (!res.ok) throw new Error("basemap pin missing");
    basemapPin = await res.json();
  }
  return basemapPin;
}

async function sha256(bytes) {
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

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

export function needsBasemap(doc) {
  for (const chunk of doc.chunks || []) {
    for (const op of chunk.ops || []) {
      if (op && op[0] === "MAPVIEW" && (mapStyle(op).base & 15) === 2) return true;
    }
  }
  return false;
}

/** Fetch the pinned Natural Earth pack once. A bad download is a notice, not a crash. */
export function loadBasemap(api, onStatus) {
  if (!basemapPromise) {
    basemapPromise = (async () => {
      const spec = await pin();
      const verify = async res => {
        const bytes = new Uint8Array(await res.arrayBuffer());
        if (bytes.length !== spec.bytes || await sha256(bytes) !== spec.sha256) throw Error("the download does not match the pinned file");
        return bytes;
      };
      let bytes;
      try {
        bytes = await onlineFirst(spec.url, verify);
      } catch (onlineError) {
        const local = await fetch("ne_basemap.neb");
        if (!local.ok) throw onlineError;
        bytes = await verify(local);
        onStatus?.("Using the local Natural Earth map (" + onlineError.message + ").");
      }
      api.set_basemap(bytes);

      return bytes.length;
    })().finally(() => { basemapPromise = null; });
  }
  return basemapPromise;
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
