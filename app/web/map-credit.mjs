// Receiver-owned credits. Never read attribution from a SCRIBE document.
const NS = "http://www.w3.org/2000/svg";
export const TILE_CREDITS = Object.freeze({
  osm: Object.freeze({ text: "© OpenStreetMap contributors · ODbL", url: "https://www.openstreetmap.org/copyright" }),
  opentopomap: Object.freeze({ text: "© OpenStreetMap (ODbL) · SRTM/Sonny · © OpenTopoMap (CC BY-SA 3.0)", url: "https://opentopomap.org/about", licence: "https://creativecommons.org/licenses/by-sa/3.0/; https://www.openstreetmap.org/copyright" }),
});

export function pageCredit(svg) {
  // Provider IDs are stamped by the local loader only after an image is admitted.
  const ids = new Set([...svg.querySelectorAll(".basemap-detail[data-local-provider]")].filter(node =>
    node.querySelector("image")).map(node => node.getAttribute("data-local-provider")));
  const sources = Object.entries(TILE_CREDITS).filter(([id]) => ids.has(id)).map(([, credit]) => credit);
  return { text: sources.map(c => c.text).join(" | "), metadata: sources.map(c => c.text + " — " + c.url + (c.licence ? " — " + c.licence : "")).join("\n") };
}

export function mapExport(svg, { creditFree = false, omitVerification = false } = {}) {
  if (!creditFree) {
    let bytes = 0;
    for (const image of svg.querySelectorAll(".basemap-detail image")) {
      bytes += image.getAttribute("href")?.length ?? 0;
      if (bytes > 24 * 1024 * 1024) throw Error("Live map export is too large; use credit-free export");
    }
  }
  const art = svg.cloneNode(true);
  art.removeAttribute("style"); // The live canvas layout is not part of the exported page.
  if (creditFree) art.querySelectorAll(".basemap-detail").forEach(node => node.remove());
  if (omitVerification) art.querySelectorAll(".scribe-verification").forEach(node => node.remove());
  const credit = pageCredit(art);
  art.querySelectorAll("[data-local-provider]").forEach(node => node.removeAttribute("data-local-provider"));
  const box = art.getAttribute("viewBox")?.trim().split(/\s+/).map(Number);
  const width = Math.ceil(box?.[2] || Number(art.getAttribute("width")));
  const height = Math.ceil(box?.[3] || Number(art.getAttribute("height")));
  if (!Number.isSafeInteger(width) || !Number.isSafeInteger(height) || width < 1 || height < 1) {
    throw Error("Invalid export page size");
  }
  const serialize = node => new XMLSerializer().serializeToString(node);
  if (!credit.text) return { svg: serialize(art), width, height, metadata: "" };

  // Separate white page margin. Keep the artwork at its native size, even for narrow cards.
  const font = 12, margin = 8, footer = 28;
  const measure = document.createElement("canvas").getContext("2d");
  if (measure) measure.font = `${font}px sans-serif`;
  const advance = measure?.measureText(credit.text).width ?? credit.text.length * font;
  const pageWidth = Math.max(width, Math.ceil(advance) + 2 * margin);
  const pageHeight = height + footer;
  const elt = (name, attrs, text) => {
    const n = document.createElementNS(NS, name);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    return n;
  };
  const root = elt("svg", { "data-scribe-receiver-export": "map", width: pageWidth, height: pageHeight, viewBox: `0 0 ${pageWidth} ${pageHeight}` });
  art.setAttribute("x", "0");
  art.setAttribute("y", "0");
  art.setAttribute("width", String(width));
  art.setAttribute("height", String(height));
  root.append(elt("metadata", { id: "map-attribution" }, credit.metadata));
  root.append(elt("rect", { x: 0, y: 0, width: pageWidth, height: pageHeight, fill: "white" }), art);
  root.append(elt("text", { id: "map-attribution-footer", x: pageWidth - margin,
    y: pageHeight - margin, "text-anchor": "end", "font-family": "sans-serif",
    "font-size": font, fill: "#222" }, credit.text));
  return { svg: serialize(root), width: pageWidth, height: pageHeight, metadata: credit.metadata };
}

function crc32(bytes) {
  let crc = 0xffffffff;
  for (const byte of bytes) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
  }
  return (crc ^ 0xffffffff) >>> 0;
}

export async function pngCreditMetadata(blob, metadata) {
  if (!blob) throw Error("Could not encode PNG");
  if (!metadata) return blob;
  const header = new Uint8Array(await blob.slice(0, 33).arrayBuffer());
  const signature = [137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82];
  if (header.length !== 33 || signature.some((b, i) => header[i] !== b)) throw Error("Invalid PNG output");
  const body = new TextEncoder().encode("iTXtAttribution\0\0\0\0\0" + metadata);
  const chunk = new Uint8Array(body.length + 8);
  const view = new DataView(chunk.buffer);
  view.setUint32(0, body.length - 4);
  chunk.set(body, 4);
  view.setUint32(chunk.length - 4, crc32(body));
  return new Blob([blob.slice(0, 33), chunk, blob.slice(33)], { type: "image/png" });
}
