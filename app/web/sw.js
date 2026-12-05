import { cacheExampleCatalog } from "./receive-input.mjs";

const CACHE_PREFIX = "scribe-viewer-v";
const CACHE = CACHE_PREFIX + "25-android-document-picker";
const CORE = ["./radio/receiver.js", "./radio/rx-worker.js", "./radio/rx-worklet.js", "./radio/bulletin.js", "./radio/fm.wasm", "./radio/bulletin_bg.wasm", "./", "./index.html", "./starter-library.mjs", "./station.mjs", "./saved-library.mjs", "./shell.css", "./terrain.webp", "./app.css", "./app.js", "./receive-input.mjs", "./pages.mjs", "./basemap.js", "./editor.js", "./fm.js", "./dicts.js", "./matcher.js", "./audio.js", "./manifest.webmanifest", "./icon.svg", "./vendor/jsQR.js", "./scribe_core.wasm", "./dictionaries/manifest.json", "./dictionaries/equipment-dict-v1.json", "./dictionaries/lexicon-v1.json", "./dictionaries/starter-pack-v1.json", "./dictionaries/starter-pack-v1.sbtp"];

CORE.push("./animation-playback.mjs", "./send-review.mjs", "./quill-monitor.css", "./desktop.css", "./desktop.mjs", "./quill-monitor.mjs", "./channel-chat.mjs", "./receive-dock.mjs", "./radio/quill-hf/worker.mjs", "./quill-replay.mjs", "./appearance.css", "./appearance.js");
CORE.push("./custom-forms.html", "./custom-forms.css", "./custom-forms.mjs", "./custom-form-model.mjs", "./form-bulletin.mjs", "./response-store.mjs");

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    try {
      await cache.addAll(CORE);
      const pack = await (await cache.match("./dictionaries/starter-pack-v1.json")).json();
      const blocks = pack.blocks.map(({name}) => {
        if (!/^[a-z_]+$/.test(name)) throw Error("Invalid starter block name.");
        return "./starter/blocks/" + name + ".sbrd";
      });
      await cache.addAll(blocks);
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
  if (event.request.method !== "GET") return;
  event.respondWith(caches.open(CACHE).then(async cache => {
    const hit = await cache.match(event.request, {ignoreSearch:event.request.mode === "navigate"});
    if (hit) return hit;
    const response = await fetch(event.request);
    if (response.ok && event.request.url.startsWith(new URL("radio/quill-hf/runtime/",self.registration.scope).href)) {
      await cache.put(event.request,response.clone());
    }
    return response;
  }));
});
