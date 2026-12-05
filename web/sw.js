// The build supplies the file list and its content digest. Installing a release
// is atomic, so an offline reload gets a matching JavaScript and WASM pair.
const assets = __SCRIBE_EDITOR_ASSETS__;
const prefix = "scribe-editor-" + new URL(self.registration.scope).pathname + "-";
const name = prefix + "__SCRIBE_EDITOR_DIGEST__";
const allowed = new Set(assets.map(path => new URL(path, self.registration.scope).href));

self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const cache = await caches.open(name);
    await cache.addAll(assets.map(url => new Request(url, { cache: "reload" })));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) {
      if (key.startsWith(prefix) && key !== name) await caches.delete(key);
    }
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", event => {
  const url = new URL(event.request.url);
  if (event.request.mode === "navigate") url.search = "";
  if (event.request.method !== "GET") return;
  if (url.href.startsWith(new URL("radio/quill-hf/runtime/",self.registration.scope).href)) {
    event.respondWith(caches.open(name).then(async cache => {
      const hit = await cache.match(url.href);
      if (hit) return hit;
      const response = await fetch(event.request);
      if (response.ok) await cache.put(url.href,response.clone());
      return response;
    }));
    return;
  }
  if (!allowed.has(url.href)) return;
  event.respondWith(caches.open(name).then(async cache => (await cache.match(url.href)) || fetch(event.request)));
});
