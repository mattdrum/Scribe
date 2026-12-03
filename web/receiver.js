/** Listen locally. Received bulletins are offered separately from the current drawing. */
export function receiverControls(api, open) {
  const button = document.querySelector("#listen"),
    status = document.querySelector("#rx-status");
  const received = document.querySelector("#rx-open");
  let active, bulletin;
  received.onclick = () => open(bulletin.bytes, bulletin.call + " bulletin");
  function stop(message) {
    const session = active;
    active = null;
    session?.stream?.getTracks().forEach((track) => track.stop());
    session?.worker?.terminate();
    session?.assembler?.free();
    session?.context?.close().catch(() => {});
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
      await ctx.audioWorklet.addModule("rx-worklet.js");
      if (active !== session) return;
      const assembler = (session.assembler = new api.BulletinReceiver());
      const worker = (session.worker = new Worker("rx-worker.js"));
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
          const event = JSON.parse(
            assembler.frame(data.call, data.mode, data.payload),
          );
          if (event.document) {
            const bytes = Uint8Array.from([
              137,
              83,
              67,
              82,
              66,
              13,
              10,
              26,
              ...event.document,
            ]);
            api.decode_json(bytes);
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
  window.addEventListener("pagehide", () => {
    if (active) stop("Listening stopped.");
  });
}
