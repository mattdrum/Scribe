import {showDrawingText} from "./send-review.mjs";
import {fetchBytes} from "./receive-input.mjs";
import {cardPlayback} from "./card-playback.mjs";
import {addressedToStation} from "./address-match.mjs";
import {station} from "./station.mjs";

export function createMonitor(session, {review, viewOf, readText, decode, onReceipt}) {
  const panel = document.createElement("section");
  panel.className = "quill-monitor";
  panel.setAttribute("aria-label", "QUILL receive pane");
  panel.innerHTML = `
    <header class="monitor-header"><div><h2>Station monitor</h2><p class="link-state">QUILL · Disconnected</p></div>
      <button type="button" class="replay-toggle">Start replay</button></header>
    <p class="monitor-note"></p>
    <dl class="monitor-totals"><div><dt>Stations heard</dt><dd>0</dd></div><div><dt>Cards received</dt><dd>0</dd></div><div><dt>Chat messages</dt><dd>0</dd></div></dl>
    <nav class="monitor-tabs" aria-label="Receive views"><button data-view="activity">Received data</button><button data-view="threads">Conversations</button><button data-view="net">Net stats</button></nav>
    <section data-monitor="activity"><h3>Received data</h3><label><input type="checkbox" class="to-me"> To me</label><ol class="event-list"></ol></section>
    <section data-monitor="threads" hidden><h3>Conversations</h3><label>Station<select class="peer"></select></label>
      <ol class="conversation"></ol><form class="quill-compose"><label>Chat message<textarea maxlength="500" rows="2" placeholder="Write a message"></textarea></label>
      <button class="primary" type="submit" disabled>Review simulated message</button></form></section>
    <section data-monitor="net" hidden><h3>Net observations</h3><p class="net-summary"></p><div class="net-table"></div></section>
    <p class="monitor-status" role="status"></p>
    <dialog class="receipt-view" aria-labelledby="quill-card-title"><h2 id="quill-card-title">Received card</h2><p></p>
      <select aria-label="Card page" hidden></select><div class="receipt-picture"></div><div class="receipt-playback" hidden><button data-play type="button">Play</button> <button data-stop type="button" hidden>Stop</button></div><div class="receipt-text text-copy" hidden><details><summary>Read document text</summary><pre dir="auto"></pre></details></div>
      <form method="dialog"><button type="submit" autofocus>Close receipt</button></form></dialog>`;
  const find = selector => panel.querySelector(selector);
  const all = selector => [...panel.querySelectorAll(selector)];
  const receiptDialog = find(".receipt-view");
  document.body.append(receiptDialog);
  const peer = find(".peer"), draft = find("textarea"), submit = find("[type=submit]");
  const status = find(".monitor-status"), receipts = find(".event-list");
  let view = "activity";
  function label(text, tag = "span") { const node = document.createElement(tag); node.textContent = text; return node; }
  function choose(name) {
    view = name;
    for (const section of all("[data-monitor]")) section.hidden = section.dataset.monitor !== name;
    for (const button of all("[data-view]")) button.setAttribute("aria-pressed", String(button.dataset.view === name));
  }
  for (const button of all("[data-view]")) button.onclick = () => choose(button.dataset.view);
  find(".replay-toggle").onclick = () => session.state.active ? session.stop() : session.start();
  const shortTime = new Intl.DateTimeFormat(undefined, {hour: "2-digit", minute: "2-digit"});
  let receiptFrame, receiptRequest = 0;
  const receiptPlayer = cardPlayback(receiptDialog.querySelector(".receipt-playback"),
    seconds => receiptFrame?.(seconds), error => { status.textContent = error.message; });
  receiptDialog.addEventListener("close", () => { receiptPlayer.reset(); receiptFrame = null; });
  async function openReceipt(entry) {
    const request = ++receiptRequest;
    try {
      const bytes = entry.bytes || await fetchBytes(entry.file);
      if (request !== receiptRequest) return;
      const render = (seconds, page) => viewOf(bytes, seconds, page, null);
      const picture = render(0, 0), display = receiptDialog.querySelector(".receipt-picture");
      receiptDialog.querySelector("h2").textContent = !entry.file ? "Last simulated card" : "Received card";
      receiptDialog.querySelector("p").textContent = entry.station + " · " + entry.title + " · Replay";
      showDrawingText(receiptDialog.querySelector(".receipt-text"), readText(bytes));
      const pages = receiptDialog.querySelector("select");
      pages.hidden = !(picture.pages?.length > 1);
      pages.replaceChildren(...(picture.pages || []).map((p,i) => new Option("Page " + (i + 1), p.page)));
      const doc = picture.audio?.length ? decode(bytes) : null;
      function showPage(view) {
        receiptPlayer.reset();
        display.innerHTML = view.svg;
        receiptFrame = view.timeline?.duration_ms ? seconds => {
          display.innerHTML = render(seconds, Number(pages.value)).svg;
        } : null;
        receiptPlayer.configure(view, doc);
        receiptPlayer.autoplay();
      }
      pages.onchange = () => showPage(render(0, Number(pages.value)));
      receiptDialog.showModal();
      showPage(picture);
    } catch (error) { status.textContent = error.message; }
  }
  function row(entry) {
    const li = document.createElement("li");
    const heading = label(entry.outgoing ? "You → " + entry.station : entry.station, "strong");
    const time = label(shortTime.format(entry.when), "time");
    time.dateTime = entry.when.toISOString();
    li.append(heading, time);
    if (entry.type === "card" && !entry.outgoing) {
      const button = label("Open " + entry.title, "button");
      button.type = "button";
      button.onclick = () => openReceipt(entry);
      if (entry.toMe) li.append(label("To you", "strong"));
      li.append(button);
    } else {
      const body = entry.type === "heard" ? `Heartbeat · lane ${entry.lane} · ${entry.grid}` :
        entry.type === "card" ? `Simulated card · ${entry.title} · ${entry.bytes} bytes` : entry.text;
      li.append(label(body, "p"));
    }
    return li;
  }
  function render() {
    const {events, active, stations, cards, messages:messageCount, lanes, incomplete} = session.state;
    const chat = events.filter(e => e.type === "message");
    find(".monitor-note").textContent = active ? "Listening to replay · Prerecorded traffic and simulated sends." :
      events.length ? "Replay stopped. Session history is available." : "No QUILL modem connected. Start replay to explore a sample session.";
    find(".replay-toggle").textContent = active ? "Stop replay" : "Start replay";
    all(".monitor-totals dd").forEach((node,i) => { node.textContent = [stations.size, cards, messageCount][i]; });
    const selectedPeer = peer.value;
    peer.replaceChildren(...Array.from(stations.keys(), call => new Option(call, call)));
    if (stations.has(selectedPeer)) peer.value = selectedPeer;
    if (!stations.size) peer.add(new Option("No station heard", ""));
    const inbound = events.filter(entry => !entry.outgoing && entry.type !== "message");
    const visible = find(".to-me").checked ? inbound.filter(entry => entry.toMe) : inbound;
    receipts.replaceChildren(...visible.reverse().map(row));
    if (!inbound.length) receipts.append(label("No received data in this session.", "li"));
    const messages = chat.filter(e => e.station === peer.value);
    find(".conversation").replaceChildren(...messages.map(row));
    if (!messages.length) find(".conversation").append(label("No messages with this station.", "li"));
    find(".net-summary").textContent = `${lanes.size} observed lanes · ${incomplete} incomplete transfers`;
    const table = document.createElement("table");
    const header = table.createTHead().insertRow();
    for (const name of ["Station", "Grid", "Lane", "SNR"]) header.append(label(name, "th"));
    const body = table.createTBody();
    for (const heard of stations.values()) {
      const tr = body.insertRow();
      for (const value of [heard.station, heard.grid, heard.lane, heard.snr + " dB"]) tr.insertCell().textContent = value;
    }
    find(".net-table").replaceChildren(stations.size ? table : label("No station measurements."));
    submit.disabled = !active || !peer.value || !draft.value.trim();
    choose(view);
  }
  find(".to-me").onchange = render;
  peer.onchange = render;
  draft.oninput = () => { submit.disabled = !session.state.active || !peer.value || !draft.value.trim(); };
  find(".quill-compose").onsubmit = async event => {
    event.preventDefault();
    const {active, generation} = session.state;
    const text = draft.value, target = peer.value;
    if (!active || !target || !text.trim()) return;
    try {
      const ok = await review({text, call: station().call || "Local station", mode: "QUILL replay · To " + target,
        sourceName: "Simulated chat", action: "Simulate send"});
      if (!ok) return;
      session.simulate({type: "message", station: target, text}, generation);
      if (draft.value === text) draft.value = "";
      draft.oninput();
      status.textContent = "Simulated message added to the conversation.";
    } catch (error) { status.textContent = error.message; }
  };
  session.subscribe((state, entry) => {
    if (entry?.type === "card" && !entry.outgoing) {
      const mark = bytes => {
        let msg;
        if (bytes) {
          try { msg = decode(bytes)?.msg; } catch { /* Preview may still be available. */ }
        }
        entry.toMe = addressedToStation(msg, entry.station);
        const title = msg?.subject || entry.title;
        if (entry.toMe) status.textContent = title + " · To you";
        onReceipt?.(title, entry.toMe, bytes);
      };
      // Read the header for the mark without holding the card: opening the receipt fetches the file again.
      if (entry.bytes) mark(entry.bytes);
      else if (entry.file) fetchBytes(entry.file).then(mark, () => mark(null));
      else mark(null);
    }
    render();
  });
  return {panel, choose, openSent:openReceipt};
}
