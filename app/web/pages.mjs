// Presentation and editor helpers for existing G chunks and LINK action 1.
const MAX_PAGE = 0xffffffff;
const validPage = id => Number.isInteger(id) && id >= 0 && id <= MAX_PAGE;

export function drawingPages(doc) {
  let id = 0;
  return (doc?.chunks || []).map(chunk => {
    if (chunk.type === "G") id = chunk.page;
    return id;
  });
}

export function drawInsertionIndex(doc, page) {
  // Insert at the end of the selected page's first section, before the next G.
  const chunks = doc.chunks;
  const start = page === 0 ? 0 : chunks.findIndex(c => c.type === "G" && c.page === page) + 1;
  const next = chunks.findIndex((c, i) => i >= start && c.type === "G");
  return next < 0 ? chunks.length : next;
}

function pageTarget(link) {
  if (link.action !== 1 || typeof link.target !== "string" ||
      !/^[0-9]{1,10}$/.test(link.target)) return null;
  const n = Number(link.target);
  return validPage(n) ? n : null;
}

export function createPageNav(go) {
  const nav = document.getElementById("page-nav");
  const count = document.getElementById("page-count");
  const prev = document.getElementById("page-prev");
  const next = document.getElementById("page-next");
  const list = document.getElementById("page-links");
  let pages = new Map(), order = [], active = 0;
  prev.onclick = () => { const id = order[active - 1]; if (id !== undefined) go(id); };
  next.onclick = () => { const id = order[active + 1]; if (id !== undefined) go(id); };
  return {
    show(view, page) {
      nav.hidden = !view?.pages?.length;
      list.replaceChildren();
      pages = new Map();
      for (const entry of view?.pages || []) {
        if (validPage(entry.page) && !pages.has(entry.page)) pages.set(entry.page, entry.title);
      }
      order = Array.from(pages.keys());
      active = order.indexOf(page);
      prev.disabled = active <= 0;
      next.disabled = active < 0 || active >= order.length - 1;
      const title = pages.get(page);
      count.textContent = active < 0 ? "Page unavailable" :
        `Page ${active + 1} of ${order.length}${title ? " · " + title : ""}`;
      if (view?.pages?.some(entry => !validPage(entry.page))) {
        count.textContent += " · Some page IDs are unsupported.";
      }
      let unavailable = false;
      const seen = new Set();
      for (const link of view?.links || []) {
        if (link.action !== 1) continue;
        const target = pageTarget(link);
        if (target === null || !pages.has(target)) { unavailable = true; continue; }
        if (seen.has(target)) continue;
        seen.add(target);
        // Keep the page link list small; all pages remain navigable by Next.
        if (seen.size > 128) break;
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = "Go to " + (pages.get(target) || `page ${order.indexOf(target) + 1}`);
        button.onclick = () => go(target);
        list.append(button);
      }
      if (unavailable || seen.size > 128) {
        const message = document.createElement("span");
        message.textContent = "Some page links are unavailable here. Use the page controls.";
        list.append(message);
      }
    },
    activateAt(links, x, y) {
      // Last painted region wins; out-of-document links are inert.
      for (let index = (links?.length || 0) - 1; index >= 0; index--) {
        const link = links[index];
        const target = pageTarget(link);
        if (target === null || !pages.has(target)) continue;
        if (x >= Math.min(link.x0, link.x1) && x <= Math.max(link.x0, link.x1) &&
            y >= Math.min(link.y0, link.y1) && y <= Math.max(link.y0, link.y1)) {
          go(target);
          return true;
        }
      }
      return false;
    },
  };
}
