const CACHE = "scribe-viewer-v11";
const TILE_CACHE = "scribe-tiles-v1";
const TILE_HOSTS = ["basemap.nationalmap.gov", "tile.openstreetmap.org", "a.tile.opentopomap.org", "b.tile.opentopomap.org", "c.tile.opentopomap.org"];
const CORE = ["./", "./index.html", "./app.css", "./app.js", "./editor.js", "./map-controls.js", "./map-types.js", "./map-types.json", "./fm.js", "./weather-charts.js", "./weather-alerts.js", "./info-products.js", "./info-service.js", "./dicts.js", "./matcher.js", "./audio.js", "./manifest.webmanifest", "./icon.svg", "./vendor/jsQR.js", "./scribe_core.wasm", "./examples/catalog.json", "./dictionaries/manifest.json", "./dictionaries/equipment-dict-v1.json", "./dictionaries/lexicon-v1.json", "./dictionaries/starter-pack-v1.json", "./dictionaries/starter-pack-v1.sbtp"];

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await cache.addAll(CORE);
    const cat = await fetch("./examples/catalog.json").then((r) => r.json());
    const extra = [];
    for (const item of cat) {
      extra.push("./examples/" + item.file);
      if (item.thumb) extra.push("./examples/" + item.thumb);
    }
    await cache.addAll(extra);
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    for (const name of await caches.keys()) {
      if (name.startsWith("scribe-viewer-v") && name !== CACHE) await caches.delete(name);
    }
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (event) => {
  const host = new URL(event.request.url).hostname;
  if (TILE_HOSTS.includes(host)) {
    // Revalidate the selected source online, then fall back to its own cached tile.
    event.respondWith((async () => {
      const cache = await caches.open(TILE_CACHE);
      try {
        const res = await fetch(event.request, {cache:"no-cache",signal:AbortSignal.timeout(7000)});
        if (!res.ok && res.type !== "opaque") throw Error("Tile unavailable");
        await cache.put(event.request, res.clone()).catch(()=>{});
        return res;
      } catch (error) {
        const cached = await cache.match(event.request);
        if (cached) return cached;
        throw error;
      }
    })());
    return;
  }
  event.respondWith(caches.match(event.request).then((hit) => hit || fetch(event.request)));
});
