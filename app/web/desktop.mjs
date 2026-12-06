// Keep the receiver mounted while the operator changes or hides the sending workspace.
const key = "scribe.desktop-layout.v1";
const edges = ["right", "left", "bottom", "top"];
function readLayout() {
  let data;
  try { data = JSON.parse(localStorage.getItem(key)); } catch { /* Use device defaults. */ }
  return {
    edge: edges.includes(data?.edge) ? data.edge : "right",
    share: Number.isFinite(data?.share) ? Math.max(25, Math.min(75, data.share)) : 58,
    hidden: data?.hidden === true,
  };
}
export function mountDesktop(monitor, onFormReview) {
  document.body.classList.add("station-desktop");
  const layout = readLayout();
  const main = document.getElementById("app-main"), header = document.querySelector(".mast-actions");
  const shell = document.createElement("div");
  shell.className = "desk-layout";
  shell.innerHTML = `<div class="desk-receiver"></div>
    <div class="desk-splitter" role="separator" aria-label="Resize send pane" aria-valuemin="25" aria-valuemax="75" tabindex="0"></div>
    <section class="desk-composer" id="desk-composer" aria-label="Send pane">
      <header class="pane-bar"><h2 draggable="true" title="Drag to dock the send pane">Send pane</h2><div class="pane-controls">
        <label>Dock<select aria-label="Dock send pane"><option value="right">Right</option><option value="left">Left</option><option value="bottom">Bottom</option><option value="top">Top</option></select></label>
        <button type="button" class="hide-pane" aria-label="Hide send pane">Hide</button></div></header></section>`;
  main.before(shell);
  const receiver = shell.querySelector(".desk-receiver"), composer = shell.querySelector(".desk-composer");
  receiver.append(monitor.panel);
  const splitter = shell.querySelector(".desk-splitter"), dock = composer.querySelector("select");
  const nav = document.querySelector(".destinations");
  composer.append(nav, main);
  nav.querySelector('[data-nav="radio"]').textContent = "Send";
  nav.querySelector('[data-nav="radio"]').href = "#send";
  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.setAttribute("aria-controls", "desk-composer");
  header.prepend(toggle);
  const frame = document.createElement("iframe");
  frame.id = "desktop-forms";
  frame.title = "Forms workspace";
  frame.hidden = true;
  composer.append(frame);
  frame.addEventListener("reviewform", event => onFormReview(event.detail).catch(error => {
    frame.contentDocument.getElementById("status").textContent = error.message;
  }));
  const vertical = () => layout.edge === "right" || layout.edge === "left";
  function paint(save = true) {
    shell.dataset.edge = layout.edge;
    shell.classList.toggle("pane-hidden", layout.hidden);
    composer.hidden = splitter.hidden = layout.hidden;
    shell.style.setProperty("--send-share", layout.share + "%");
    splitter.setAttribute("aria-orientation", vertical() ? "vertical" : "horizontal");
    splitter.setAttribute("aria-valuenow", Math.round(layout.share));
    splitter.setAttribute("aria-valuetext", Math.round(layout.share) + "% send pane");
    dock.value = layout.edge;
    toggle.textContent = "Show send pane";
    toggle.hidden = !layout.hidden;
    toggle.setAttribute("aria-expanded", String(!layout.hidden));
    if (save) try { localStorage.setItem(key, JSON.stringify(layout)); } catch { /* Resizing still works. */ }
  }
  function setHidden(hidden) { layout.hidden = hidden; paint(); }
  toggle.onclick = () => setHidden(!layout.hidden);
  composer.querySelector(".hide-pane").onclick = () => { setHidden(true); toggle.focus(); };
  dock.onchange = () => { layout.edge = dock.value; paint(); };
  const clamp = value => Math.max(25, Math.min(75, value));
  const leading = () => layout.edge === "left" || layout.edge === "top";
  function resize(event) {
    const r = shell.getBoundingClientRect();
    const ratio = vertical() ? (event.clientX - r.left) / r.width : (event.clientY - r.top) / r.height;
    layout.share = clamp(100 * (leading() ? ratio : 1 - ratio));
    paint(false);
  }
  splitter.onpointerdown = event => {
    if (event.button !== 0) return;
    splitter.setPointerCapture(event.pointerId);
    shell.classList.add("resizing");
  };
  splitter.onpointermove = event => { if (splitter.hasPointerCapture(event.pointerId)) resize(event); };
  splitter.onlostpointercapture = () => { shell.classList.remove("resizing"); paint(); };
  splitter.onkeydown = event => {
    const axis = vertical() ? ["ArrowLeft", "ArrowRight"] : ["ArrowUp", "ArrowDown"];
    if (![...axis, "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    if (event.key === "Home" || event.key === "End") layout.share = event.key === "Home" ? 25 : 75;
    else layout.share = clamp(layout.share + (event.key === axis[1] ? 1 : -1) * (leading() ? 1 : -1) * 5);
    paint();
  };
  let moving = false;
  composer.querySelector("h2").ondragstart = event => {
    moving = true;
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", "Send pane");
    shell.classList.add("moving-pane");
  };
  function edgeAt(event) {
    const r = shell.getBoundingClientRect(), x = (event.clientX - r.left) / r.width, y = (event.clientY - r.top) / r.height;
    return [["left",x],["right",1-x],["top",y],["bottom",1-y]].sort((a,b) => a[1]-b[1])[0][0];
  }
  shell.ondragover = event => {
    if (!moving) return;
    event.preventDefault(); shell.dataset.drop = edgeAt(event);
  };
  function endDrag() { moving = false; delete shell.dataset.drop; shell.classList.remove("moving-pane"); }
  shell.ondragend = endDrag;
  shell.ondrop = event => {
    if (!moving) return;
    event.preventDefault(); layout.edge = edgeAt(event); endDrag(); paint();
  };
  paint(false);
  function showForms(show) {
    main.hidden = show;
    frame.hidden = !show;
    if (show && !frame.getAttribute("src")) frame.src = "custom-forms.html";
    for (const link of nav.querySelectorAll("a")) {
      if (show) {
        if (link.id === "custom-forms") link.setAttribute("aria-current", "page");
        else link.removeAttribute("aria-current");
      } else if (link.id === "custom-forms") link.removeAttribute("aria-current");
    }
  }
  return {
    showForms,
    reveal() { if (layout.hidden) setHidden(false); },
    openForms(href) {
      const url = new URL(href, location.href);
      // Opening the Forms tab resumes the embedded draft, even after hiding the pane.
      const same = frame.contentWindow?.location.href === url.href;
      if (url.search && !same) {
        const leave = new Event("replaceform", {cancelable:true});
        if (!frame.dispatchEvent(leave)) return false;
        frame.src = url.href;
      }
      showForms(true);
      if (layout.hidden) setHidden(false);
      return true;
    },
  };
}
