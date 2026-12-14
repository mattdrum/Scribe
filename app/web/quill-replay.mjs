import {fetchBytes} from "./receive-input.mjs";

// Prerecorded UI fixtures for the offline session demo. These are display records,
// never transmitted frames, modem measurements, or a station connection protocol.
const recording = [
  {type: "heard", station: "KA0XTT", lane: 2, grid: "FN31", snr: -6},
  {type: "message", station: "KA0XTT", text: "Field desk is open. Can you send the station card?"},
  {type: "heard", station: "WA4XAB", lane: 6, grid: "FN32", snr: -9},
  {type: "card", station: "WA4XAB", title: "Station QSL card", file: "examples/qsl_card/qsl_card.sbrd"},
  {type: "message", station: "WA4XAB", text: "Station card received at the north desk."},
  {type: "incomplete", station: "KA0XTT", text: "Incomplete transfer · 2 of 3 fragments"},
];
export function replaySession() {
  let timer, sequence = 0;
  const listeners = new Set();
  const state = {active:false, generation:0, events:[], stations:new Map(), lanes:new Set(),
    cards:0, messages:0, incomplete:0, lastSent:null};
  function notify(entry) { for (const listener of listeners) listener(state, entry); }
  function append(entry) {
    if (entry.type === "heard") { state.stations.set(entry.station, entry); state.lanes.add(entry.lane); }
    if (entry.type === "card" && !entry.outgoing) state.cards++;
    if (entry.type === "message") state.messages++;
    if (entry.type === "incomplete") state.incomplete++;
    const received = {...entry, id: ++sequence, when: new Date()};
    state.events.push(received);
    if (state.events.length > 160) state.events.shift();
    notify(received);
  }
  function stop() {
    clearTimeout(timer);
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
      const generation = state.generation;
      async function next() {
        let entry = recording[index++];
        if (entry.type === "card") {
          try { entry = {...entry, bytes: await fetchBytes(entry.file)}; }
          catch { /* Keep the receipt available for a later open. */ }
          if (generation !== state.generation) return;
        }
        append(entry);
        if (index < recording.length) timer = setTimeout(next, 450);
      }
      timer = setTimeout(next, 450);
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
