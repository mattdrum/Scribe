const $ = id => document.getElementById(id);

export function reviewTransmission({bytes, text, call, mode, action, sourceName, imageText = []}, viewOf) {
  const dialog = $("send-review");
  if (dialog.open) return Promise.resolve(false);
  $("review-source").textContent = sourceName || (bytes ? "SCRIBE document" : "Rattlegram text");
  $("review-info").textContent = [call, mode, bytes ? bytes.length + " bytes" : ""].filter(Boolean).join(" · ");
  $("review-text").textContent = text || "";
  const note = $("review-image-note");
  if (note) {
    note.hidden = !imageText.length;
    note.querySelector("details").open = false;
    $("review-image-lines").replaceChildren(...imageText.map(line => {
      const item = document.createElement("li");
      item.textContent = line;
      return item;
    }));
  }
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
