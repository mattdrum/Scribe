// Cache busting for a built site. Every local script, stylesheet, module import and
// data fetch gets ?v=<content hash>, and each page revalidates. A new build therefore
// loads fresh files even when a browser or a plain static server cached the old ones.
import { createHash } from "node:crypto";
import { readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join, sep } from "node:path";

const META = '<meta http-equiv="Cache-Control" content="no-cache, must-revalidate"><meta http-equiv="Pragma" content="no-cache"><meta http-equiv="Expires" content="0">';
const SKIP = new Set(["sw.js", "size.json"]);
const local = u => /^(?:\.{0,2}\/)?[\w@./-]+$/.test(u) && !/^(?:[a-z]+:)?\/\//i.test(u);

// Use URL separators before sorting, hashing and deduplicating the precache.
// Otherwise Windows paths and explicit icon URLs can name the same request twice.
export function assetFiles(dist) {
  return readdirSync(dist, { recursive: true })
    .filter(n => !SKIP.has(n) && statSync(join(dist, n)).isFile())
    .map(n => n.split(sep).join("/")).sort();
}

export function buildVersion(dist) {
  const files = assetFiles(dist);
  const h = createHash("sha256");
  for (const n of files) h.update(n).update(readFileSync(join(dist, n)));
  return { files, version: h.digest("hex").slice(0, 12) };
}

export function stampJs(code, v) {
  const tag = u => (u.includes("?") ? u : `${u}?v=${v}`);
  return code
    .replace(/(\bfrom\s*)(["'])((?:\.{1,2}\/|\/)[^"'?\s]+?\.m?js)\2/g, (_, a, q, u) => `${a}${q}${tag(u)}${q}`)
    .replace(/(\bimport\s*\(\s*)(["'])((?:\.{1,2}\/|\/)[^"'?\s]+?\.m?js)\2/g, (_, a, q, u) => `${a}${q}${tag(u)}${q}`)
    .replace(/(\bimport\s+)(["'])((?:\.{1,2}\/|\/)[^"'?\s]+?\.m?js)\2/g, (_, a, q, u) => `${a}${q}${tag(u)}${q}`)
    .replace(/(\b(?:fetchJson|fetchBytes|fetch)\(\s*)(["'])([^"'?:\s]+?\.(?:json|wasm|webp|png|svg|wav|sbrd))\2/g, (_, a, q, u) => `${a}${q}${tag(u)}${q}`)
    .replace(/(new URL\(\s*)(["'])(\.\/[^"'?\s]+?\.(?:m?js|json|wasm))\2(\s*,\s*import\.meta\.url)/g, (_, a, q, u, rest) => `${a}${q}${tag(u)}${q}${rest}`);
}

export function stampHtml(html, v) {
  const out = html.replace(/<(script|link)\b[^>]*>/g, tagText => tagText.replace(/\b(src|href)="([^"]+)"/, (m, attr, url) => {
    const asset = /\.(?:m?js|css)$/.test(url) && local(url);
    const rel = /rel="(?:icon|apple-touch-icon|manifest|canonical)"/.test(tagText);
    return asset && !rel ? `${attr}="${url}?v=${v}"` : m;
  }));
  return out.includes("http-equiv=\"Cache-Control\"") ? out : out.replace(/<head[^>]*>/i, h => `${h}\n  ${META}`);
}

const STAMP = /\?v=[0-9a-f]{12}\b/g;

// Stamp a dist folder in place. Run it after every file is copied and before sw.js is generated.
// Running it again first removes the old stamps, so the result depends only on the content.
export function stampDist(dist) {
  const textual = n => (/\.(?:m?js)$/.test(n) && !n.startsWith("vendor/")) || n.endsWith(".html");
  for (const n of buildVersion(dist).files.filter(textual)) {
    const src = readFileSync(join(dist, n), "utf8");
    const bare = src.replace(STAMP, "").replace(`\n  ${META}`, "");
    if (bare !== src) writeFileSync(join(dist, n), bare);
  }
  const { files, version } = buildVersion(dist);
  for (const n of files.filter(textual)) {
    const path = join(dist, n);
    const src = readFileSync(path, "utf8");
    const next = n.endsWith(".html") ? stampHtml(src, version) : stampJs(src, version);
    if (next !== src) writeFileSync(path, next);
  }
  return version;
}
