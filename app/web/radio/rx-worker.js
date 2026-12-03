// Each audio block is one modem symbol at 8 kHz. Only decoded frames leave the worker.
let rx;
self.onmessage = async ({ data }) => {
  try {
    if (data === "start" || data.frames) {
      const response = await fetch(new URL("fm.wasm", self.location.href));
      if (!response.ok) throw Error("Could not load the FM receiver.");
      const wasi = { fd_close: () => 8, fd_seek: () => 8, fd_write: () => 8 };
      const { instance } = await WebAssembly.instantiate(
        await response.arrayBuffer(),
        { wasi_snapshot_preview1: wasi },
      );
      const api = instance.exports;
      api._initialize();
      // The calling page owns this worker for one listen or one transmission.
      const modem = api.scribe_fm_modem_new();
      if (!modem) throw Error("Could not allocate the FM modem.");
      if (data.frames) {
        const payload = api.malloc(170), call = api.malloc(16), length = api.malloc(4);
        if (!payload || !call || !length) throw Error("Could not allocate the transmit buffer.");
        const callBytes = new TextEncoder().encode(data.call + "\0");
        new Uint8Array(api.memory.buffer, call, 16).set(callBytes);
        const blocks = [];
        for (const [i, frame] of data.frames.entries()) {
          new Uint8Array(api.memory.buffer, payload, 170).set(frame);
          const raw = api.scribe_fm_tx(modem, payload, frame.length, call, 1500, i === 0 ? 2 : 0, 0, length);
          if (!raw) throw Error("FM audio encoding failed.");
          const count = new DataView(api.memory.buffer).getInt32(length, true);
          blocks.push(new Int16Array(api.memory.buffer, raw, count).slice());
          api.scribe_fm_free_samples(raw);
        }
        const pcm = new Int16Array(blocks.reduce((n, b) => n + b.length, 0));
        let offset = 0;
        for (const block of blocks) { pcm.set(block, offset); offset += block.length; }
        postMessage({pcm}, [pcm.buffer]);
        return;
      }
      const pcm = api.malloc(1440 * 2),
        msg = api.malloc(200);
      if (!pcm || !msg)
        throw Error("Insufficient memory for the FM receiver.");
      rx = { api, modem, pcm, msg };
      postMessage("ready");
      return;
    }
    const { api, modem, pcm, msg } = rx;
    new Int16Array(api.memory.buffer, pcm, 1440).set(data);
    if (!api.scribe_fm_rx(modem, pcm, data.length, msg, 1)) return;
    const memory = new DataView(api.memory.buffer);
    const size = memory.getInt32(msg + 196, true);
    if (size < 1 || size > 170) return;
    const bytes = new Uint8Array(api.memory.buffer);
    const call = new TextDecoder()
      .decode(bytes.slice(msg + 8, msg + 24))
      .split("\0")[0]
      .trim();
    postMessage({
      call,
      mode: memory.getInt32(msg, true),
      payload: bytes.slice(msg + 24, msg + 24 + size),
    });
  } catch (e) {
    postMessage({ error: e.message });
  }
};
