import { editions } from "./scripture-manifest.js";

const packs = new Map();
const byId = (id) => editions.find((e) => e.id === id);
const $ = (id) => document.getElementById(id);
async function loadEdition(edition) {
  if (packs.has(edition.id)) return packs.get(edition.id);
  const loading = (async () => {
    const url = new URL(edition.file, import.meta.url);
    const cache = await globalThis.caches
      ?.open("scribe-scripture-v1")
      .catch(() => null);
    async function verify(response) {
      if (!response?.ok) throw Error("Download unavailable.");
      const bytes = await response.arrayBuffer();
      const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
      if (
        bytes.byteLength !== edition.size ||
        Array.from(hash, (b) => b.toString(16).padStart(2, "0")).join("") !==
          edition.sha256
      )
        throw Error("Edition verification failed.");
      return JSON.parse(new TextDecoder().decode(bytes));
    }
    const cached = await cache?.match(url);
    if (cached) {
      try {
        return await verify(cached);
      } catch {
        await cache.delete(url);
      }
    }
    const response = await fetch(url);
    const pack = await verify(response.clone());
    await cache?.put(url, response).catch(() => {});
    return pack;
  })();
  packs.set(edition.id, loading);
  try {
    return await loading;
  } catch (error) {
    packs.delete(edition.id);
    throw error;
  }
}

function passage(pack, input) {
  const match =
    /^(.+?)\s+(\d+)(?::(\d+))?(?:\s*[-–—]\s*(?:(\d+):)?(\d+))?$/.exec(
      input.trim(),
    );
  if (!match)
    throw Error("Enter a book and chapter, a verse, or a verse range.");
  const [, book, chapter, start, endChapter, end] = match;
  const alias = book.toLowerCase() === "psalm" ? "psalms" : book.toLowerCase();
  const code = Object.keys(pack.books).find(
    (k) => k.toLowerCase() === alias || pack.books[k].toLowerCase() === alias,
  );
  if (!code || (!start && end))
    throw Error(
      "Use a book in this edition and include verse numbers for a range.",
    );
  const prefix = code + " " + Number(chapter) + ":";
  const first = pack.texts.findIndex(([, ref]) =>
    start ? ref === prefix + Number(start) : ref.startsWith(prefix),
  );
  const last = end
    ? pack.texts.findIndex(
        ([, ref]) =>
          ref ===
          code + " " + Number(endChapter || chapter) + ":" + Number(end),
      )
    : start
      ? first
      : pack.texts.findLastIndex(([, ref]) => ref.startsWith(prefix));
  if (first < 0 || last < first)
    throw Error("Check both endpoints and their order in this edition.");
  if (last - first >= 256)
    throw Error("Choose up to 256 verses per attachment.");
  return { first, last };
}
function caption(pack, first, last) {
  const [code, verse] = pack.texts[first][1].split(" ");
  const end = pack.texts[last][1].split(" ")[1];
  return (
    pack.books[code] +
    " " +
    verse +
    (last === first
      ? ""
      : "–" +
        (verse.split(":")[0] === end.split(":")[0] ? end.split(":")[1] : end)) +
    " (" +
    pack.edition +
    ")"
  );
}

// Existing §32.4 generic text entries, one per verse. The version list pins the edition.
export function verseChunk(id, first, last) {
  const out = [1, 8, 1, id, 1];
  const put = (n) => {
    while (n >= 128) {
      out.push((n % 128) + 128);
      n = Math.floor(n / 128);
    }
    out.push(n);
  };
  put(last - first + 1);
  for (let i = first; i <= last; i++) {
    put(i === first ? 51 : 55);
    put(id);
    put(i);
  }
  return {
    type: "x",
    ext_id: 66,
    cmode: 0,
    ops: [],
    data: { $hex: out.map((b) => b.toString(16).padStart(2, "0")).join("") },
  };
}
function attached(chunk) {
  if (chunk.type !== "x" || chunk.ext_id !== 66) return;
  const hex = chunk.data?.$hex || "";
  if (!hex.startsWith("010801") || hex.length > 4096) return;
  let pos = 0;
  function read() {
    let value = 0;
    for (let scale = 1; pos < hex.length && scale <= 2 ** 28; scale *= 128) {
      const byte = parseInt(hex.slice(pos, pos + 2), 16);
      pos += 2;
      value += (byte % 128) * scale;
      if (byte < 128) return value;
    }
    return NaN;
  }
  pos = 6;
  const id = read(),
    version = read(),
    count = read();
  if (
    !byId(id) ||
    version !== 1 ||
    !Number.isInteger(count) ||
    count < 1 ||
    count > 256
  )
    return;
  let first;
  for (let i = 0; i < count; i++) {
    if (read() !== (i === 0 ? 51 : 55) || read() !== id) return;
    const index = read();
    if (!Number.isSafeInteger(index)) return;
    if (i === 0) first = index;
    else if (index !== first + i) return;
  }
  if (pos === hex.length) return { id, first, last: first + count - 1 };
}

export function scriptureControls(getDoc, edit, placeLabel) {
  let current,
    ticket = 0;
  const status = $("verse-preview");
  const clear = () => {
    ticket++;
    current = null;
    status.replaceChildren();
    $("verse-attach").disabled = true;
    $("verse-label").disabled = true;
  };
  function display(pack, first, last) {
    if (!pack.texts[first] || !pack.texts[last])
      throw Error("Unknown verse index in this edition.");
    current = { pack, first, last };
    const title = caption(pack, first, last);
    const rows = pack.texts
      .slice(first, last + 1)
      .map(
        ([words, ref]) =>
          ref.split(" ")[1] + "  " + (words || "[Omitted in this edition]"),
      );
    status.textContent = title + "\n" + rows.join("\n");
    $("verse-attach").disabled = false;
    $("verse-label").disabled = false;
  }
  $("verse-query").oninput = clear;
  $("verse-edition").onchange = clear;
  $("verse-lookup").onclick = async () => {
    clear();
    const job = ticket;
    const edition = byId(Number($("verse-edition").value));
    status.textContent = "Opening " + edition.name + "…";
    try {
      const pack = await loadEdition(edition);
      if (job !== ticket) return;
      const { first, last } = passage(pack, $("verse-query").value);
      display(pack, first, last);
    } catch (error) {
      if (job === ticket) status.textContent = error.message;
    }
  };
  $("verse-attach").onclick = () => {
    if (!current) return;
    const { pack, first, last } = current;
    edit((doc) => {
      doc.caps |= 65536;
      doc.chunks.push(verseChunk(pack.id, first, last));
    });
  };
  $("verse-label").onclick = () => {
    if (current) placeLabel(caption(current.pack, current.first, current.last));
  };
  return function renderAttachments() {
    const list = $("verse-attachments");
    list.replaceChildren();
    for (const chunk of getDoc()?.chunks || []) {
      const item = attached(chunk);
      if (!item) continue;
      const button = document.createElement("button"),
        remove = document.createElement("button");
      const edition = byId(item.id);
      button.textContent =
        "Read " +
        edition.name +
        " passage (" +
        (item.last - item.first + 1) +
        " verses)";
      button.onclick = async () => {
        clear();
        const job = ticket;
        $("verse-panel").open = true;
        try {
          const pack = await loadEdition(edition);
          if (job === ticket) display(pack, item.first, item.last);
        } catch (error) {
          if (job === ticket) status.textContent = error.message;
        }
      };
      remove.textContent = "Remove passage";
      remove.onclick = () =>
        edit((doc) => {
          const at = doc.chunks.indexOf(chunk);
          if (at >= 0) doc.chunks.splice(at, 1);
        });
      list.append(button, remove);
    }
  };
}
