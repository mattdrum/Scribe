// Conversation routing is display state for the replay adapter. FM audio traffic is public.
export function channelChat(root, { review, session, station, composeFm }) {
  root.innerHTML = `<div class="chat-heading"><h3>Conversations</h3>
    <nav aria-label="Message views"><button type="button" data-scope="all">All channels</button><button type="button" data-scope="public">Public messages</button><button type="button" data-scope="direct">Direct messages</button></nav></div>
    <label class="chat-target" hidden><span></span><select></select></label>
    <ol class="conversation" role="log" aria-label="Messages" aria-live="polite" aria-relevant="additions"></ol>
    <form class="quill-compose" hidden><label><span>Chat message</span><textarea maxlength="500" rows="2" placeholder="Write a message"></textarea></label>
      <button class="primary" type="submit" disabled>Review simulated message</button></form>
    <button class="fm-reply" type="button" hidden>Compose public FM message</button>
    <p class="chat-feedback" role="status"></p>`;
  const target = root.querySelector("select"),
    filter = target.parentElement;
  const compose = root.querySelector("form"),
    draft = root.querySelector("textarea");
  const submit = compose.querySelector("button"),
    log = root.querySelector("ol"),
    feedback = root.querySelector(".chat-feedback");
  const fmReply = root.querySelector(".fm-reply");
  fmReply.onclick = () => composeFm?.();
  const buttons = [...root.querySelectorAll("[data-scope]")];
  const clock = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit" });
  const drafts = new Map(),
    audio = [];
  const selected = { public: "General", direct: "" };
  let scope = "all",
    destination = "",
    lastFeed = "",
    audioId = 0;
  function updateDraft() {
    submit.disabled =
      !session.state.active ||
      !destination ||
      (scope === "direct" && !session.state.stations.has(selected.direct)) ||
      !draft.value.trim();
  }
  function choose(next, address) {
    if (destination) drafts.set(destination, draft.value);
    scope = next;
    if (address) selected[scope] = address;
    destination = "";
    render();
  }
  function bubble(entry) {
    const item = document.createElement("li");
    item.className = entry.outgoing ? "outgoing" : "incoming";
    const header = document.createElement("div"),
      author = document.createElement("b"),
      time = document.createElement("time");
    author.textContent = entry.outgoing ? "You" : entry.station;
    time.dateTime = entry.when.toISOString();
    time.textContent = clock.format(entry.when);
    const audience = document.createElement("button");
    audience.type = "button";
    audience.title = entry.transport || "QUILL replay";
    audience.textContent = entry.scope === "direct" ? "DM · " + entry.station : "# " + entry.channel;
    audience.onclick = () => choose(entry.scope, entry.scope === "direct" ? entry.station : entry.channel);
    header.append(author, audience, time);
    const transport = document.createElement("small");
    transport.textContent = entry.transport || "Replay";
    header.append(transport);
    const body = document.createElement("p");
    body.dir = "auto";
    body.textContent = entry.text;
    item.append(header, body);
    return item;
  }
  function render() {
    const state = session.state;
    const messages = [...audio, ...state.events.filter((e) => e.type === "message")].sort(
      (a, b) => a.when - b.when,
    );
    const options =
      scope === "direct"
        ? [
            ...new Set([
              ...state.stations.keys(),
              ...messages.filter((e) => e.scope === "direct").map((e) => e.station),
            ]),
          ]
        : [...new Set(["General", "FM / Rattlegram", ...messages.filter((e) => e.scope === "public").map((e) => e.channel)])];
    for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.scope === scope));
    filter.hidden = scope === "all";
    if (!filter.hidden) {
      const name = scope === "direct" ? "Station" : "Channel";
      filter.querySelector("span").textContent = name;
      target.setAttribute("aria-label", name);
      target.replaceChildren(...options.map((option) => new Option(option, option)));
      if (!options.length) target.add(new Option("No station heard", ""));
      if (options.includes(selected[scope])) target.value = selected[scope];
      selected[scope] = target.value;
    }
    const address = selected[scope] || "";
    const next = scope !== "all" && address ? scope + "/" + address : "";
    if (next !== destination) {
      if (destination) drafts.set(destination, draft.value);
      destination = next;
      draft.value = drafts.get(next) || "";
      feedback.textContent = "";
    }
    compose.hidden = !next || (scope === "public" && address === "FM / Rattlegram");
    fmReply.hidden = !(composeFm && scope === "public" && address === "FM / Rattlegram");
    const filtered = messages.filter(
      (e) =>
        scope === "all" || (e.scope === scope && (scope === "direct" ? e.station : e.channel) === address),
    );
    const feed = [scope, address, state.generation, ...filtered.map((e) => e.id)].join("|");
    if (feed !== lastFeed) {
      const pinned = log.scrollHeight - log.scrollTop - log.clientHeight < 24;
      const oldScroll = log.scrollTop;
      log.replaceChildren(...filtered.map(bubble));
      if (!filtered.length) {
        const empty = document.createElement("li");
        empty.className = "empty-chat";
        empty.textContent = "No messages yet.";
        log.append(empty);
      }
      log.scrollTop = pinned ? log.scrollHeight : oldScroll;
      lastFeed = feed;
    }
    updateDraft();
  }
  for (const button of buttons) button.onclick = () => choose(button.dataset.scope);
  target.onchange = () => choose(scope, target.value);
  draft.oninput = updateDraft;
  compose.onsubmit = async (event) => {
    event.preventDefault();
    const { generation, active } = session.state;
    const kind = scope,
      address = selected[kind],
      key = destination,
      text = draft.value;
    if (!active || !key || !text.trim() || compose.hidden) return;
    const audience = kind === "direct" ? "To " + address : "Public · # " + address;
    try {
      const ok = await review({
        text,
        call: station().call || "Local station",
        mode: "QUILL replay · " + audience,
        sourceName: "Simulated chat",
        action: "Simulate send",
      });
      if (!ok) return;
      const entry =
        kind === "direct"
          ? { scope: kind, station: address }
          : { scope: kind, channel: address, station: station().call || "Local station" };
      session.simulate({ ...entry, type: "message", text }, generation);
      if (destination === key && draft.value === text) {
        draft.value = "";
        drafts.delete(key);
      } else if (drafts.get(key) === text) drafts.delete(key);
      feedback.textContent = "Simulated message sent · " + audience;
      updateDraft();
    } catch (error) {
      feedback.textContent = error.message;
    }
  };
  return {
    render,
    audioMessage(call, text, direct = false) {
      audio.push({
        type: "message",
        scope: direct ? "direct" : "public",
        channel: direct ? undefined : "FM / Rattlegram",
        transport: direct ? "HF audio" : "FM / Rattlegram",
        station: call.replace(/ \(you\)$/u, ""),
        outgoing: call.endsWith(" (you)"),
        text,
        id: "fm-" + ++audioId,
        when: new Date(),
      });
      if (audio.length > 160) audio.shift();
      render();
    },
  };
}
