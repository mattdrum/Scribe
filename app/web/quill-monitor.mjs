import {cardPlayback} from "./animation-playback.mjs";
import {channelChat} from "./channel-chat.mjs";
import {showDrawingText} from "./send-review.mjs";
import {fetchBytes} from "./receive-input.mjs";
import {station} from "./station.mjs";

export function createMonitor(session, {review, viewOf, readText, composeFm, decode}) {
  const panel = document.createElement("section");
  panel.className = "quill-monitor";
  panel.setAttribute("aria-label", "QUILL receive pane");
  panel.innerHTML = `
    <header class="monitor-header"><div><h2>Station monitor</h2><p class="link-state">QUILL · Disconnected</p></div>
      <button type="button" class="replay-toggle">Start replay</button></header>
    <p class="monitor-note"></p>
    <dl class="monitor-totals"><div><dt>Stations heard</dt><dd>0</dd></div><div><dt>Cards received</dt><dd>0</dd></div><div><dt>Chat messages</dt><dd>0</dd></div></dl>
    <nav class="monitor-tabs" aria-label="Receive views"><button data-view="activity">Received data</button><button data-view="threads">Conversations</button><button data-view="net">Net stats</button></nav>
    <section data-monitor="activity"><h3>Received data</h3><ol class="event-list"></ol></section>
    <section data-monitor="threads" hidden></section>
    <section data-monitor="net" hidden><h3>Net observations</h3><p class="net-summary"></p><div class="net-table"></div></section>
    <p class="monitor-status" role="status"></p>
    <dialog class="receipt-view" aria-labelledby="quill-card-title"><h2 id="quill-card-title">Received card</h2><p></p>
      <select aria-label="Card page" hidden></select><div class="receipt-picture"></div><div class="receipt-playback playback-controls" hidden></div><div class="receipt-text text-copy" hidden><details><summary>Read document text</summary><pre dir="auto"></pre></details></div>
      <form method="dialog"><button type="submit" autofocus>Close receipt</button></form></dialog>`;
  const find = selector => panel.querySelector(selector);
  const all = selector => [...panel.querySelectorAll(selector)];
  const receiptDialog = find(".receipt-view");
  document.body.append(receiptDialog);
  const chat = channelChat(find('[data-monitor="threads"]'), {review, session, station, composeFm});
  const status = find(".monitor-status"), receipts = find(".event-list");
  let view = "activity", source = "quill";
  const hf = {stations:new Map(), lanes:new Set(), objects:0};
  const audioMessages = {hf:0, fm:0};
  function label(text, tag = "span") { const node = document.createElement(tag); node.textContent = text; return node; }
  function choose(name) {
    view = name;
    for (const section of all("[data-monitor]")) section.hidden = section.dataset.monitor !== name;
    for (const button of all("[data-view]")) button.setAttribute("aria-pressed", String(button.dataset.view === name));
  }
  for (const button of all("[data-view]")) button.onclick = () => choose(button.dataset.view);
  find(".replay-toggle").onclick = () => session.state.active ? session.stop() : session.start();
  const shortTime = new Intl.DateTimeFormat(undefined, {hour: "2-digit", minute: "2-digit"});
  async function openReceipt(entry) {
    try {
      const bytes = entry.bytes || await fetchBytes(entry.file);
      const render = (page,time=0) => viewOf(bytes,time,page,null);
      const picture = render(0), display = receiptDialog.querySelector(".receipt-picture");
      receiptDialog.querySelector("h2").textContent = entry.live || !entry.bytes ? "Received card" : "Last simulated card";
      receiptDialog.querySelector("p").textContent = entry.live ? entry.title + " · " + entry.live : entry.station + " · " + entry.title + " · Replay";
      display.innerHTML = picture.svg;
      showDrawingText(receiptDialog.querySelector(".receipt-text"), readText(bytes));
      const pages = receiptDialog.querySelector("select");
      pages.hidden = !(picture.pages?.length > 1);
      pages.replaceChildren(...(picture.pages || []).map((p,i) => new Option("Page " + (i + 1), p.page)));
      let dispose = () => {};
      function showPage(page,first) {
        dispose();
        display.innerHTML = first.svg;
        dispose = cardPlayback(receiptDialog.querySelector(".receipt-playback"), first, decode(bytes),
          time => { display.innerHTML = render(page,time).svg; });
      }
      pages.onchange = () => showPage(Number(pages.value),render(Number(pages.value)));
      showPage(0,picture);
      receiptDialog.addEventListener("close",() => dispose(),{once:true});
      receiptDialog.showModal();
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
    const replayView = source === "quill", hfView = source === "hf";
    let summary, columns, measurements, counts;
    if (replayView) {
      find(".monitor-note").textContent = active ? "Listening to replay · Prerecorded traffic and simulated sends." :
        events.length ? "Replay stopped. Session history is available." : "No QUILL modem connected. Start replay to explore a sample session.";
      const inbound = events.filter(entry => !entry.outgoing && entry.type !== "message");
      receipts.replaceChildren(...inbound.slice().reverse().map(row));
      if (!inbound.length) receipts.append(label("No received data in this session.", "li"));
      summary = lanes.size + " observed lanes · " + incomplete + " incomplete transfers";
      counts = [stations.size, cards, messageCount];
      columns = ["Station", "Grid", "Lane", "SNR"];
      measurements = Array.from(stations.values(), h => [h.station, h.grid, h.lane, h.snr + " dB"]);
    } else {
      find(".monitor-note").textContent = hfView ? "Local mono receiver audio" : "Local FM / Rattlegram audio";
      summary = hfView ? hf.lanes.size + " observed HF lanes" : "FM / Rattlegram audio";
      counts = [hf.stations.size,hf.objects,audioMessages.hf];
      columns = ["Station","Grid","Lane"];
      measurements = hfView ? Array.from(hf.stations.values(), h => [h.call,h.grid,h.lane+1]) : [];
    }
    find(".replay-toggle").textContent = active ? "Stop replay" : "Start replay";
    find(".monitor-totals").hidden = source === "fm";
    all(".monitor-totals dt")[1].textContent = hfView ? "Verified objects" : "Cards received";
    all(".monitor-totals dd").forEach((node,i) => {node.textContent = counts[i];});
    find(".net-summary").textContent = summary;
    const table = document.createElement("table"), header = table.createTHead().insertRow();
    for (const column of columns) header.append(label(column,"th"));
    const body = table.createTBody();
    for (const fields of measurements) {
      const tr = body.insertRow();
      for (const field of fields) tr.insertCell().textContent = field;
    }
    find(".net-table").replaceChildren(measurements.length ? table : label("No station measurements."));
    receipts.hidden = !replayView;
    chat.render();
    choose(view);
  }
  session.subscribe(render);
  return {panel, choose, openSent:openReceipt,
    openReceived(bytes,title,live) { return openReceipt({bytes,title,live}); },
    setSource(value) { source = value; render(); },
    hfEvent(event) {
      hf.lanes.add(event.lane);
      if (event.type === "object") hf.objects++;
      if (event.type === "heard") {
        hf.stations.delete(event.call);
        hf.stations.set(event.call,event);
        if (hf.stations.size > 128) hf.stations.delete(hf.stations.keys().next().value);
      }
      if (source === "hf") render();
    },
    audioMessage(call,text,direct=false) {
      audioMessages[direct ? "hf" : "fm"]++;
      chat.audioMessage(call,text,direct);
    },
  };
}
