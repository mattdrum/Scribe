import init, { BulletinReceiver, ListenActivity, transmit_frames } from "./bulletin.js";
import { addressedToStation } from "../address-match.mjs";
import { createListenActivity } from "../listen-activity.mjs";
import { checkInputSize, checkUtf8Size, fetchBytes, FILE_MAGIC, hasFileMagic, prefixInputBytes } from "../receive-input.mjs";

const FM_WASM_LIMIT = 1 << 20;
const FM_FRAME_LIMIT = 170;
const FM_CALL_LIMIT = 16; // Fixed native receive buffer, including terminator.
const STARTUP_MS = 30000;
const PROGRESS_MS = 15000;
const BLOCK_SAMPLES = 1440;
const MAX_IN_FLIGHT = 4; // The four credits in rx-worklet.js.
const BULLETIN_DOCUMENT_LIMIT = 64 * 165; // 64 data frames, at most 165 payload bytes each.
const BULLETIN_REPORT_LIMIT = 4 * BULLETIN_DOCUMENT_LIMIT + 256;
let runtime;
async function loadRuntime(signal) {
  if (runtime) return runtime;
  // A stopped session can abort its own download. Only share initialization
  // after the bytes arrive so an immediate retry starts independently.
  const module_or_path = await fetchBytes(new URL("./bulletin_bg.wasm", import.meta.url), FM_WASM_LIMIT, signal);
  return runtime ??= init({ module_or_path }).catch(err => { runtime = null; throw err; });
}
function isBlock(block) {
  // The entire backing store crosses the port, even for a short subarray.
  return block instanceof Int16Array && block.length === BLOCK_SAMPLES &&
    block.byteLength === block.buffer.byteLength;
}
export function checkFmFrame(data) {
  if (!(data?.payload instanceof Uint8Array) || !data.payload.byteLength ||
      !Number.isInteger(data.mode) || data.mode < 0 || data.mode > 255) {
    throw Error("Invalid FM frame.");
  }
  checkInputSize(data.payload.byteLength, FM_FRAME_LIMIT);
  checkUtf8Size(data.call, FM_CALL_LIMIT);
}

/** Listen locally. Received bulletins are offered separately from the current drawing. */
export function radioControls({ getBytes, validate, onReceipt, open, stopPlayback, review, onText, chat, canSend, setAudioAvailable }) {
  const button = document.querySelector("#listen"),
    status = document.querySelector("#rx-status");
  const received = document.querySelector("#rx-open");
  const send = document.querySelector("#radio-send");
  const call = document.querySelector("#radio-call");
  let active, bulletin, reviewing = false;
  const activity = createListenActivity(document.querySelector("#listen-activity-slot") || status, { status });
  let tracker = null;
  // Browsers label synthetic or unnamed inputs with internal names; say "the microphone" then.
  function inputName(label) {
    const name = (label || "").trim();
    return !name || /^(MediaStream|AudioDestination|WebAudio)/i.test(name) ? "the microphone" : name;
  }
  function snapshot(method, ...args) {
    if (!tracker) return;
    try { return JSON.parse(tracker[method](...args)); }
    catch { /* the activity log is optional; receiving continues */ }
  }
  function log(out, toMe = false) {
    if (out) activity.add(out.events, out.status, out.progress, toMe);
  }
  function availability() {
    if (reviewing || active && !active.listening) return;
    const full = call.value.trim().toUpperCase();
    const slash = full.indexOf("/");
    const base = slash < 0 ? full : full.slice(0, slash);
    const suffixBytes = slash < 0 ? 0 : new TextEncoder().encode(full.slice(slash)).length;
    const callProblem = !base.trim() ? "Enter your callsign" :
      !/^[A-Z0-9 ]+$/.test(base.slice(0, 9)) || suffixBytes > 16 ? "Check the callsign and suffix" : "";
    const document = canSend() ? getBytes() : null;
    function fits(bytes) {
      if (!bytes) return false;
      const header = hasFileMagic(bytes) ? FILE_MAGIC.length : 0;
      return bytes.length - header + 1 + suffixBytes <= 64 * (85 - 5);
    }
    const reason = active?.listening ? "Stop listening before playing a bulletin" :
      !document ? "Open a valid card and complete its fields" : callProblem || (!fits(document) ? "The card exceeds 64 bulletin frames" : "");
    send.disabled = Boolean(reason);
    send.dataset.reason = reason;
    if (setAudioAvailable) {
      setAudioAvailable(!(active?.listening || !document || full && callProblem ||
        !fits(document)));
    }
    if (chat) {
      const raw = new TextEncoder().encode(chat.input.value);
      chat.send.disabled = Boolean(callProblem) || base.length > 9 || !chat.input.value.trim() || chat.input.value.includes("\0") || raw.length > FM_FRAME_LIMIT;
      chat.send.dataset.reason = callProblem || (base.length > 9 ? "Use a base callsign of up to 9 characters" : "Enter a message of 1–170 bytes");
    }
  }
  call.addEventListener("input", availability);
  chat?.input.addEventListener("input", availability);
  let messageId = crypto.getRandomValues(new Uint8Array(1))[0];
  received.onclick = () => open(bulletin.bytes, bulletin.call + " bulletin", { report: bulletin.report, transportSender: bulletin.call });
  function watch(session, delay, message) {
    clearTimeout(session.timer);
    session.timer = setTimeout(() => {
      if (active === session) stop(message);
    }, delay);
  }
  function stop(message) {
    const session = active;
    active = null;
    clearTimeout(session?.timer);
    session?.download?.abort();
    session?.stream?.getTracks().forEach((track) => track.stop());
    if (session?.node) {
      session.node.port.onmessage = null;
      session.node.port.close();
      session.source.disconnect();
      session.node.disconnect();
    }
    session?.worker?.terminate();
    if (session?.listening) log(snapshot("stop", message || ""));
    session?.assembler?.free();
    if (session?.listening) tracker?.free();
    if (session?.listening) tracker = null;
    session?.context?.close().catch(() => {});
    send.disabled = false;
    if (chat) { chat.send.disabled = false; chat.send.textContent = "Send text"; }
    button.disabled = false;
    send.textContent = "Play bulletin";
    button.textContent = "Listen";
    button.setAttribute("aria-pressed", "false");
    status.textContent = message;
    availability();
  }
  button.onclick = async () => {
    if (active) {
      stop("Listening stopped.");
      return;
    }
    const session = {listening: true, inFlight: 0};
    active = session;
    tracker?.free();
    tracker = null;
    activity.clear();
    activity.show();
    stopPlayback();
    send.disabled = true;
    setAudioAvailable?.(false);
    button.textContent = "Stop listening";
    button.setAttribute("aria-pressed", "true");
    status.textContent = "Starting microphone…";
    try {
      if (!navigator.mediaDevices?.getUserMedia)
        throw Error(
          "Microphone access requires HTTPS and a supported browser.",
        );
      const ctx = (session.context = new AudioContext());
      await ctx.resume();
      if (active !== session) return;
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: false,
          noiseSuppression: false,
          autoGainControl: false,
        },
      });
      if (active !== session) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      session.stream = stream;
      // The user may take as long as they need to grant permission.
      watch(session, STARTUP_MS, "FM startup timed out. Microphone stopped. Choose Listen to retry.");
      session.download = new AbortController();
      stream.getAudioTracks()[0].onended = () => {
        if (active === session) stop("Microphone disconnected.");
      };
      await Promise.all([loadRuntime(session.download.signal), ctx.audioWorklet.addModule(new URL("./rx-worklet.js", import.meta.url))]);
      if (active !== session) return;
      const assembler = (session.assembler = new BulletinReceiver());
      try { tracker = new ListenActivity(); } catch { tracker = null; }
      const worker = (session.worker = new Worker(new URL("./rx-worker.js", import.meta.url), { type: "module" }));
      const failAudio = () => {
        if (active === session) stop("FM audio failed. Microphone stopped. Choose Listen to retry.");
      };
      worker.onerror = worker.onmessageerror = failAudio;
      // Silence also produces a block every 180 ms. Only a completed block
      // proves the entire audio path is progressing.
      const watchAudio = () => watch(session, PROGRESS_MS, "FM audio stalled. Microphone stopped. Choose Listen to retry.");
      worker.onmessage = ({ data }) => {
        if (active !== session) return;
        if (data.error) {
          stop(data.error);
          return;
        }
        if (data instanceof Int16Array) {
          if (!session.inFlight || !isBlock(data)) return failAudio();
          session.inFlight--;
          session.node.port.postMessage(data, [data.buffer]);
          watchAudio();
          return;
        }
        if (data === "ready") {
          if (session.node) return failAudio();
          try {
            session.source = ctx.createMediaStreamSource(stream);
            session.node = new AudioWorkletNode(ctx, "scribe-receiver", {
              channelCount: 1,
              channelCountMode: "explicit",
            });
            session.source.connect(session.node).connect(ctx.destination); // worklet output is silent
          } catch { return failAudio(); }
          const node = session.node;
          node.onprocessorerror = node.port.onmessageerror = failAudio;
          node.port.onmessage = ({ data }) => {
            if (active !== session) return;
            if (!isBlock(data) || session.inFlight >= MAX_IN_FLIGHT) return failAudio();
            session.inFlight++;
            log(snapshot("audio", data));
            worker.postMessage(data, [data.buffer]);
          };
          watchAudio();
          // A user can start playback as soon as the listening notice appears.
          // Wait for the decoder and the audio handoff to be ready first.
          log(snapshot("start", inputName(stream.getAudioTracks()[0]?.label)));
          if (!tracker) status.textContent = "Listening for SCRIBE FM or Rattlegram…";
          return;
        }
        if (data.heard) {
          for (const h of data.heard) log(snapshot("modem", h.listen, h.call || ""));
          return;
        }
        try {
          // Validate before wasm-bindgen copies worker data into its linear memory.
          checkFmFrame(data);
          const frameLog = snapshot("frame", data.call, data.mode, data.payload);
          const report = assembler.frame(data.call, data.mode, data.payload);
          checkInputSize(report.length, BULLETIN_REPORT_LIMIT);
          const event = JSON.parse(report);
          if (Array.isArray(event.document)) {
            const bytes = prefixInputBytes(FILE_MAGIC, event.document, BULLETIN_DOCUMENT_LIMIT + FILE_MAGIC.length);
            const doc = validate(bytes);
            const toMe = addressedToStation(doc?.msg, event.call);
            bulletin = { bytes, call: event.call, report: event.report };
            received.disabled = false;
            log(frameLog, toMe);
            if (!frameLog?.events.some(ev => ev.kind === "card")) {
              const text = "Received a bulletin from " + event.call + ".";
              activity.add([{kind: "card", text}], text, undefined, toMe);
            }
            onReceipt?.(doc?.msg?.subject || event.call + " bulletin", toMe, bytes);
            return;
          }
          log(frameLog);
          if (event.text) {
            onText?.(event.call, event.text);
            status.textContent = event.call + " · " + event.text;
          } else if (event.collecting)
            status.textContent = "Collecting frames from " + event.call + "…";
        } catch (e) {
          status.textContent = "Received frame: " + String(e.message || e);
          activity.add([{ kind: "problem", text: "Received frame not used: " + String(e.message || e) }]);
        }
      };
      worker.postMessage("start");
    } catch (e) {
      if (active === session) stop(e.message || String(e));
    }
  };
  async function playPacket(isText, withReview = true) {
    if (active && !active.listening) {
      const resume = active.resume;
      stop("Playback stopped.");
      if (resume) button.click();
      return;
    }
    const previous = active;
    let session;
    const control = isText ? chat.send : send;
    control.disabled = true;
    setAudioAvailable?.(false);
    reviewing = true;
    try {
      const bytes = isText ? null : getBytes();
      if (!isText && !bytes?.length) throw Error("Open a document first.");
      const callsign = call.value.trim().toUpperCase();
      if (!callsign) throw Error("Enter the transmitting station’s callsign.");
      let packet, details;
      if (isText) {
        const text = chat.input.value;
        const raw = new TextEncoder().encode(text);
        if (!text.trim() || text.includes("\0") || raw.length > FM_FRAME_LIMIT) throw Error("Enter up to 170 bytes of Rattlegram text.");
        // Plain Rattlegram uses the base preamble callsign and one unframed text payload.
        const base = callsign.split("/")[0].trim();
        if (!/^[A-Z0-9 ]{1,9}$/u.test(base)) throw Error("The base callsign must contain 1–9 letters, digits or spaces.");
        packet = {call: base, frames: [raw]};
        details = {text, call: base, mode: "Rattlegram", action: "Send text"};
      } else {
        await loadRuntime();
        packet = JSON.parse(transmit_frames(bytes, callsign, messageId++ & 255));
        details = {bytes, call: callsign, mode: `FM bulletin · ${packet.frames.length} frames`, action: "Play bulletin"};
      }
      if (withReview && !await review(details)) return;
      if (active !== previous || (!isText && bytes !== getBytes()) || callsign !== call.value.trim().toUpperCase()) return;
      if (previous) stop("Listening paused for playback.");
      session = {resume: Boolean(previous?.listening)};
      active = session;
      button.disabled = true;
      send.disabled = isText;
      if (chat) chat.send.disabled = !isText;
      control.textContent = "Stop playback";
      control.disabled = false;
      stopPlayback();
      const ctx = session.context = new AudioContext();
      await ctx.resume();
      if (active !== session) return;
      const worker = session.worker = new Worker(new URL("./rx-worker.js", import.meta.url), { type: "module" });
      function finish(message) {
        if (active !== session) return;
        stop(message);
        if (session.resume) button.click();
      }
      status.textContent = "Preparing FM audio…";
      worker.onerror = () => finish("The FM encoder could not start.");
      worker.onmessage = ({data}) => {
        if (active !== session) return;
        try {
          if (data.error) throw Error(data.error);
          const buffer = ctx.createBuffer(1, data.pcm.length, 8000);
          const channel = buffer.getChannelData(0);
          for (let i = 0; i < channel.length; i++) channel[i] = data.pcm[i] / 32768;
          const source = session.source = ctx.createBufferSource();
          source.buffer = buffer;
          source.connect(ctx.destination);
          source.onended = () => finish("Playback finished. Release PTT.");
          source.start();
          status.textContent = (isText ? "Playing text" : "Playing bulletin") + " · " + buffer.duration.toFixed(1) + " seconds";
          if (isText) {
            onText?.(details.call + " (you)", details.text);
            if (chat.input.value === details.text) chat.input.value = "";
          }
        } catch (error) { finish(error.message || String(error)); }
      };
      worker.postMessage(packet);
    } catch (error) {
      if (session && active === session) {
        stop(error.message || String(error));
        if (session.resume) button.click();
      } else status.textContent = error.message || String(error);
    } finally {
      reviewing = false;
      if (!session && active === previous) control.disabled = false;
      availability();
    }
  }
  availability();
  send.onclick = () => playPacket(false);
  if (chat) chat.send.onclick = () => playPacket(true);
  window.addEventListener("pagehide", () => {
    if (active) stop("Listening stopped.");
  });
  availability.send = ({ review = true } = {}) => playPacket(false, review);
  return availability;
}
