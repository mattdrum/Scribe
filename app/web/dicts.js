// Equipment (§29) and lexicon (§30) lookup, plus the dictionary update check (§32.3).
// Bundled files work offline. An update keeps every verified version.

import { decide, norm, score } from "./matcher.js";

const CAT = { rig: 1, computer: 2, antenna: 3, tower: 4, rotator: 5, software: 6, amplifier: 7, tuner: 8, feedline: 9, power: 10, interface: 11, accessory: 12, mode: 13 };
const CAT_NAME = Object.fromEntries(Object.entries(CAT).map(([k, v]) => [v, k]));
const BASE = "https://raw.githubusercontent.com/mattdrum/Scribe/main/";
const DB = "scribe-dict-cache";

let equip = [];
let terms = [];
let names = [];
let loaded = null;

function entryName(cat, e) {
  if (["rig", "antenna", "amplifier", "tuner", "power", "interface", "accessory", "rotator"].includes(cat)) {
    const make = e.make || "", model = e.model || "";
    if (make && !model.toLowerCase().startsWith(make.toLowerCase())) return (make + " " + model).trim();
    return model || make;
  }
  return e.name || e.model || "";
}

function tokens(s) {
  return (s || "").toLowerCase().split(/[^a-z0-9+]+/).filter(Boolean);
}

function lebSize(n) {
  let c = 1;
  while (n > 127) { n = Math.floor(n / 128); c++; }
  return c;
}

export function textCost(s) {
  const n = new TextEncoder().encode(s).length;
  return lebSize(n << 1) + n;
}

function equipCost(index) { return 1 + lebSize(index); }
function termCost(index) { return lebSize((index << 3) | 1); }
function nameCost(index) { return lebSize((index << 3) | 2); }

async function idb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB, 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains("files")) db.createObjectStore("files");
      if (!db.objectStoreNames.contains("meta")) db.createObjectStore("meta");
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

function idbGet(db, store, key) {
  return new Promise((resolve) => {
    const q = db.transaction(store).objectStore(store).get(key);
    q.onsuccess = () => resolve(q.result);
    q.onerror = () => resolve(undefined);
  });
}

function idbPut(db, store, key, value) {
  return new Promise((resolve, reject) => {
    const tx = db.transaction(store, "readwrite");
    tx.objectStore(store).put(value, key);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

async function sha256(bytes) {
  const dig = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(dig)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function bundled(name) {
  const file = name === "equipment" ? "equipment-dict-v1.json" : name === "lexicon" ? "lexicon-v1.json" : "manifest.json";
  const res = await fetch("dictionaries/" + file);
  if (!res.ok) throw new Error(file);
  return new Uint8Array(await res.arrayBuffer());
}

export async function load() {
  if (loaded) return loaded;
  loaded = (async () => {
    const db = await idb().catch(() => null);
    const take = async (name, fallback) => {
      if (db) {
        const keys = await new Promise((resolve) => {
          const out = [];
          const q = db.transaction("files").objectStore("files").openCursor();
          q.onsuccess = () => {
            const c = q.result;
            if (!c) { resolve(out); return; }
            if (String(c.key).startsWith(name + "/")) out.push(c.key);
            c.continue();
          };
          q.onerror = () => resolve(out);
        });
        keys.sort();
        if (keys.length) {
          const rec = await idbGet(db, "files", keys[keys.length - 1]);
          if (rec && rec.bytes) return JSON.parse(new TextDecoder().decode(rec.bytes));
        }
      }
      return JSON.parse(new TextDecoder().decode(await fallback()));
    };
    const eq = await take("equipment", () => bundled("equipment"));
    const lx = await take("lexicon", () => bundled("lexicon"));
    equip = [];
    for (const [cat, block] of Object.entries(eq.categories || {})) {
      (block.entries || []).forEach((e, index) => {
        const text = entryName(cat, e);
        const model = e.model || e.name || "";
        equip.push({ kind: "equip", cat: CAT[cat] || 0, catName: cat, index, text, model, norm: norm(text), modelNorm: norm(model), tokens: new Set(tokens(text)) });
      });
    }
    terms = (lx.terms || []).map((t, index) => ({ kind: "term", index, text: t[0], norm: norm(t[0]) }));
    names = (lx.names || []).map((t, index) => ({ kind: "name", index, text: t, norm: norm(t) }));
    return { equipment: equip.length, terms: terms.length, names: names.length };
  })();
  return loaded;
}

function cheap(query, item) {
  const q = norm(query);
  if (!q) return 0;
  if (item.kind === "equip") {
    if (q === item.norm || q === item.modelNorm) return 1;
    if (item.modelNorm && q.length >= 3 && item.modelNorm.includes(q)) return 0.75 + 0.2 * q.length / item.modelNorm.length;
    if (item.norm && q.length >= 3 && item.norm.includes(q)) return 0.7 + 0.2 * q.length / item.norm.length;
  }
  const [s] = score(query, item.text, item.kind === "equip" && item.model && item.model !== item.text ? [item.model] : []);
  return s;
}

export async function lookup(query) {
  await load();
  const q = query.trim();
  if (q.length < 2) return { query: q, decision: null, hits: [] };
  const pool = [...equip, ...terms];
  if (q.length >= 3) {
    const nq = norm(q);
    let added = 0;
    for (const item of names) {
      if (item.norm === nq || item.norm.startsWith(nq)) {
        pool.push(item);
        if (++added >= 30) break;
      }
    }
  }
  const ranked = [];
  for (const item of pool) {
    const s = cheap(q, item);
    if (s >= 0.55) ranked.push({ item, s });
  }
  ranked.sort((a, b) => b.s - a.s || a.item.text.localeCompare(b.item.text));
  const hits = ranked.slice(0, 8).map(({ item, s }) => {
    const aliases = item.kind === "equip" && item.model && item.model !== item.text ? [item.model] : [];
    const [sc, why] = score(q, item.text, aliases);
    const cost = item.kind === "equip" ? equipCost(item.index) : item.kind === "term" ? termCost(item.index) : nameCost(item.index);
    return { ...item, score: Math.round(Math.max(s, sc) * 1000) / 1000, reason: why, cost, aliases };
  });
  const decision = decide(q, hits.map((h) => ({ text: h.text, score: h.score, reason: h.reason, cost: h.cost, common_word: false })), textCost(q));
  return { query: q, decision, hits };
}

export async function regionBytes() {
  const db = await idb().catch(() => null);
  if (!db) return null;
  const rec = await idbGet(db, "files", "regions/v1/tn-emops-v1.reb");
  return rec && rec.bytes ? rec.bytes : null;
}

export async function checkUpdates(opts) {
  const report = { manifest: "", fetched: [], present: [], failed: [], offline: false };
  const db = await idb();
  const meta = (await idbGet(db, "meta", "manifest")) || {};
  let body = null;
  const headers = {};
  if (meta.etag) headers["If-None-Match"] = meta.etag;
  if (meta.lastModified) headers["If-Modified-Since"] = meta.lastModified;
  try {
    const res = await fetch(BASE + "spec/dictionaries/manifest.json", { headers });
    if (res.status === 304) report.manifest = "not-modified";
    else if (res.ok) {
      const bytes = new Uint8Array(await res.arrayBuffer());
      JSON.parse(new TextDecoder().decode(bytes));
      await idbPut(db, "files", "manifest/v1/manifest.json", { bytes, sha256: await sha256(bytes) });
      await idbPut(db, "meta", "manifest", { etag: res.headers.get("etag"), lastModified: res.headers.get("last-modified") });
      report.manifest = "fetched";
      body = bytes;
    } else {
      report.manifest = "http " + res.status;
      report.offline = true;
    }
  } catch (e) {
    report.offline = true;
    report.manifest = "unreachable";
  }
  if (!body) {
    const cached = await idbGet(db, "files", "manifest/v1/manifest.json");
    if (cached && cached.bytes) {
      body = cached.bytes;
      if (!report.manifest) report.manifest = "cached (offline)";
    } else {
      body = await bundled("manifest");
      report.manifest = report.manifest || "bundled (offline)";
    }
  }
  const manifest = JSON.parse(new TextDecoder().decode(body));
  for (const dict of manifest.dictionaries || []) {
    if (dict.optional && !(opts && opts.optionalNames && opts.optionalNames.includes(dict.name))) continue;
    for (const v of dict.versions || []) {
      const key = `${dict.name}/v${v.version}/${v.path.split("/").pop()}`;
      const have = await idbGet(db, "files", key);
      if (have && have.sha256 === v.sha256 && have.bytes && have.bytes.length === v.size) {
        report.present.push(`${dict.name} v${v.version}`);
      } else if (!report.offline) {
      if (report.offline) continue;
      try {
        const res = await fetch(v.url);
        if (!res.ok) throw new Error("http " + res.status);
        const bytes = new Uint8Array(await res.arrayBuffer());
        const sum = await sha256(bytes);
        if (bytes.length !== v.size || sum !== v.sha256) {
          report.failed.push(`${dict.name} v${v.version}: size or SHA-256 mismatch`);
          continue;
        }
        await idbPut(db, "files", key, { bytes, sha256: sum });
        report.fetched.push(`${dict.name} v${v.version} (${bytes.length} B)`);
      } catch (e) {
        report.failed.push(`${dict.name} v${v.version}: ${e.message || e}`);
      }
      }
      for (const comp of v.companions || []) {
        const ckey = `${dict.name}/v${v.version}/${comp.path.split("/").pop()}`;
        const got = await idbGet(db, "files", ckey);
        if (got && got.sha256 === comp.sha256 && got.bytes && got.bytes.length === comp.size) {
          report.present.push(`${dict.name} v${v.version} ${comp.path.split("/").pop()}`);
          continue;
        }
        if (report.offline) continue;
        try {
          const res = await fetch(comp.url);
          if (!res.ok) throw new Error("http " + res.status);
          const bytes = new Uint8Array(await res.arrayBuffer());
          const sum = await sha256(bytes);
          if (bytes.length !== comp.size || sum !== comp.sha256) {
            report.failed.push(`${comp.path}: size or SHA-256 mismatch`);
            continue;
          }
          await idbPut(db, "files", ckey, { bytes, sha256: sum });
          report.fetched.push(`${comp.path} (${bytes.length} B)`);
        } catch (e) {
          report.failed.push(`${comp.path}: ${e.message || e}`);
        }
      }
    }
  }
  loaded = null;
  await load();
  return report;
}

function uPush(o, v) {
  v = Math.floor(v);
  while (v > 127) { o.push((v & 127) | 128); v = Math.floor(v / 128); }
  o.push(v & 127);
}

function tstr(o, s) {
  const d = new TextEncoder().encode(s);
  uPush(o, d.length << 1);
  o.push(...d);
}

export function equipDictBytes(cat, index) {
  const o = [1, 0];
  uPush(o, 1);
  o.push(cat & 15);
  uPush(o, index);
  return new Uint8Array(o);
}

export function equipTextBytes(cat, text) {
  const o = [1, 0];
  uPush(o, 1);
  o.push((cat & 15) | (1 << 6));
  tstr(o, text);
  return new Uint8Array(o);
}

export function lexiconBytes(kind, index) {
  const o = [1, 0];
  uPush(o, 1);
  uPush(o, (index << 3) | (kind === "name" ? 2 : 1));
  return new Uint8Array(o);
}

class R {
  constructor(b) { this.b = b; this.p = 0; }
  u8() { return this.b[this.p++]; }
  u() {
    let v = 0, sh = 0;
    while (this.p < this.b.length) {
      const x = this.b[this.p++];
      v += (x & 0x7f) * 2 ** sh;
      sh += 7;
      if ((x & 0x80) === 0) return v;
    }
    return v;
  }
  str() {
    const h = this.u();
    const n = h >> 1;
    const raw = this.b.slice(this.p, this.p + n);
    this.p += n;
    if (h & 1) return "";
    return new TextDecoder().decode(raw);
  }
  skipAttrs() {
    const n = this.u();
    for (let i = 0; i < n; i++) {
      const key = this.u();
      const cls = key & 3;
      if ((key >> 2) === 31) { this.str(); this.str(); continue; }
      if (cls === 0 || cls === 1) this.u();
      else if (cls === 2) this.str();
      else { const m = this.u(); for (let k = 0; k < m; k++) this.u(); }
    }
  }
}

export async function labelsOf(doc) {
  await load();
  const out = [];
  for (const c of doc.chunks || []) {
    if (c.type !== "x" || !c.data || !c.data.$hex) continue;
    const raw = unhex(c.data.$hex);
    const ext = c.ext_id || 0;
    try {
      if (ext === 65) out.push(...equipLabels(raw));
      if (ext === 66) out.push(lexiconLabel(raw));
    } catch (_) { /* a newer payload stays in the file and is not drawn */ }
  }
  return out.filter(Boolean);
}

function equipLabels(raw) {
  const r = new R(raw);
  r.u8();
  const flags = r.u8();
  if (flags & 4) r.u();
  if (flags & 8) r.str();
  let box = null;
  if (flags & 1) box = [r.u(), r.u(), r.u(), r.u()];
  if (flags & 2) {
    const n = r.u();
    for (let i = 0; i < n; i++) {
      const h = r.u8();
      r.str();
      if (h & 16) r.skipAttrs();
    }
  }
  const n = r.u();
  const lines = [];
  for (let i = 0; i < n; i++) {
    const h = r.u8();
    const form = h >> 6;
    const cat = h & 15;
    let text = "";
    if (form === 0) {
      const index = r.u();
      const hit = equip.find((e) => e.cat === cat && e.index === index);
      text = hit ? hit.text : `unknown model #${index}`;
    } else if (form === 1) text = r.str();
    else r.u();
    if (h & 16) r.skipAttrs();
    if (h & 32) r.str();
    if (text) lines.push(text);
  }
  return lines.length ? [{ text: lines.join("\n"), box }] : [];
}

const emojiTable = ["", "👍", "😂", "❤️", "🙏", "😊", "👋", "🔥", "✅", "😀", "🎉", "📻", "⚡", "😉", "🤝", "☕", "😃", "😄", "😁", "😆", "😅", "🤣", "🙂", "🙃", "😇", "🥰", "😍", "🤩", "😘", "😋", "😛", "😜", "🤪", "😝", "🤔", "🤐", "😐", "😑", "😶", "😏", "😒", "🙄", "😬", "😌", "😔", "😴", "😷", "🤒", "🥵", "🥶", "😎", "🤓", "😕", "😟", "🙁", "😮", "😲", "😳", "🥺", "😢", "😭", "😱", "😞", "😡", "😠", "💀", "👻", "🤖", "😈", "🫡", "🥳", "✋", "🖖", "✌️", "🤞", "☝️", "👉", "👈", "👎", "👌", "🤙", "✊", "👊", "💪", "👏", "🙌", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "💔", "✨", "⭐", "🌟", "💯", "❌", "❗", "❓", "⚠️", "⭕", "🔴", "🟢", "🔵", "💥", "💤", "💬", "➡️", "⬅️", "⬆️", "⬇️", "📡", "🔋", "🔌", "📶", "🎙️", "🎧", "📞", "📱", "💻", "🖥️", "🔦", "⏰", "🧭", "🛰️", "🗼", "📍", "🔔", "🔑", "🔒", "💡", "🔧", "🔨", "🧰", "📖", "📷", "🎵", "🔍", "🌍", "☀️", "🌤️", "⛅", "☁️", "🌧️", "⛈️", "🌩️", "❄️", "☃️", "🌪️", "🌈", "🌙", "🌊", "💧", "🌋", "🏔️", "🌲", "🌳", "🌴", "🌵", "🌸", "🌻", "🌹", "🍀", "🍁", "🐶", "🐱", "🐭", "🐻", "🐼", "🐸", "🐵", "🦊", "🦉", "🐢", "🐝", "🦋", "🍺", "🍕", "🍔", "🍎", "🎂", "🍪", "🎁", "🏆", "🎈", "⛺", "🚗", "✈️", "🚀", "🚲", "🏠", "⛵"];

function lexiconLabel(raw) {
  const r = new R(raw);
  const version = r.u8();
  if (version !== 1 && version !== 2) return null;
  const flags = r.u8();
  if (flags & 1) { r.u(); r.u(); r.u(); r.u(); }
  if (flags & 2) { r.u(); r.u(); }
  if (flags & 8) { const n = r.u(); for (let i = 0; i < n; i++) { r.u(); r.u(); } }
  const n = r.u();
  let text = "";
  for (let i = 0; i < n; i++) {
    const v = r.u();
    if (v === 0) { text += r.str(); continue; }
    const kind = v & 3;
    const index = v >> 3;
    if (v & 4) text += " ";
    if (kind === 0 && version === 2) {
      text += emojiTable[index] || `[emoji #${index}]`;
    } else if (kind === 1) {
      const hit = terms.find((t) => t.index === index);
      text += hit ? hit.text : `[term #${index}]`;
    } else if (kind === 2) {
      const hit = names.find((t) => t.index === index);
      text += hit ? hit.text : `[name #${index}]`;
    } else break;
  }
  return text ? { text, box: null } : null;
}

export async function paint(svg, doc) {
  if (!svg || !doc) return;
  svg.querySelectorAll(".dictlabel").forEach((n) => n.remove());
  const labels = await labelsOf(doc);
  let y = 36;
  for (const label of labels) {
    const x = label.box ? label.box[0] : 16;
    const yy = label.box ? label.box[1] + 16 : y;
    for (const line of label.text.split("\n")) {
      const t = document.createElementNS("http://www.w3.org/2000/svg", "text");
      t.setAttribute("class", "dictlabel");
      t.setAttribute("x", x);
      t.setAttribute("y", yy + (label.box ? 0 : 0));
      t.setAttribute("fill", "#102030");
      t.setAttribute("font-family", "sans-serif");
      t.setAttribute("font-size", "14");
      t.textContent = line;
      svg.appendChild(t);
      y += 18;
    }
  }
}

function unhex(s) {
  const o = new Uint8Array(s.length / 2);
  for (let i = 0; i < o.length; i++) o[i] = parseInt(s.substr(i * 2, 2), 16);
  return o;
}

export function hex(bytes) {
  return [...bytes].map((b) => b.toString(16).padStart(2, "0")).join("");
}
