// Prerecorded UI fixtures for the offline session demo. These are display records,
// never transmitted frames, modem measurements, or a station connection protocol.
const recording = [
  {type: "heard", station: "N1SIM", lane: 2, grid: "FN31", snr: -6},
  {type: "message", scope: "public", channel: "General", station: "N1SIM", text: "Field desk is open. Can you send the station card?"},
  {type: "heard", station: "N2SIM", lane: 6, grid: "FN32", snr: -9},
  {type: "card", station: "N2SIM", title: "Station QSL card", file: "examples/qsl_card/qsl_card.sbrd"},
  {type: "message", scope: "direct", station: "N2SIM", text: "Station card received at the north desk."},
  {type: "incomplete", station: "N1SIM", text: "Incomplete transfer · 2 of 3 fragments"},
  {type: "message", scope: "public", channel: "Field", station: "N2SIM", text: "North desk monitoring the field channel."},
];
export function replaySession() {
  let timer, sequence = 0;
  const listeners = new Set();
  const state = {active:false, generation:0, events:[], stations:new Map(), lanes:new Set(),
    cards:0, messages:0, incomplete:0, lastSent:null};
  function notify() { for (const listener of listeners) listener(state); }
  function append(entry) {
    if (entry.type === "heard") { state.stations.set(entry.station, entry); state.lanes.add(entry.lane); }
    if (entry.type === "card" && !entry.outgoing) state.cards++;
    if (entry.type === "message") state.messages++;
    if (entry.type === "incomplete") state.incomplete++;
    state.events.push({...entry, id: ++sequence, when: new Date()});
    if (state.events.length > 160) state.events.shift();
    notify();
  }
  function stop() {
    clearInterval(timer);
    state.active = false;
    state.generation++;
    notify();
  }
  return {
    state, stop,
    subscribe(listener) { listeners.add(listener); listener(state); return () => listeners.delete(listener); },
    start() {
      if (state.active) return;
      state.events = [];
      state.stations.clear(); state.lanes.clear();
      state.cards = state.messages = state.incomplete = 0;
      state.lastSent = null;
      state.generation++;
      state.active = true;
      let index = 0;
      append(recording[index++]);
      timer = setInterval(() => {
        append(recording[index++]);
        if (index === recording.length) clearInterval(timer);
      }, 450);
    },
    simulate(entry, generation) {
      if (!state.active || generation !== state.generation) throw Error("The replay session has ended. Review again in an active replay.");
      if (entry.type === "card") {
        state.lastSent = {...entry, bytes:entry.bytes.slice()};
        append({...entry, bytes:entry.bytes.length, outgoing:true});
      } else append({...entry, outgoing:true});
    },
  };
}
