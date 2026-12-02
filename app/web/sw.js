const CACHE = "scribe-viewer-v2";
const CORE = ["./", "./index.html", "./app.css", "./app.js", "./audio.js", "./manifest.webmanifest", "./icon.svg", "./vendor/jsQR.js", "./scribe_core.wasm", "./examples/catalog.json"];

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
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", (event) => {
  event.respondWith(caches.match(event.request).then((hit) => hit || fetch(event.request)));
});
