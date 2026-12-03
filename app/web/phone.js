// Reuse the editor and radio controls across full-screen phone destinations.
const $ = id => document.getElementById(id);
const mainPages = ["Files", "Edit", "Objects", "Send", "Receive"];
const parentPage = { Gallery: "Files", Templates: "Files", Tools: "Edit", Library: "Edit" };
const hints = { select: "Tap an object or choose it in Objects. Drag to move it.", pan: "Drag the drawing to pan.",
  arc: "Tap the centre, start, and end of the arc.", dim: "Tap two points to measure a dimension.",
  polyline: "Tap the points, then choose Finish path.", path: "Tap the route, then choose Finish path." };

export const androidShell = /Android/i.test(navigator.userAgent) && Boolean(window.__TAURI_INTERNALS__);
export function mountPhone({edit, fit, current, openBytes}) {
  if (!/Android/i.test(navigator.userAgent) && !matchMedia("(pointer: coarse) and (max-width: 800px)").matches) return null;
  document.body.classList.add("mobile");
  document.body.append($("phone-layout").content.cloneNode(true));
  const root = $("phone");
  for (const slot of root.querySelectorAll("[data-take], [data-labels]")) {
    for (const id of (slot.dataset.take ?? slot.dataset.labels).split(" ")) {
      const node = $(id);
      slot.append(slot.hasAttribute("data-labels") ? node.closest("label") : node);
    }
  }
  const replace = root.querySelector("[data-take-button]");
  const newButton = $(replace.dataset.takeButton);
  newButton.className = replace.className;
  newButton.textContent = replace.textContent;
  replace.replaceWith(newButton);
  $("save").textContent = "Save file";
  $("file").accept = "*/*";
  for (const id of ["slot-call","slot-name","slot-qth","slot-grid"]) {
    const input = $(id), label = document.createElement("label");
    label.textContent = { "slot-call":"Callsign", "slot-name":"Name", "slot-qth":"Location", "slot-grid":"Grid square" }[id];
    input.before(label); label.append(input);
  }
  for (const el of root.querySelectorAll("[data-native]")) el.hidden = !window.__TAURI_INTERNALS__;
  for (const el of root.querySelectorAll("[data-browser]")) el.hidden = Boolean(window.__TAURI_INTERNALS__);
  let ready = false, page = "Files", lastSaved = null;
  function feedback(message) {
    $("file-status").textContent = message;
    $("file-status").hidden = !message;
  }
  function update() {
    const doc = current();
    $("save").disabled = !doc?.bytes?.length;
    const name = doc?.name || "No document open";
    $("phone-doc").textContent = name;
    root.querySelector(".document-name").textContent = name;
    $("fm-send").disabled = !doc?.bytes?.length;
    $("receive-call").value = $("fm-call").value;
  }
  function canReplace() {
    const bytes = current()?.bytes;
    return !bytes || bytes === lastSaved || (lastSaved && bytes.length === lastSaved.length && bytes.every((v,i) => v === lastSaved[i])) ||
      window.confirm("Discard the unsaved changes to this document?");
  }
  function go(next, push = true) {
    if (!ready && next !== "Files") return;
    const target = root.querySelector('[data-screen="' + CSS.escape(next) + '"]');
    if (!target) return;
    if (next === "Objects" && !current()) edit();
    page = next;
    root.querySelectorAll("[data-screen]").forEach(el => { el.hidden = el !== target; });
    $("screen-title").textContent = next;
    for (const button of $("destinations").children) {
      if (button.dataset.go === (parentPage[next] || next)) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    }
    if (next === "Edit") { edit(); fit(); }
    if (next === "Send") {
      $("fm-mode").dispatchEvent(new Event("change"));
      $("send-feedback").textContent = $(window.__TAURI_INTERNALS__ ? "fm-status" : "rx-status").textContent;
    }
    if (push && history.state?.screen !== next) history.pushState({screen: next}, "");
    update();
  }
  const marks = ["▤","✎","☷","↑","↓"];
  mainPages.forEach((name,i) => {
    const b = document.createElement("button");
    b.dataset.go = name;
    const mark = document.createElement("span"); mark.setAttribute("aria-hidden","true"); mark.textContent = marks[i];
    b.append(mark, name); $("destinations").append(b);
  });
  root.addEventListener("click", e => {
    const link = e.target.closest("[data-go]");
    if (link) go(link.dataset.go);
  });
  history.replaceState({screen: "Files"}, "");
  window.addEventListener("popstate", e => go(e.state?.screen || "Files", false));
  $("phone-open").onclick = async () => {
    if (!androidShell) { $("file").click(); return; }
    try {
      const result = await window.__TAURI_INTERNALS__.invoke("open_document");
      if (result.cancelled) return;
      const bytes = Uint8Array.from(atob(result.data), ch => ch.charCodeAt(0));
      await openBytes(bytes, result.name || "Opened document");
    } catch (error) { feedback("Open failed. " + (error.message || error)); }
  };
  $("receive-call").oninput = () => {
    $("fm-call").value = $("receive-call").value;
    $("fm-call").dispatchEvent(new Event("input"));
  };
  $("fm-call").addEventListener("input", () => { $("receive-call").value = $("fm-call").value; });
  const status = $(window.__TAURI_INTERNALS__ ? "fm-status" : "rx-status");
  new MutationObserver(() => { $("send-feedback").textContent = status.textContent; }).observe(status,{childList:true,subtree:true});
  $("fit-canvas").onclick = fit;
  $("finish-shape").onclick = () => $("stage").dispatchEvent(new MouseEvent("dblclick"));
  function toolChanged(id) {
    const b = root.querySelector('[data-tool="' + id + '"]');
    $("choose-tool").textContent = "Tools · " + b.textContent;
    $("tool-help").textContent = hints[id] || (["line","rect","ellipse","arrow"].includes(id) ? "Drag across the canvas to draw." : "Tap the canvas to place " + b.textContent.toLowerCase() + ".");
    $("finish-shape").hidden = !["polyline","path"].includes(id);
  }
  $("tool-row").addEventListener("click", e => {
    const b = e.target.closest("[data-tool]");
    if (b) { toolChanged(b.dataset.tool); go("Edit"); }
  });
  for (const id of ["newdoc", "make-card"]) $(id).addEventListener("click", e => {
    if (!canReplace()) e.stopImmediatePropagation();
    else feedback("");
  }, true);
  $("newdoc").addEventListener("click", () => go("Edit"));
  $("make-card").addEventListener("click", () => { if (current()) go("Edit"); });
  $("blocks").addEventListener("click", () => go("Edit"));
  $("templates").addEventListener("click", () => go("Edit"));
  toolChanged("select");
  go("Files",false);
  // Do not accept document actions until the decoder is ready.
  root.inert = true;
  return {
    ready() { ready = true; root.inert = false; update(); },
    go, feedback, update, toolChanged,
    opened() { lastSaved = current()?.bytes; feedback(""); go("Edit"); },
    saved(bytes, name) { lastSaved = bytes; feedback("Saved " + name); },
    canReplace,
  };
}
