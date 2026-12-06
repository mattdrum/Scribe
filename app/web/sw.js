import { cacheExampleCatalog } from "./receive-input.mjs";

const CACHE_PREFIX = "scribe-viewer-v";
const CACHE = CACHE_PREFIX + "16";
const CORE = ["./radio/receiver.js", "./radio/rx-worker.js", "./radio/rx-worklet.js", "./radio/bulletin.js", "./radio/fm.wasm", "./radio/bulletin_bg.wasm", "./", "./index.html", "./app.css", "./app.js", "./receive-input.mjs", "./pages.mjs", "./basemap.js", "./editor.js", "./fm.js", "./dicts.js", "./matcher.js", "./audio.js", "./manifest.webmanifest", "./icon.svg", "./favicon.ico", "./apple-touch-icon.png", "./icons/icon-192.png", "./icons/icon-512.png", "./icons/icon-maskable-192.png", "./icons/icon-maskable-512.png", "./startup/scribe-startup-desktop.png", "./startup/scribe-startup-phone.png", "./startup/quill-startup-desktop.png", "./startup/quill-startup-phone.png", "./vendor/jsQR.js", "./scribe_core.wasm", "./dictionaries/manifest.json", "./dictionaries/equipment-dict-v1.json", "./dictionaries/lexicon-v1.json", "./dictionaries/starter-pack-v1.json", "./dictionaries/starter-pack-v1.sbtp"];

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    try {
      await cache.addAll(CORE);
      await cacheExampleCatalog(cache, self.registration.scope);
      await self.skipWaiting();
    } catch (error) {
      await caches.delete(CACHE);
      throw error;
    }
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) {
      if (key.startsWith(CACHE_PREFIX) && key !== CACHE) await caches.delete(key);
    }
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (event) => {
  if (new URL(event.request.url).origin !== self.location.origin) return;
  event.respondWith(caches.open(CACHE).then(async cache => (await cache.match(event.request, { ignoreSearch: event.request.mode === "navigate" })) || fetch(event.request)));
});
