import { tunes } from "./tune-catalog.mjs";

// Each u chunk owns its clock. Keep the library metadata out of the card.
export function tuneOps(tune, bpm = tune.tempo) {
  const ops = [];
  if (bpm !== 120) ops.push(["TEMPO", bpm]);
  if (tune.tpq !== 4) ops.push(["TPQ", tune.tpq]);
  return ops.concat(structuredClone(tune.ops));
}

export function toneOps(hz, milliseconds, volume, wave) {
  // At 120 BPM and 50 ticks per quarter, each tick is 10 ms.
  return [["TPQ", 50], ["TONE", 0, hz, milliseconds / 10, Math.round(volume * 255 / 100), wave]];
}

export function appendClip(doc, ops) {
  doc.caps = Number(BigInt(doc.caps) | 8n);
  doc.chunks.push({ type: "u", cmode: 0, ops });
}

export function bindAudioPicker({ prepareScore, scheduleScore, insert }) {
  const $ = id => document.getElementById(id);
  const dialog = $("cw-dialog"), form = dialog.querySelector("form");
  const mode = $("clip-kind"), picker = $("tune-choice"), search = $("tune-search");
  const listen = $("cw-preview"), status = $("clip-info");
  const selected = () => tunes.find(t => t.id === Number(picker.value));
  const value = id => $(id).valueAsNumber;
  let context, timer;

  function stop() {
    clearTimeout(timer);
    if (context) context.close().catch(() => {});
    context = null;
    listen.textContent = "Listen";
  }
  function clip() {
    if (mode.value === "tone") {
      return toneOps(value("tone-hz"), value("tone-ms"), value("tone-volume"), Number($("tone-wave").value));
    }
    if (mode.value === "tune") return tuneOps(selected(), value("tune-tempo"));
    return [["CW", 0, value("cw-wpm"), value("cw-tone"), 180, $("cw-text").value.trim().toUpperCase()]];
  }
  function update() {
    stop();
    const tune = mode.value === "tune" && selected();
    const valid = form.checkValidity();
    const score = valid && prepareScore([clip()]);
    const playable = score && score.events.length && !score.limited;
    $("cw-insert").disabled = listen.disabled = !playable;
    status.textContent = playable ? [tune && tune.category, score.duration.toFixed(2) + " s",
      tune?.music && "Music · check local radio rules before sending"].filter(Boolean).join(" · ")
      : mode.value === "tune" && !tune ? "No matches. Try a title or occasion."
      : valid ? "Choose a playable clip." : "Check the clip settings.";
  }
  function filter() {
    const previous = picker.value;
    const query = search.value.trim().toLowerCase();
    const matches = tunes.filter(t => [t.title, t.category, ...t.occasions].join(" ").toLowerCase().includes(query));
    picker.replaceChildren(...matches.map(t => new Option(t.title, t.id)));
    if (matches.some(t => String(t.id) === previous)) picker.value = previous;
    else $("tune-tempo").value = selected()?.tempo ?? "";
  }
  function switchMode() {
    for (const panel of form.querySelectorAll("fieldset")) {
      panel.hidden = panel.disabled = panel.dataset.kind !== mode.value;
    }
    update();
  }

  form.addEventListener("input", event => {
    if (event.target === mode) return switchMode();
    if (event.target === search) filter();
    if (event.target === picker) $("tune-tempo").value = selected().tempo;
    update();
  });
  dialog.addEventListener("keydown", event => event.stopPropagation());
  dialog.addEventListener("close", stop);
  $("clip-cancel").onclick = () => dialog.close();
  listen.onclick = async () => {
    if (context) return stop();
    const score = prepareScore([clip()]);
    try {
      const ctx = context = new AudioContext();
      listen.textContent = "Stop";
      await ctx.resume();
      if (ctx !== context) return;
      scheduleScore(score, ctx, ctx.currentTime);
      timer = setTimeout(stop, score.duration * 1000 + 100);
    } catch {
      stop();
      status.textContent = "Audio preview unavailable in this browser.";
    }
  };
  form.onsubmit = event => {
    event.preventDefault();
    if ($("cw-insert").disabled || !form.reportValidity()) return;
    const ops = clip();
    const button = mode.value === "cw" && $("cw-button").checked;
    stop();
    dialog.close();
    insert(ops, button, mode.value === "tune" ? selected().title : mode.value === "tone" ? "tone" : "CW clip");
  };
  filter();
  return () => {
    switchMode();
    dialog.showModal();
    $({cw: "cw-text", tune: "tune-search", tone: "tone-hz"}[mode.value]).focus();
  };
}
