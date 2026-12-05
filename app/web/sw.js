import { fetchJson } from "./receive-input.mjs";

const CACHE = "scribe-viewer-v12";
const CORE = ["./radio/receiver.js", "./radio/rx-worker.js", "./radio/rx-worklet.js", "./radio/bulletin.js", "./radio/fm.wasm", "./radio/bulletin_bg.wasm", "./", "./index.html", "./app.css", "./app.js", "./receive-input.mjs", "./basemap.js", "./editor.js", "./fm.js", "./dicts.js", "./matcher.js", "./audio.js", "./manifest.webmanifest", "./icon.svg", "./vendor/jsQR.js", "./scribe_core.wasm", "./examples/catalog.json", "./dictionaries/manifest.json", "./dictionaries/equipment-dict-v1.json", "./dictionaries/lexicon-v1.json", "./dictionaries/starter-pack-v1.json", "./dictionaries/starter-pack-v1.sbtp"];

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await cache.addAll(CORE);
    const cat = await fetchJson("./examples/catalog.json");
    if (!Array.isArray(cat) || cat.length > 1024) throw Error("Invalid example catalog.");
    const extra = [];
    for (const item of cat) {
      extra.push("./examples/" + item.file);
      if (item.template) extra.push("./examples/" + item.template);
      if (item.thumb) extra.push("./examples/" + item.thumb);
    }
    await cache.addAll([...new Set(extra)]);
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", (event) => {
  if (new URL(event.request.url).origin !== self.location.origin) return;
  event.respondWith(caches.open(CACHE).then(async cache => (await cache.match(event.request, { ignoreSearch: event.request.mode === "navigate" })) || fetch(event.request)));
});
