// Each audio block is one modem symbol at 8 kHz. Only decoded frames leave the worker.
let rx;
self.onmessage = async ({ data }) => {
  try {
    if (data === "start") {
      const response = await fetch("pkg/fm.wasm");
      if (!response.ok) throw Error("Could not load the FM receiver.");
      const wasi = { fd_close: () => 8, fd_seek: () => 8, fd_write: () => 8 };
      const { instance } = await WebAssembly.instantiate(
        await response.arrayBuffer(),
        { wasi_snapshot_preview1: wasi },
      );
      const api = instance.exports;
      api._initialize();
      const modem = api.scribe_fm_modem_new(),
        pcm = api.malloc(1440 * 2),
        msg = api.malloc(200);
      if (!modem || !pcm || !msg)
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
