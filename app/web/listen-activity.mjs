// Listen activity panel: a live status line plus a small collapsible log, newest first.
// The wording comes from the shared listen log (app/fm/src/listen.rs), native or in wasm.

export const MAX_LINES = 50;

const clock = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });

export function createListenActivity(anchor, { status } = {}) {
  const box = document.createElement("details");
  box.className = "listen-activity";
  box.open = true;
  box.hidden = true;
  const summary = document.createElement("summary");
  summary.textContent = "Activity";
  summary.title = "What the receiver is doing, newest first";
  const statusLine = document.createElement("p");
  statusLine.className = "listen-activity-status";
  statusLine.setAttribute("role", "status");
  const list = document.createElement("ol");
  list.className = "listen-activity-log";
  list.setAttribute("aria-label", "Listen activity");
  box.append(summary, statusLine, list);
  anchor.after(box);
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
    /** Add events ({kind, text}) and/or set the status line. */
    add(events, statusText) {
      const when = new Date();
      for (const ev of events || []) lines.push({ kind: ev.kind, text: ev.text, when });
      if (lines.length > MAX_LINES) lines = lines.slice(lines.length - MAX_LINES);
      if (typeof statusText === "string" && statusText) {
        statusLine.textContent = statusText;
        if (status && status.textContent !== statusText) status.textContent = statusText;
      }
      render();
    },
    clear() { lines = []; statusLine.textContent = ""; render(); },
  };
}
