import { station } from "./station.mjs";
// Capture owns microphone lifetime. The QUILL HF worker has no transmitter, radio control or network service.
export function createReceiveDock({
  nativeFm,
  changeNativeCapture,
  stopFm,
  onChange,
  openDocument,
  onDirect,
  onHfEvent,
}) {
  const panel = document.createElement("section");
  panel.className = "receive-dock";
  panel.setAttribute("aria-label", "Receiver connection");
  panel.innerHTML = `<label>Listen via<select class="listen-source">
    <optgroup label="Audio device"><option value="fm">Audio device · FM / Rattlegram</option><option value="hf">Audio device · HF (mono SSB)</option></optgroup>
    <option value="quill">QUILL modem</option></select></label>
    <div class="audio-controls"><label>Audio input<select class="input-device"><option value="">System default input</option></select></label></div>
    <div class="dock-fm"><span class="fm-listen-slot"></span><p class="audio-status" role="status"></p></div>
    <div class="hf-controls" hidden><details><summary>HF tuning</summary><label>Sideband<select class="sideband"><option>USB</option><option>LSB</option></select></label>
      <label>Passband center (Hz)<input class="center" type="number" min="1350" max="2600" value="1500"></label>
      <label>Compact DATA session<input class="binding-session" type="number" min="0" max="65535" value="1"></label>
      <label>Compact DATA source<input class="binding-source" type="number" min="0" max="65535" value="1"></label></details>
      <button class="hf-start primary" type="button">Listen to HF audio</button><p class="hf-status" role="status">Receive only · QUILL HF waveform · 9 lanes</p>
      <ol class="hf-events" aria-label="Decoded HF traffic"></ol></div>
    <div class="modem-controls" hidden><button disabled type="button">Connect to QUILL</button> <span>Modem disconnected</span></div>`;
  const el = (selector) => panel.querySelector(selector),
    source = el(".listen-source"),
    devices = el(".input-device");
  const hfButton = el(".hf-start"),
    status = el(".hf-status"),
    events = el(".hf-events");
  let capture = null,
    listing = 0,
    lastSource = source.value,
    availabilityRequest = 0;
  function stop(message = "HF listening stopped.") {
    const old = capture;
    capture = null;
    if (old?.timer) clearTimeout(old.timer);
    if (old?.nativeStarted) changeNativeCapture("stop_listen").catch(() => {});
    old?.stream?.getTracks().forEach((track) => track.stop());
    old?.worker?.terminate();
    old?.node?.disconnect();
    old?.input?.disconnect();
    old?.context?.close().catch(() => {});
    hfButton.textContent = "Listen to HF audio";
    hfButton.setAttribute("aria-pressed", "false");
    status.textContent = message;
  }
  async function inputs() {
    const request = ++listing,
      previous = devices.value;
    try {
      const native = nativeFm;
      const names = native
        ? (await window.__TAURI_INTERNALS__?.invoke?.("plugin:scribefm|devices"))?.inputs || []
        : ((await navigator.mediaDevices?.enumerateDevices?.()) || []).filter(
            (d) => d.kind === "audioinput" && d.deviceId && d.deviceId !== "default",
          );
      if (request !== listing) return;
      const choices = native
        ? names.map((name) => new Option(name, name))
        : names.map((d, i) => new Option(d.label || "Audio input " + (i + 1), d.deviceId));
      devices.replaceChildren(new Option("System default input", ""), ...choices);
      if (choices.some((o) => o.value === previous)) devices.value = previous;
    } catch {
      /* The system input can still be opened directly. */
    }
  }
  async function checkHf() {
    const request = ++availabilityRequest;
    hfButton.disabled = true;
    status.textContent = "Checking local HF decoder…";
    try {
      if (
        typeof Worker !== "function" ||
        typeof WebAssembly !== "object" ||
        (!nativeFm && (!navigator.mediaDevices?.getUserMedia || !window.AudioWorkletNode))
      ) {
        throw Error(
          "Direct HF is unavailable here. This host needs local audio input, WebAssembly and worker support.",
        );
      }
      const response = await fetch(new URL("./radio/quill-hf/runtime/status.json", import.meta.url));
      if (!response.ok || !(await response.json()).source) throw Error();
      if (request !== availabilityRequest || source.value !== "hf") return;
      hfButton.disabled = false;
      status.textContent = "QUILL decoder available · Receive only · 9 HF lanes";
    } catch (error) {
      if (request === availabilityRequest && source.value === "hf")
        status.textContent = error.message?.startsWith("Direct HF")
          ? error.message
          : "Direct HF is unavailable here. Use a build with the local QUILL receiver or load it once while online.";
    }
  }
  function record(event) {
    const item = document.createElement("li");
    const descriptions = {
      heard: event.call + " · " + event.grid,
      reference: "Heard callsign reference",
      ack: "Acknowledgment for object " + event.object,
      fragment: "Object " + event.object + " · fragment " + (event.index + 1) + "/" + event.count,
      object: "Verified object · " + event.bytes?.length + " bytes",
    };
    item.textContent = "Lane " + (event.lane + 1) + " · " + descriptions[event.type];
    let body = event.bytes;
    if (event.destination) {
      item.textContent += " · " + event.sender + " → " + event.destination;
      body = event.addressed_body;
      if (body) {
        try {
          const text = new TextDecoder("utf-8", { fatal: true }).decode(body);
          if (text.trim() && !/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/u.test(text)) onDirect?.(event.sender, text);
        } catch {
          /* Directed objects can carry binary documents. */
        }
      }
    }
    if (body && [137, 83, 67, 82, 66, 13, 10, 26].every((v, i) => body[i] === v)) {
      const button = document.createElement("button");
      button.textContent = "Open HF bulletin";
      button.type = "button";
      button.onclick = async () => {
        try {
          await openDocument(body, "HF bulletin");
        } catch (error) {
          status.textContent = error.message;
        }
      };
      item.append(" ", button);
    }
    events.prepend(item);
    onHfEvent?.(event);
    if (events.children.length > 80) events.lastElementChild.remove();
  }
  async function start() {
    if (capture) {
      stop();
      return;
    }
    const settings = {
      call: station().call?.trim().toUpperCase() || "",
      center: el(".center").valueAsNumber,
      sideband: el(".sideband").value,
      session: el(".binding-session").valueAsNumber,
      source: el(".binding-source").valueAsNumber,
    };
    if (
      !el(".center").checkValidity() ||
      !Number.isFinite(settings.center) ||
      ![settings.session, settings.source].every((v) => Number.isInteger(v) && v >= 0 && v <= 65535)
    ) {
      status.textContent = "Check the HF passband center and compact DATA binding.";
      return;
    }
    const run = { pending: 0 };
    capture = run;
    hfButton.textContent = "Stop HF listening";
    hfButton.setAttribute("aria-pressed", "true");
    status.textContent = "Preparing the shared QUILL decoder and mono receiver input…";
    try {
      if (!nativeFm) {
        if (!navigator.mediaDevices?.getUserMedia)
          throw Error(
            "This host does not expose an audio input. Open SCRIBE on an HTTPS or local audio-capable host.",
          );
        run.context = new AudioContext();
        await run.context.resume();
        if (capture !== run) return;
        await run.context.audioWorklet.addModule(new URL("./radio/rx-worklet.js", import.meta.url));
        if (capture !== run) return;
      }
      const worker = (run.worker = new Worker(new URL("./radio/quill-hf/worker.mjs", import.meta.url), {
        type: "module",
      }));
      worker.onerror = () => {
        if (capture === run) stop("HF decoder could not start.");
      };
      const sendBlock = (block) => {
        if (capture !== run) return;
        if (run.pending + block.length > 30 * 8000) {
          stop("HF decoder fell behind the audio input. Restart listening.");
          return;
        }
        run.pending += block.length;
        worker.postMessage(block, [block.buffer]);
      };
      const native = window.__TAURI_INTERNALS__;
      async function pollInput() {
        if (capture !== run) return;
        try {
          const result = await native.invoke("plugin:scribefm|poll");
          if (capture !== run) return;
          if (!result?.listening || result.audio_overflow)
            throw Error(
              result?.events?.find((e) => e.kind === "status")?.text ||
                "HF audio interrupted. Restart listening.",
            );
          if (result.audio_input?.length) sendBlock(Int16Array.from(result.audio_input));
          run.timer = setTimeout(pollInput, 160);
        } catch (error) {
          if (capture === run) stop(error.message || String(error));
        }
      }
      worker.onmessage = async ({ data }) => {
        if (capture !== run) return;
        if (data.error) {
          stop(data.error);
          return;
        }
        if (data.event) record(data.event);
        if (data.consumed) run.pending -= data.consumed;
        if (!data.ready) return;
        if (nativeFm) {
          run.nativeStarted = true;
          try {
            await changeNativeCapture("start_listen", {
              callsign: "",
              cw: false,
              inputDevice: devices.value || null,
              rawAudio: true,
            });
          } catch (error) {
            if (capture === run) stop(error.message || String(error));
            return;
          }
          if (capture !== run) return;
          pollInput();
        } else {
          try {
            const audio = {
              channelCount: 1,
              echoCancellation: false,
              noiseSuppression: false,
              autoGainControl: false,
            };
            if (devices.value) audio.deviceId = { exact: devices.value };
            const stream = await navigator.mediaDevices.getUserMedia({ audio });
            if (capture !== run) {
              stream.getTracks().forEach((t) => t.stop());
              return;
            }
            run.stream = stream;
            stream.getAudioTracks()[0].onended = () => {
              if (capture === run) stop("Audio input disconnected.");
            };
            inputs();
          } catch (error) {
            if (capture === run) stop(error.message || String(error));
            return;
          }
          run.input = run.context.createMediaStreamSource(run.stream);
          run.node = new AudioWorkletNode(run.context, "scribe-receiver", {
            channelCount: 1,
            channelCountMode: "explicit",
          });
          run.node.port.onmessage = ({ data: block }) => sendBlock(block);
          run.input.connect(run.node).connect(run.context.destination); // worklet outputs silence
        }
        status.textContent =
          "Listening to mono " +
          settings.sideband +
          " audio · " +
          settings.center +
          " Hz center · 9 HF lanes";
      };
      worker.postMessage({ settings });
    } catch (error) {
      if (capture === run) stop(error.message || String(error));
    }
  }
  function select(value) {
    source.value = value;
    if (lastSource !== value) {
      if (lastSource === "hf") stop();
      if (lastSource === "fm") stopFm();
      devices.value = "";
    }
    lastSource = value;
    el(".dock-fm").hidden = value !== "fm";
    el(".hf-controls").hidden = value !== "hf";
    el(".audio-controls").hidden = value === "quill";
    el(".modem-controls").hidden = value !== "quill";
    if (value === "hf" && !capture) checkHf();
    if (value !== "quill") inputs();
    onChange(value);
  }
  source.onchange = () => select(source.value);
  devices.onchange = () => {
    if (capture) stop("Input changed. Start HF listening to use this device.");
    if (source.value === "fm") stopFm();
  };
  navigator.mediaDevices?.addEventListener?.("devicechange", inputs);
  el(".hf-controls details").addEventListener("change", () => {
    if (capture) stop("HF tuning changed. Start listening to use the new settings.");
  });
  hfButton.onclick = start;
  window.addEventListener("pagehide", () => {
    if (capture) stop();
  });
  return {
    panel,
    select,
    inputs,
    source: () => source.value,
    device: () => devices.value,
    fmSlot: el(".fm-listen-slot"),
    fmPanel: el(".dock-fm"),
    status: el(".audio-status"),
  };
}
