const CACHE = "scribe-viewer-v10";
const TILE_CACHE = "scribe-tiles-v1";
const TILE_HOSTS = ["basemap.nationalmap.gov", "tile.openstreetmap.org", "a.tile.opentopomap.org", "b.tile.opentopomap.org", "c.tile.opentopomap.org"];
const CORE = ["./", "./index.html", "./app.css", "./app.js", "./editor.js", "./fm.js", "./weather-charts.js", "./weather-alerts.js", "./info-products.js", "./info-service.js", "./dicts.js", "./matcher.js", "./audio.js", "./manifest.webmanifest", "./icon.svg", "./vendor/jsQR.js", "./scribe_core.wasm", "./examples/catalog.json", "./dictionaries/manifest.json", "./dictionaries/equipment-dict-v1.json", "./dictionaries/lexicon-v1.json", "./dictionaries/starter-pack-v1.json", "./dictionaries/starter-pack-v1.sbtp"];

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
    // Cache-first. The page inserts tiles one at a time, so a render does not stampede the service.
    event.respondWith((async () => {
      const cache = await caches.open(TILE_CACHE);
      const hit = await cache.match(event.request);
      if (hit) return hit;
      const res = await fetch(event.request);
      if (res && (res.ok || res.type === "opaque")) {
        cache.put(event.request, res.clone());
      }
      return res;
    })());
    return;
  }
  event.respondWith(caches.match(event.request).then((hit) => hit || fetch(event.request)));
});
