// This layer is local to the screen. The SVG already contains the offline map.
import { TILE_CREDITS } from "./map-credit.mjs";
import { readResponseBytes } from "./receive-input.mjs";
const NS = "http://www.w3.org/2000/svg";
const CACHE = "scribe-saved-map-detail-v1";
const SOURCES = {
  "usgs-topo": "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}",
  "usgs-imagery": "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}",
  osm: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
  opentopomap: "https://a.tile.opentopomap.org/{z}/{x}/{y}.png",
};

function urlFor(source, tile) {
  return SOURCES[source].replace("{z}", tile.z).replace("{x}", tile.x).replace("{y}", tile.y);
}

const MAX_TILE_BYTES = 2 ** 21;
const MAX_TILE_EDGE = 1024;
const MAX_AREA_TILES = 40;
const TILE_TYPES = new Set(["image/png", "image/jpeg", "image/webp"]);

// Check static image metadata before asking the browser to allocate decoded pixels.
export function checkTileImage(bytes, type) {
  const d = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const is = (i, s) => {
    if (i + s.length > bytes.length) return false;
    for (let j = 0; j < s.length; j++) if (bytes[i + j] !== s.charCodeAt(j)) return false;
    return true;
  };
  let width = 0, height = 0;
  if (type === "image/png" && bytes.length >= 33 && d.getUint32(0) === 0x89504e47 &&
      d.getUint32(4) === 0x0d0a1a0a && d.getUint32(8) === 13 && is(12, "IHDR")) {
    width = d.getUint32(16);
    height = d.getUint32(20);
    // Reject animation before storing the tile as an SVG image.
    for (let i = 8; i + 12 <= bytes.length;) {
      if (is(i + 4, "acTL")) throw Error("Animated map tile");
      i += 12 + d.getUint32(i);
    }
  } else if (type === "image/jpeg" && bytes.length >= 4 && d.getUint16(0) === 0xffd8) {
    for (let i = 2; i + 4 <= bytes.length;) {
      if (bytes[i++] !== 0xff) break;
      while (i < bytes.length && bytes[i] === 0xff) i++;
      const mark = bytes[i++];
      if (mark === 0xda || mark === 0xd9 || i + 2 > bytes.length) break;
      const len = d.getUint16(i);
      if (len < 2 || i + len > bytes.length) break;
      if (mark === 0xc0 || mark === 0xc1 || mark === 0xc2) {
        if (len < 8) break;
        height = d.getUint16(i + 3);
        width = d.getUint16(i + 5);
        break;
      }
      i += len;
    }
  } else if (type === "image/webp" && bytes.length >= 25 && is(0, "RIFF") && is(8, "WEBP")) {
    const le24 = i => bytes[i] + 256 * bytes[i + 1] + 65536 * bytes[i + 2];
    if (d.getUint32(4, true) + 8 !== bytes.length) throw Error("Invalid WebP map tile length");
    let extended;
    for (let i = 12; i + 8 <= bytes.length;) {
      const length = d.getUint32(i + 4, true);
      const body = i + 8;
      const next = body + length + (length & 1);
      if (next > bytes.length) throw Error("Truncated WebP map tile");
      if (is(i, "ANIM") || is(i, "ANMF")) throw Error("Animated map tile");
      if (is(i, "VP8X")) {
        if (i !== 12 || length !== 10 || bytes[body] & 2) throw Error("Invalid WebP tile canvas");
        extended = [1 + le24(body + 4), 1 + le24(body + 7)];
      } else if (is(i, "VP8L")) {
        if (width || length < 5 || bytes[body] !== 0x2f) throw Error("Invalid WebP tile bitstream");
        const packed = d.getUint32(body + 1, true);
        width = 1 + (packed & 0x3fff);
        height = 1 + ((packed >>> 14) & 0x3fff);
      } else if (is(i, "VP8 ")) {
        if (width || length < 10 || bytes[body + 3] !== 0x9d ||
            bytes[body + 4] !== 1 || bytes[body + 5] !== 0x2a) throw Error("Invalid WebP tile bitstream");
        width = d.getUint16(body + 6, true) & 0x3fff;
        height = d.getUint16(body + 8, true) & 0x3fff;
      }
      i = next;
    }
    if (extended && (extended[0] !== width || extended[1] !== height)) {
      throw Error("WebP map tile dimensions disagree");
    }
  }
  if (!width || !height || width > MAX_TILE_EDGE || height > MAX_TILE_EDGE) {
    throw Error("Invalid or oversized map tile dimensions");
  }
}

async function tileBlob(response) {
  if (!response?.ok) throw Error("Tile unavailable");
  const type = response.headers.get("Content-Type")?.split(";", 1)[0].trim().toLowerCase();
  if (!TILE_TYPES.has(type)) {
    if (response.body) void response.body.cancel().catch(() => {});
    throw Error("Invalid tile type");
  }
  const bytes = await readResponseBytes(response, MAX_TILE_BYTES);
  checkTileImage(bytes, type);
  const blob = new Blob([bytes], { type });
  const bitmap = await createImageBitmap(blob);
  try {
    if (bitmap.width > MAX_TILE_EDGE || bitmap.height > MAX_TILE_EDGE) throw Error("Invalid tile dimensions");
  } finally { bitmap.close(); }
  return blob;
}

async function readTile(url) {
  if (navigator.onLine !== false) {
    try {
      return await tileBlob(await fetch(url, { cache: "no-store", signal: AbortSignal.timeout(4500) }));
    } catch { /* Try a copy explicitly saved by the operator. */ }
  }
  return tileBlob(await globalThis.caches?.match(url, { cacheName: CACHE }));
}

export function mapDetail() {
  const source = document.querySelector("#basemap");
  const controls = document.querySelector("#map-detail");
  const save = document.querySelector("#save-map-area");
  const status = document.querySelector("#map-detail-status");
  const attribution = document.querySelector("#live-map-credit");
  function showCredit(sourceName) {
    const entry = TILE_CREDITS[sourceName];
    attribution.hidden = !entry;
    attribution.textContent = entry?.text ?? "";
    if (entry) attribution.href = entry.url;
    else attribution.removeAttribute("href");
  }
  let generation = 0;
  let last;
  let saving = false;
  let lastArea;
  function updateSave() {
    save.disabled = saving || !globalThis.caches || !source.value.startsWith("usgs-");
  }
  const recent = new Map();
  const pending = new Map();

  function read(url) {
    const now = Date.now();
    const entry = recent.get(url);
    if (entry && now < entry.until) return Promise.resolve(entry.blob);
    if (pending.has(url)) return pending.get(url);
    if (pending.size >= 4) return Promise.resolve(null);
    const job = readTile(url).catch(() => null).then(blob => {
      // Bounded session reuse keeps a moving playhead from re-fetching a map every frame.
      recent.set(url, { blob, until: Date.now() + (blob ? 60000 : 5000) });
      if (recent.size > 64) recent.delete(recent.keys().next().value);
      return blob;
    }).finally(() => pending.delete(url));
    pending.set(url, job);
    return job;
  }

  async function show(svg, plans = []) {
    const token = ++generation;
    const active = () => token === generation && svg?.isConnected;
    const provider = source.value;
    showCredit(null);
    last = { svg, plans, selected: [] };
    if (!svg) { controls.hidden = true; return; }
    const selected = [];
    for (const [index, plan] of plans.entries()) {
      if (selected.length >= MAX_AREA_TILES) break;
      for (const tile of plan.tiles.slice(0, MAX_AREA_TILES - selected.length)) {
        selected.push({ index, plan, tile });
      }
    }
    last.selected = selected;
    const area = source.value + ":" + selected.map(({ tile }) => [tile.z, tile.x, tile.y].join("/")).join(",");
    if (area !== lastArea) status.textContent = "";
    lastArea = area;
    controls.hidden = !selected.length;
    updateSave();
    svg.querySelectorAll(".basemap-detail").forEach(node => node.remove());
    if (controls.hidden || source.value === "bundled") return;
    const work = [];
    const layers = new Map();
    for (const { index, plan, tile } of selected) {
      if (!layers.has(index)) {
        const base = svg.querySelectorAll(".map-base-" + index);
        if (!base.length) { layers.set(index, null); continue; }
        const layer = document.createElementNS(NS, "g");
        layer.setAttribute("class", "basemap-detail");
        const clip = base[0].getAttribute("clip-path");
        if (clip) layer.setAttribute("clip-path", clip);
        base[base.length - 1].after(layer);
        layers.set(index, layer);
      }
      const layer = layers.get(index);
      if (layer) work.push({ layer, tile, plan, url: urlFor(source.value, tile) });
    }
    let cursor = 0, displayed = 0;
    async function worker() {
      while (active() && cursor < work.length) {
        const { layer, tile, plan, url } = work[cursor++];
        const blob = await read(url);
        if (!active() || !blob) continue;
        const node = document.createElementNS(NS, "image");
        const href = await new Promise(resolve => {
          const reader = new FileReader();
          reader.onload = () => resolve(reader.result);
          reader.onerror = () => resolve(null);
          reader.readAsDataURL(blob);
        });
        if (!active() || !href) continue;
        for (const [key, value] of Object.entries({ x: tile.dx, y: tile.dy, width: tile.dw, height: tile.dh,
          transform: "matrix(" + plan.matrix.join(" ") + ")", preserveAspectRatio: "none", href })) node.setAttribute(key, value);
        layer.setAttribute("data-local-provider", provider);
        layer.append(node);
        if (++displayed === 1) showCredit(provider);
      }
    }
    await Promise.all([worker(), worker()]);
    if (active() && work.length) {
      const fallback = "Map detail unavailable. Showing the built-in map.";
      if (!displayed && !status.textContent) status.textContent = fallback;
      if (displayed && status.textContent === fallback) status.textContent = "";
    }
  }

  save.addEventListener("click", async () => {
    if (!last || save.disabled) return;
    const area = lastArea;
    const urls = new Set(last.selected.map(({ tile }) => urlFor(source.value, tile)));
    saving = true;
    updateSave();
    let count = 0;
    try {
      const cache = await caches.open(CACHE);
      for (const url of urls) {
        const blob = await read(url);
        if (blob) { await cache.put(url, new Response(blob)); count++; }
      }
      if (area === lastArea) status.textContent = `Saved ${count} of ${urls.size} detail tiles for offline use.`;
    } catch {
      if (area === lastArea) status.textContent = "Could not finish saving detail. The built-in map is available.";
    } finally {
      saving = false;
      updateSave();
    }
  });
  const repaint = () => { if (last?.svg.isConnected) show(last.svg, last.plans); };
  source.addEventListener("change", repaint);
  for (const event of ["online", "offline"]) window.addEventListener(event, () => { recent.clear(); repaint(); });
  return show;
}
