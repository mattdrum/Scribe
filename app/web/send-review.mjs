import {cardPlayback} from "./animation-playback.mjs";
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

let activeReview = null;
export function reviewTransmission({bytes, text, call, mode, action, sourceName, originalText = ""}, viewOf, doc) {
  if (activeReview) return Promise.resolve(false);
  const section = $("send-review"), trigger = document.activeElement;
  const chat = !bytes && trigger?.closest("[data-monitor=threads]");
  const pane = chat || document.querySelector(".desk-composer") || $("radio") || document.querySelector("main.app-shell");
  const render = (page, time=0) => viewOf(bytes,page,time);
  const view = bytes ? render(0) : null;
  $("review-source").textContent = sourceName || (bytes ? "SCRIBE document" : "Rattlegram text");
  $("review-info").textContent = [call,mode,bytes ? bytes.length + " bytes" : ""].filter(Boolean).join(" · ");
  $("review-text").textContent = text || "";
  showDrawingText($("review-font-note"),originalText);
  const picture = $("review-picture"), pages = $("review-pages");
  picture.innerHTML = view?.svg || "";
  pages.replaceChildren(...(view?.pages || []).map((p,i) => new Option("Page " + (i+1) + (p.title ? " · "+p.title : ""),p.page)));
  pages.hidden = pages.options.length < 2;
  let dispose = () => {};
  function playPage(first) {
    dispose();
    picture.innerHTML = first?.svg || "";
    dispose = cardPlayback($("review-playback"),first || {},doc,
      time => { picture.innerHTML = render(Number(pages.value),time).svg; });
  }
  pages.onchange = () => playPage(render(Number(pages.value)));
  $("review-confirm").textContent = action === "Simulate send" ? "Confirm simulated send" :
    action === "Play bulletin" ? "Confirm playback" : "Confirm send";
  pane.append(section);
  pane.classList.add("review-only");
  document.body.classList.add("reviewing-send");
  section.hidden = false;
  playPage(view);
  $("send-review-title").focus();
  section.scrollIntoView({block:"nearest"});
  return new Promise(resolve => {
    const cancel = () => finish(false);
    const escape = event => { if (event.key === "Escape") { event.preventDefault(); cancel(); } };
    function finish(send) {
      if (activeReview !== finish) return;
      activeReview = null;
      dispose();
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
