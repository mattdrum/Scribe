import { prepareScore, previewDuration, previewFps, scheduleScore } from "./audio.js";

// SCRIBE v1 META supports private string fields (index 96, string bit set).
// The namespace distinguishes our value from other owners' private metadata.
const countKey = 193,
  prefix = "org.scribe.animation.plays/1=";
export const autoplayEnabled = () => {
  try {
    return localStorage.getItem("scribe.animation.autoplay") !== "off";
  } catch {
    return true;
  }
};
export function playbackCount(doc, timeline) {
  for (const chunk of doc?.chunks || []) {
    if (chunk.type !== "r") continue;
    for (const [kind, fields] of chunk.ops || []) {
      if (kind !== "META") continue;
      for (const [key, value] of fields) {
        if (key !== countKey || typeof value !== "string" || !value.startsWith(prefix)) continue;
        const digits = value.slice(prefix.length);
        if (!/^[1-9][0-9]{0,4}$/.test(digits)) continue;
        const count = Number(digits);
        if (Number.isSafeInteger(count) && count >= 2 && count <= 65535) return count;
      }
    }
  }
  return timeline?.loop ? Infinity : 1;
}
export function playbackLabel(count) {
  return count === Infinity ? "Continuous loop" : count === 1 ? "Plays once" : "Plays " + count + " times";
}

// Changes are limited to the outgoing copy and require an explicit sender choice.
export function playbackSetup(root, decode, encode) {
  root.innerHTML = `<label>Animation playback<select><option value="once">Play once</option><option value="count">Play several times</option><option value="loop">Continuous loop</option></select></label>
    <label hidden>Number of plays<input type="number" min="2" max="65535" step="1" value="2" required></label>
    <p hidden>Playback is fixed on this signed or integrity-checked document.</p>`;
  const mode = root.querySelector("select"),
    times = root.querySelector("input"),
    fixed = root.querySelector("p");
  let source = null,
    document = null,
    originalCount = 1,
    override = null;
  function update() {
    times.parentElement.hidden = mode.value !== "count";
    override = null;
  }
  mode.onchange = times.oninput = update;
  function load(bytes) {
    if (
      source === bytes ||
      (source && bytes && bytes.length === source.length && bytes.every((v, i) => v === source[i]))
    )
      return;
    source = bytes;
    override = null;
    document = null;
    if (bytes?.length) {
      try {
        document = decode(bytes);
      } catch {
        root.hidden = true;
        return;
      }
    }
    const timeline = document?.chunks
      ?.flatMap((c) => (c.type === "A" ? c.ops || [] : []))
      .find((op) => op[0] === "TIMELINE");
    root.hidden = !timeline;
    if (!timeline) return;
    originalCount = playbackCount(document, { loop: Boolean(timeline[3]) });
    mode.value = originalCount === Infinity ? "loop" : originalCount === 1 ? "once" : "count";
    times.value = Number.isFinite(originalCount) && originalCount > 1 ? originalCount : 2;
    const protectedDocument = document.chunks.some((c) =>
      c.ops?.some((op) => ["SIG", "HASH"].includes(op[0])),
    );
    fixed.hidden = !protectedDocument;
    mode.disabled = times.disabled = protectedDocument;
    update();
  }
  return {
    load,
    bytes(bytes) {
      load(bytes);
      if (root.hidden || mode.disabled) return bytes;
      const count = mode.value === "loop" ? Infinity : mode.value === "once" ? 1 : times.valueAsNumber;
      if (mode.value === "count" && !times.checkValidity())
        throw Error("Enter a whole number of plays between 2 and 65535.");
      if (count === originalCount) return bytes;
      if (override) return override;
      const copy = structuredClone(document);
      for (const chunk of copy.chunks) {
        for (const op of chunk.ops || []) {
          if (chunk.type === "A" && op[0] === "TIMELINE") op[3] = Number(count === Infinity);
          if (chunk.type === "r" && op[0] === "META")
            op[1] = op[1].filter(
              ([k, v]) => !(k === countKey && typeof v === "string" && v.startsWith(prefix)),
            );
        }
      }
      if (Number.isFinite(count) && count > 1) {
        let records = copy.chunks.find((c) => c.type === "r");
        if (!records) {
          records = { type: "r", cmode: 0, ops: [] };
          copy.chunks.push(records);
        }
        records.ops.push(["META", [[countKey, prefix + count]]]);
      }
      override = encode(copy);
      return override;
    },
  };
}

// Used by both the final send preview and received station cards.
export function cardPlayback(controls, view, doc, draw) {
  const visual = previewDuration((view.timeline?.duration_ms || 0) / 1000);
  const score = view.audio?.length ? prepareScore(view.audio, doc) : null;
  const duration = Math.max(visual, score?.duration || 0);
  const count = playbackCount(doc, view.timeline);
  let animation = null,
    audio = null,
    stopped = false;
  controls.replaceChildren();
  controls.hidden = !duration;
  function stop() {
    stopped = true;
    cancelAnimationFrame(animation);
    if (audio) audio.close().catch(() => {});
    audio = null;
    window.removeEventListener("scribe-autoplay", preference);
  }
  if (!duration) return stop;
  const label = document.createElement("span"),
    button = document.createElement("button");
  label.textContent = playbackLabel(count);
  button.type = "button";
  controls.append(label, button);
  let running = false,
    elapsed = 0,
    cycle = -1;
  function paintButton() {
    button.textContent = running ? "Pause animation" : "Play animation";
  }
  function pause() {
    running = false;
    cancelAnimationFrame(animation);
    if (audio) audio.close().catch(() => {});
    audio = null;
    cycle = -1;
    paintButton();
  }
  function play() {
    if (elapsed >= duration * count) elapsed = 0;
    const start = performance.now() - elapsed * 1000;
    running = true;
    paintButton();
    let lastFrame = -1;
    function frame(now) {
      if (!running || stopped) return;
      elapsed = Math.max(0, (now - start) / 1000);
      const done = elapsed >= duration * count;
      const pass = Math.floor(elapsed / duration);
      const local = done ? duration : elapsed % duration;
      if (!done && cycle !== pass && score?.events.length) {
        if (audio) audio.close().catch(() => {});
        audio = new AudioContext();
        scheduleScore(score, audio, audio.currentTime, local);
      }
      cycle = pass;
      const fps = previewFps(view.timeline?.fps);
      const t = Math.min(visual, done ? visual : Math.floor(local * fps) / fps);
      if (visual && t !== lastFrame) {
        draw(t);
        lastFrame = t;
      }
      if (done) {
        pause();
        return;
      }
      animation = requestAnimationFrame(frame);
    }
    animation = requestAnimationFrame(frame);
  }
  function preference() {
    if (!autoplayEnabled()) pause();
    else if (!running) play();
  }
  window.addEventListener("scribe-autoplay", preference);
  button.onclick = () => (running ? pause() : play());
  paintButton();
  if (autoplayEnabled()) play();
  return stop;
}
