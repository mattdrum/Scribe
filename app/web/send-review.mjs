const $ = id => document.getElementById(id);

// Native TEXT carries UTF-8. Let people read the source when a stroke font lacks a glyph.
// Display strings only from ordinary drawing operations, never as markup.
export function drawingText(doc) {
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
  return needsFont ? lines.join("\n") : "";
}

export function showDrawingText(section, text) {
  section.hidden = !text;
  const body = section.querySelector("pre");
  if (body.textContent !== text) {
    section.querySelector("details").open = false;
    body.textContent = text;
  }
}

export function reviewTransmission({bytes, text, call, mode, action, sourceName, originalText = ""}, viewOf) {
  const dialog = $("send-review");
  if (dialog.open) return Promise.resolve(false);
  $("review-source").textContent = sourceName || (bytes ? "SCRIBE document" : "Rattlegram text");
  $("review-info").textContent = [call, mode, bytes ? bytes.length + " bytes" : ""].filter(Boolean).join(" · ");
  $("review-text").textContent = text || "";
  showDrawingText($("review-font-note"), originalText);
  $("review-picture").replaceChildren();
  $("review-pages").replaceChildren();
  $("review-pages").hidden = true;
  if (bytes) {
    const view = viewOf(bytes, 0);
    $("review-picture").innerHTML = view.svg;
    if (view.pages?.length > 1) {
      const selector = $("review-pages");
      selector.hidden = false;
      for (const [i, page] of view.pages.entries()) selector.add(new Option(`Page ${i + 1}${page.title ? " · " + page.title : ""}`, page.page));
      selector.onchange = () => { $("review-picture").innerHTML = viewOf(bytes, Number(selector.value)).svg; };
    }
  }
  $("review-confirm").textContent = action;
  dialog.returnValue = "back";
  dialog.showModal();
  return new Promise(resolve => dialog.addEventListener("close", () => resolve(dialog.returnValue === "send"), {once: true}));
}
