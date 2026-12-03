// This layer is local to the screen. The SVG already contains the offline map.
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

async function tileBlob(response) {
  if (!response?.ok) throw Error("Tile unavailable");
  const blob = await response.blob();
  if (!["image/png", "image/jpeg", "image/webp"].includes(blob.type) || blob.size > 2 ** 21) throw Error("Invalid tile");
  const bitmap = await createImageBitmap(blob);
  bitmap.close();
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
    const active = () => token === generation && svg.isConnected;
    last = { svg, plans };
    if (!svg) { controls.hidden = true; return; }
    const area = source.value + ":" + plans.map(plan => plan.tiles.map(t => [t.z, t.x, t.y].join("/")).join(",")).join("|");
    if (area !== lastArea) status.textContent = "";
    lastArea = area;
    controls.hidden = !plans.some(plan => plan.tiles.length);
    updateSave();
    svg.querySelectorAll(".basemap-detail").forEach(node => node.remove());
    if (controls.hidden || source.value === "bundled") return;
    const work = [];
    for (const [index, plan] of plans.entries()) {
      const base = svg.querySelectorAll(".map-base-" + index);
      if (!base.length) continue;
      const layer = document.createElementNS(NS, "g");
      layer.setAttribute("class", "basemap-detail");
      const clip = base[0].getAttribute("clip-path");
      if (clip) layer.setAttribute("clip-path", clip);
      base[base.length - 1].after(layer);
      for (const tile of plan.tiles.slice(0, 40)) work.push({ layer, tile, plan, url: urlFor(source.value, tile) });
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
        layer.append(node);
        displayed++;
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
    const urls = new Set(last.plans.flatMap(plan => plan.tiles.slice(0, 40).map(tile => urlFor(source.value, tile))));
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
