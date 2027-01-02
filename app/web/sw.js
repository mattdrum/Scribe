import { cacheExampleCatalog } from "./receive-input.mjs";

const CACHE_PREFIX = "scribe-viewer-v";
const CACHE = CACHE_PREFIX + "47-signature-badge";
const CORE = ["./radio/receiver.js", "./radio/rx-worker.js", "./radio/rx-worklet.js", "./radio/bulletin.js", "./radio/fm.wasm", "./radio/bulletin_bg.wasm", "./", "./index.html", "./starter-library.mjs", "./date-field.mjs", "./station.mjs", "./card-metadata.mjs", "./card-privacy.mjs", "./saved-library.mjs", "./shell.css", "./terrain.webp", "./app.css", "./app.js", "./receive-input.mjs", "./pages.mjs", "./basemap.js", "./editor.js", "./editor-model.mjs", "./document-session.mjs", "./form-entry.mjs", "./form-record.mjs", "./signature-dialog.mjs", "./trusted-keys.mjs", "./placement-properties.mjs", "./fm.js", "./dicts.js", "./matcher.js", "./audio.js", "./manifest.webmanifest", "./icon.svg", "./vendor/jsQR.js", "./scribe_core.wasm", "./dictionaries/manifest.json", "./dictionaries/equipment-dict-v1.json", "./dictionaries/lexicon-v1.json", "./dictionaries/starter-pack-v1.json", "./dictionaries/starter-pack-v1.sbtp"];

CORE.push("./animation-pane.mjs", "./animation-pane.css", "./form-entry.css", "./button-help.mjs", "./card-playback.mjs", "./send-review.mjs", "./quill-monitor.css", "./desktop.css", "./desktop.mjs", "./quill-monitor.mjs", "./quill-replay.mjs", "./appearance.css", "./appearance.js");
CORE.push("./custom-forms.html", "./custom-forms.css", "./custom-forms.mjs", "./custom-form-model.mjs", "./form-bulletin.mjs", "./response-store.mjs");

CORE.push("./favicon.ico", "./apple-touch-icon.png", "./icons/icon-192.png", "./icons/icon-512.png", "./icons/icon-maskable-192.png", "./icons/icon-maskable-512.png", "./startup/scribe-startup-desktop.png", "./startup/scribe-startup-phone.png", "./startup/quill-startup-desktop.png", "./startup/quill-startup-phone.png");
CORE.push("./shape-tools.mjs", "./listen-activity.mjs", "./address-match.mjs");
CORE.push(...["dialog.mjs","fit.mjs","recognize.mjs","bucket.mjs","corpus.mjs","bench.mjs","study.css","gesture-evaluation.json"].map(file=>"./freehand/"+file));

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    try {
      await cache.addAll(CORE);
      await cache.add("./dist/cty.dat").catch(() => {});
      const pack = await (await cache.match("./dictionaries/starter-pack-v1.json")).json();
      const blocks = pack.blocks.map(({name}) => {
        if (!/^[a-z_]+$/.test(name)) throw Error("Invalid starter block name.");
        return "./starter/blocks/" + name + ".sbrd";
      });
      await cache.addAll(blocks);
      await cache.addAll(["./starter/art/manifest.json"]);
      const art = await (await cache.match("./starter/art/manifest.json")).json();
      const drawings = (art.items || []).map(({name, file}) => {
        if (!/^[a-z_]+$/.test(name) || !/^starter\/art\/[a-z_]+\.sbrd$/.test(file)) {
          throw Error("Invalid art library entry.");
        }
        return "./" + file;
      });
      await cache.addAll(drawings);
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
