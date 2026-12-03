// A session requests each visible tile online first. Blobs make exported frames self-contained.
const NS = "http://www.w3.org/2000/svg";
let session = new Map();
export function resetTiles() {
  session = new Map();
}

export async function onlineFirst(url, verify) {
  const cache = await globalThis.caches
    ?.open("scribe-map-v1")
    .catch(() => null);
  try {
    const res = await fetch(url, {
      cache: "no-cache",
      signal: AbortSignal.timeout(7000),
    });
    if (!res.ok) throw Error("HTTP " + res.status);
    const value = await verify(res.clone());
    if (cache) await cache.put(url, res).catch(() => {});
    return value;
  } catch (error) {
    const cached = await cache?.match(url);
    if (cached) return verify(cached);
    throw error;
  }
}

async function tileImage(response) {
  const blob = await response.blob();
  if (
    !["image/png", "image/jpeg", "image/webp"].includes(blob.type) ||
    blob.size > 2 ** 21
  )
    throw Error("Invalid map tile.");
  const bitmap = await createImageBitmap(blob);
  bitmap.close();
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(blob);
  });
}

export async function paintTiles(svg, plans, warn, cachedOnly = false) {
  const cache = session;
  const backgrounds = [...svg.querySelectorAll(".tileph")].filter(
    (p) => p.getAttribute("fill") !== "none",
  );
  for (const [i, plan] of (plans || []).entries()) {
    const bg = backgrounds[i];
    if (!bg) continue;
    let anchor = bg;
    while (
      anchor.nextElementSibling?.classList.contains("tileph") &&
      !backgrounds.includes(anchor.nextElementSibling)
    )
      anchor = anchor.nextElementSibling;
    const layer = document.createElementNS(NS, "g");
    if (bg.hasAttribute("clip-path"))
      layer.setAttribute("clip-path", bg.getAttribute("clip-path"));
    anchor.after(layer);
    for (const tile of plan.tiles) {
      if (!cachedOnly && !svg.isConnected) return;
      let item = cache.get(tile.url);
      if (!item && !cachedOnly) {
        item = {};
        item.loading = onlineFirst(tile.url, tileImage)
          .then((src) => (item.src = src))
          .catch(() => {});
        cache.set(tile.url, item);
      }
      if (!cachedOnly) await item.loading;
      if (!item?.src) {
        if (!cachedOnly && svg.isConnected)
          warn("Some map tiles are unavailable online and in the local cache.");
        continue;
      }
      const image = document.createElementNS(NS, "image");
      for (const [key, value] of Object.entries({
        href: item.src,
        x: tile.dx,
        y: tile.dy,
        width: tile.dw,
        height: tile.dh,
        preserveAspectRatio: "none",
        transform: "matrix(" + plan.matrix.join(" ") + ")",
      }))
        image.setAttribute(key, value);
      layer.append(image);
      if (!cachedOnly)
        await new Promise((r) => setTimeout(r, plan.pause_ms || 250));
    }
  }
}
