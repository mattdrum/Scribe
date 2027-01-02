/** Shared loader for the preview WASM module. */
import { guardRenderer, MAX_INPUT_BYTES, checkInputSize, checkUtf8Size } from "./receive-input.mjs";

export const PALETTE = [
  "#000000", "#ffffff", "#808080", "#c0c0c0",
  "#ff0000", "#800000", "#ffff00", "#808000",
  "#00ff00", "#008000", "#00ffff", "#008080",
  "#0000ff", "#000080", "#ff00ff", "#800080",
];

// wasm-bindgen's generated methods copy arrays and UTF-8 strings into linear
// memory before invoking Rust. Always use this checked facade for Pages input.
export function boundedCore(mod) {
  const api = { ...mod };
  for (const name of ["unbind_station","form_info","edit_admitted","decode_json", "inspect", "qr_modules", "render", "render_full", "receiver",
    "receiver_export", "receiver_view", "set_basemap", "svg"]) {
    api[name] = (bytes, ...args) => {
      checkInputSize(bytes?.byteLength);
      if (mod.set_preview_day && /^(render|receiver|svg)/.test(name)) {
        // Use calendar dates so daylight saving changes do not shift the day.
        const now = new Date();
        const day = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
        mod.set_preview_day((day - Date.UTC(2025, 0, 1)) / 86400000);
      }
      return mod[name](bytes, ...args);
    };
  }
  api.reply_info = (bytes, transportSender) => {
    checkInputSize(bytes?.byteLength);
    if (transportSender != null) checkUtf8Size(transportSender);
    return mod.reply_info(bytes, transportSender);
  };
  api.encode_custom_form = (text, withSchemaHash) => {
    checkUtf8Size(text);
    return mod.encode_custom_form(text, withSchemaHash);
  };
  for (const name of ["encode", "encode_for_air", "starter_card", "command_sizes", "set_trusted_keys"]) {
    api[name] = (text) => {
      checkUtf8Size(text);
      return mod[name](text);
    };
  }
  for (const name of ["schematic_info", "starter_read"]) {
    api[name] = (hex) => {
      checkUtf8Size(hex, MAX_INPUT_BYTES * 2);
      return mod[name](hex);
    };
  }
  api.edit_frame = (frame,text) => {
    checkInputSize(frame.byteLength);
    checkUtf8Size(text, MAX_INPUT_BYTES-frame.byteLength);
    return mod.edit_frame(frame,text);
  };
  api.schematic_change = (hex, change) => {
    checkUtf8Size(hex, MAX_INPUT_BYTES * 2);
    checkUtf8Size(change);
    return mod.schematic_change(hex, change);
  };
  api.edit = (doc, kind, args) => {
    const used = checkUtf8Size(doc);
    checkUtf8Size(kind, 7);
    checkUtf8Size(args, MAX_INPUT_BYTES - used);
    return mod.edit(doc, kind, args);
  };
  return Object.freeze(api);
}

let corePromise = null;
export function loadCore(module) {
  if (!corePromise) {
    corePromise = (async () => {
      const mod = await import("./pkg/scribe_preview.js");
      const wasm = await mod.default({ module_or_path: module });
      // wasm-bindgen retains the compiled module. A dedicated worker can
      // instantiate it with its own memory without fetching the binary again.
      const compiledModule = mod.default.__wbindgen_wasm_module;
      function receiptReferences(bytes) {
        checkInputSize(bytes.byteLength);
        if (typeof wasm.scribe_refs !== "function") return null;
        const input = wasm.scribe_in(bytes.byteLength);
        if (!input && bytes.byteLength) return null;
        new Uint8Array(wasm.memory.buffer).set(bytes, input);
        const output = wasm.scribe_refs(bytes.byteLength, 1);
        const size = new DataView(wasm.memory.buffer).getUint32(output, true);
        const data = new Uint8Array(wasm.memory.buffer, output + 4, size);
        const {digest, entries} = JSON.parse(new TextDecoder().decode(data));
        return {digest, root: entries.find(ref => ref.kind === "root"), reply: entries.find(ref => ref.kind === "reply")};
      }
      return guardRenderer(boundedCore({...mod, receiptReferences, compiledModule}));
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
  if (!Number.isSafeInteger(w) || !Number.isSafeInteger(h) ||
      w <= 0 || h <= 0 || w > 4096 || h > 4096 ||
      rgba?.length !== w * h * 4) {
    throw new Error("Invalid or oversized preview surface.");
  }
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

// Tauri on Android: the WebView has no download, so hand the file to the native
// document provider (save_android_document), as app/web does. Browsers are unchanged.
function androidTauriHost() {
  const host = window.__TAURI_INTERNALS__?.invoke ? window.__TAURI_INTERNALS__
    : window.__TAURI__?.core?.invoke ? window.__TAURI__.core : null;
  return host && /Android/i.test(navigator.userAgent) ? host : null;
}

export async function writeFileBytes(name, bytes, type = "application/vnd.scribe") {
  // A listener may take the file itself (preventDefault), e.g. the Android smoke test.
  if (!window.dispatchEvent(new CustomEvent("scribe:save", { cancelable: true, detail: { name, bytes } }))) return;
  const host = /\.(sbrd|json|csv)$/i.test(name) ? androidTauriHost() : null;
  if (host) {
    let binary = "";
    for (let i = 0; i < bytes.length; i += 8192) binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
    return host.invoke("save_android_document", { name, bytes: btoa(binary) });
  }
  const blob = new Blob([bytes], { type });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}

export function downloadBytes(name, bytes, type) {
  void writeFileBytes(name, bytes, type).catch(() => {});
}

export function formatBytes(n, compact = false) {
  if (compact && n >= 1024) return (n / 1024).toFixed(1) + " KB";
  return Number(n).toLocaleString("en-US") + " bytes";
}
