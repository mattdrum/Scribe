// Listen activity panel: a live status line plus a small collapsible log, newest first.
// The wording comes from the shared listen log (app/fm/src/listen.rs), native or in wasm.

export const MAX_LINES = 50;

const clock = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });

export function createListenActivity(anchor, { status } = {}) {
  const box = document.createElement("div");
  box.className = "listen-activity";
  box.hidden = true;
  const statusLine = document.createElement("p");
  statusLine.className = "listen-activity-status";
  statusLine.setAttribute("role", "status");
  const bar = document.createElement("div");
  bar.className = "listen-progress";
  bar.setAttribute("role", "progressbar");
  bar.setAttribute("aria-label", "Bulletin progress");
  bar.setAttribute("aria-valuemin", "0");
  bar.dataset.state = "idle";
  const details = document.createElement("details");
  details.className = "listen-details";
  const summary = document.createElement("summary");
  summary.textContent = "Details";
  summary.title = "Listen activity, newest first";
  const list = document.createElement("ol");
  list.className = "listen-activity-log";
  list.setAttribute("aria-label", "Listen activity");
  details.append(summary, list);
  box.append(statusLine, bar, details);
  anchor.after(box);
  let progress = null;

  function renderBar() {
    const p = progress || { state: "idle", needed: 0, received: 0, rebuilt: 0, have: 0, slots: [] };
    bar.dataset.state = p.state;
    const needed = Number(p.needed) || 0;
    if ((p.state === "receiving" || p.state === "complete") && needed > 0) {
      let slots = Array.isArray(p.slots) ? p.slots.slice(0, needed) : [];
      while (slots.length < needed) slots.push("missing");
      // Parity frames held before they rebuild anything extend the filled part.
      let parityHeld = Math.max(0, Math.min(needed, Number(p.have) || 0) - slots.filter(x => x !== "missing").length);
      slots = slots.map(x => {
        if (x === "missing" && parityHeld > 0) { parityHeld--; return "parity"; }
        return x;
      });
      bar.replaceChildren(...slots.map(kind => {
        const seg = document.createElement("span");
        seg.dataset.slot = kind;
        return seg;
      }));
      const filled = slots.filter(x => x !== "missing").length;
      bar.setAttribute("aria-valuemax", String(needed));
      bar.setAttribute("aria-valuenow", String(p.state === "complete" ? needed : filled));
      const rebuilt = slots.filter(x => x === "rebuilt").length;
      bar.setAttribute("aria-valuetext", `${p.state === "complete" ? needed : filled} of ${needed} frames` +
        (rebuilt ? `, ${rebuilt} rebuilt by parity` : ""));
    } else {
      bar.replaceChildren();
      bar.removeAttribute("aria-valuenow");
      bar.removeAttribute("aria-valuetext");
      if (p.state === "listening") bar.removeAttribute("aria-valuemax");
      else bar.setAttribute("aria-valuemax", "1");
    }
  }
  let lines = [];

  function render() {
    list.replaceChildren(...lines.slice().reverse().map(line => {
      const li = document.createElement("li");
      li.dataset.kind = line.kind || "";
      const time = document.createElement("time");
      time.dateTime = line.when.toISOString();
      time.textContent = clock.format(line.when);
      const text = document.createElement("span");
      text.textContent = line.text;
      li.append(time, text);
      return li;
    }));
  }

  return {
    element: box,
    show() { box.hidden = false; },
    /** Add events ({kind, text}) and/or set the status line and progress bar. */
    add(events, statusText, progressState) {
      if (progressState && typeof progressState === "object") {
        progress = progressState;
        renderBar();
      }
      const when = new Date();
      for (const ev of events || []) lines.push({ kind: ev.kind, text: ev.text, when });
      if (lines.length > MAX_LINES) lines = lines.slice(lines.length - MAX_LINES);
      if (typeof statusText === "string" && statusText) {
        statusLine.textContent = statusText;
        if (status && status.textContent !== statusText) status.textContent = statusText;
      }
      render();
    },
    clear() { lines = []; statusLine.textContent = ""; progress = null; renderBar(); render(); },
  };
}
