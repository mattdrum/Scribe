// The build supplies the file list and its content digest. Installing a release
// is atomic, so an offline reload gets a matching JavaScript and WASM pair.
// v2 drops caches from before the revised Night Field icons, lockup, and card.
const bundled = __SCRIBE_EDITOR_ASSETS__;
const icons = ["./icon.svg", "./favicon.ico", "./apple-touch-icon.png", "./icons/icon-192.png", "./icons/icon-512.png", "./icons/icon-maskable-192.png", "./icons/icon-maskable-512.png", "./startup/scribe-startup-desktop.png", "./startup/scribe-startup-phone.png", "./media/scribe-quill-lockup.png", "./media/scribe-social-wide.png"];
const assets = [...new Set([...bundled, ...icons])];
const prefix = "scribe-editor-v2-" + new URL(self.registration.scope).pathname + "-";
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
  // Asset URLs carry ?v=<build hash>; the cache keys on the bare path.
  else if (url.searchParams.has("v")) { url.searchParams.delete("v"); }
  if (event.request.method !== "GET" || !allowed.has(url.href)) return;
  event.respondWith(caches.open(name).then(async cache => (await cache.match(url.href)) || fetch(event.request)));
});
