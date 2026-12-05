import init, { BulletinReceiver, transmit_frames } from "./bulletin.js";
import { checkInputSize, checkUtf8Size, fetchBytes, prefixInputBytes } from "../receive-input.mjs";

const FILE_MAGIC = Uint8Array.of(137, 83, 67, 82, 66, 13, 10, 26);
const FM_WASM_LIMIT = 1 << 20;
const FM_FRAME_LIMIT = 170;
const FM_CALL_LIMIT = 16; // Fixed native receive buffer, including terminator.
const BULLETIN_DOCUMENT_LIMIT = 64 * 165; // 64 data frames, at most 165 payload bytes each.
const BULLETIN_REPORT_LIMIT = 4 * BULLETIN_DOCUMENT_LIMIT + 256;
let runtime;
function loadRuntime() {
  return runtime ??= fetchBytes(new URL("./bulletin_bg.wasm", import.meta.url), FM_WASM_LIMIT)
    .then(module_or_path => init({ module_or_path }))
    .catch(err => { runtime = null; throw err; });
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
export function radioControls({ getBytes, validate, open, stopPlayback }) {
  const button = document.querySelector("#listen"),
    status = document.querySelector("#rx-status");
  const received = document.querySelector("#rx-open");
  const send = document.querySelector("#radio-send");
  const call = document.querySelector("#radio-call");
  let active, bulletin;
  let messageId = crypto.getRandomValues(new Uint8Array(1))[0];
  received.onclick = () => open(bulletin.bytes, bulletin.call + " bulletin");
  function stop(message) {
    const session = active;
    active = null;
    session?.stream?.getTracks().forEach((track) => track.stop());
    session?.worker?.terminate();
    session?.assembler?.free();
    session?.context?.close().catch(() => {});
    send.disabled = false;
    button.disabled = false;
    send.textContent = "Play bulletin";
    button.textContent = "Listen";
    button.setAttribute("aria-pressed", "false");
    status.textContent = message;
  }
  button.onclick = async () => {
    if (active) {
      stop("Listening stopped.");
      return;
    }
    const session = {};
    active = session;
    stopPlayback();
    send.disabled = true;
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
      stream.getAudioTracks()[0].onended = () => {
        if (active === session) stop("Microphone disconnected.");
      };
      await Promise.all([loadRuntime(), ctx.audioWorklet.addModule(new URL("./rx-worklet.js", import.meta.url))]);
      if (active !== session) return;
      const assembler = (session.assembler = new BulletinReceiver());
      const worker = (session.worker = new Worker(new URL("./rx-worker.js", import.meta.url), { type: "module" }));
      worker.onerror = () => {
        if (active === session) stop("The FM receiver could not start.");
      };
      worker.onmessage = ({ data }) => {
        if (active !== session) return;
        if (data.error) {
          stop(data.error);
          return;
        }
        if (data === "ready") {
          const source = ctx.createMediaStreamSource(stream);
          const node = new AudioWorkletNode(ctx, "scribe-receiver", {
            channelCount: 1,
            channelCountMode: "explicit",
          });
          source.connect(node).connect(ctx.destination); // worklet output is silent
          session.node = node;
          session.source = source;
          node.port.onmessage = ({ data }) =>
            worker.postMessage(data, [data.buffer]);
          status.textContent = "Listening for SCRIBE FM or Rattlegram…";
          return;
        }
        try {
          // Validate before wasm-bindgen copies worker data into its linear memory.
          checkFmFrame(data);
          const report = assembler.frame(data.call, data.mode, data.payload);
          checkInputSize(report.length, BULLETIN_REPORT_LIMIT);
          const event = JSON.parse(report);
          if (Array.isArray(event.document)) {
            const bytes = prefixInputBytes(FILE_MAGIC, event.document, BULLETIN_DOCUMENT_LIMIT + FILE_MAGIC.length);
            validate(bytes);
            bulletin = { bytes, call: event.call };
            received.hidden = false;
            status.textContent = "Received a bulletin from " + event.call + ".";
          } else if (event.text)
            status.textContent = event.call + " · " + event.text;
          else if (event.collecting)
            status.textContent = "Collecting frames from " + event.call + "…";
        } catch (e) {
          status.textContent = "Received frame: " + String(e.message || e);
        }
      };
      worker.postMessage("start");
    } catch (e) {
      if (active === session) stop(e.message || String(e));
    }
  };
  send.onclick = async () => {
    if (active) { stop("Playback stopped."); return; }
    const session = {};
    active = session;
    send.textContent = "Stop bulletin";
    button.disabled = true;
    try {
      const bytes = getBytes();
      if (!bytes?.length) throw Error("Open a card first.");
      if (!call.value.trim()) throw Error("Enter the transmitting station’s callsign.");
      stopPlayback();
      const ctx = session.context = new AudioContext();
      await Promise.all([ctx.resume(), loadRuntime()]);
      if (active !== session) return;
      const packet = JSON.parse(transmit_frames(bytes, call.value.trim().toUpperCase(), messageId++ & 255));
      const worker = session.worker = new Worker(new URL("./rx-worker.js", import.meta.url), { type: "module" });
      status.textContent = "Preparing FM audio…";
      worker.onerror = () => { if (active === session) stop("The FM encoder could not start."); };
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
          source.onended = () => { if (active === session) stop("Bulletin finished. Release PTT."); };
          status.textContent = "Playing bulletin · " + buffer.duration.toFixed(1) + " seconds";
          source.start();
        } catch (error) { stop(error.message || String(error)); }
      };
      worker.postMessage(packet);
    } catch (error) { if (active === session) stop(error.message || String(error)); }
  };
  window.addEventListener("pagehide", () => {
    if (active) stop("Listening stopped.");
  });
}
