const $ = id => document.getElementById(id);

// Native TEXT carries UTF-8. Let people read the source when a stroke font lacks a glyph.
// Display strings only from ordinary drawing operations, never as markup.
export function drawingText(doc, includeAll = false) {
  const lines = [];
  let needsFont = false;
  for (const chunk of doc?.chunks || []) {
    if (chunk.type !== "D") continue;
    for (const op of chunk.ops || []) {
      if (op[0] !== "TEXT" || typeof op[2] !== "string") continue;
      lines.push(op[2]);
      if (/[^ -~°±⌀Ωλ]/u.test(op[2])) needsFont = true;
    }
  }
  return needsFont || includeAll ? lines.join("\n") : "";
}

export function showDrawingText(section, text) {
  section.hidden = !text;
  const body = section.querySelector("pre");
  if (body.textContent !== text) {
    section.querySelector("details").open = false;
    body.textContent = text;
  }
}

// A rendered SVG names its gradients, patterns and clips g0, g1 and so on. Two copies on one
// page share those names, and a copy inside a hidden panel then wins the lookup and paints
// nothing. Give each copy its own names.
export function isolateSvgIds(svg, scope) {
  const ids = [...String(svg).matchAll(/\bid="([^"]+)"/g)].map(m => m[1]);
  if (!ids.length) return svg;
  const map = new Map(ids.map(id => [id, `${scope}-${id}`]));
  const re = /\bid="([^"]+)"|url\(#([^)\s]+)\)|href="#([^"]+)"/g;
  return String(svg).replace(re, (all, a, b, c) => {
    const key = a ?? b ?? c;
    const next = map.get(key);
    if (!next) return all;
    return a != null ? `id="${next}"` : b != null ? `url(#${next})` : `href="#${next}"`;
  });
}

let activeReview = null;
export function reviewTransmission({bytes, text, call, mode, action, sourceName, originalText = "", formReview = false}, viewOf) {
  const section = $("send-review"), trigger = document.activeElement;
  // A new request cancels the previous one. Confirmation belongs to this review alone.
  activeReview?.(false);
  const chat = !bytes && trigger?.closest("[data-monitor=threads]");
  const pane = chat || document.querySelector(".desk-composer") || $("radio") || document.querySelector("main.app-shell");
  const render = page => viewOf(bytes, page);
  const view = bytes ? render(0) : null;
  $("review-source").textContent = sourceName || (bytes ? "SCRIBE document" : "Rattlegram text");
  $("review-info").textContent = [call,mode,bytes ? bytes.length + " bytes" : ""].filter(Boolean).join(" · ");
  $("review-text").textContent = text || "";
  const textPanel = $("review-font-note");
  showDrawingText(textPanel, originalText);
  textPanel.querySelector("p").textContent = formReview
    ? "Recipient text follows the drawing’s line breaks. A reader’s font may omit some characters."
    : "Some characters may be missing from a reader’s display font. The document includes the original text.";
  textPanel.querySelector("details").open = formReview;
  const picture = $("review-picture"), pages = $("review-pages");
  picture.innerHTML = isolateSvgIds(view?.svg || "", "review");
  pages.replaceChildren(...(view?.pages || []).map((p,i) => new Option("Page " + (i+1) + (p.title ? " · "+p.title : ""),p.page)));
  pages.hidden = pages.options.length < 2;
  pages.onchange = () => { picture.innerHTML = isolateSvgIds(render(Number(pages.value)).svg, "review"); };
  $("review-confirm").textContent = action === "Simulate send" ? "Confirm simulated send" :
    action === "Play bulletin" ? "Confirm playback" : "Confirm send";
  pane.append(section);
  pane.classList.add("review-only");
  document.body.classList.add("reviewing-send");
  section.hidden = false;
  $("send-review-title").focus();
  section.scrollIntoView({block:"nearest"});
  return new Promise(resolve => {
    const cancel = () => finish(false);
    const escape = event => { if (event.key === "Escape") { event.preventDefault(); cancel(); } };
    function finish(send) {
      if (activeReview !== finish) return;
      activeReview = null;
      window.removeEventListener("hashchange",cancel);
      window.removeEventListener("pagehide",cancel);
      document.removeEventListener("keydown",escape);
      section.hidden = true;
      pane.classList.remove("review-only");
      document.body.classList.remove("reviewing-send");
      section.remove();
      document.body.append(section);
      if (trigger?.isConnected) trigger.focus({preventScroll:true});
      resolve(send);
    }
    activeReview = finish;
    $("review-back").onclick = cancel;
    $("review-confirm").onclick = () => finish(true);
    window.addEventListener("hashchange",cancel);
    window.addEventListener("pagehide",cancel);
    document.addEventListener("keydown",escape);
  });
}
