// This worker hosts QUILL's own Python receiver. Its only inputs are local
// tuning and mono PCM. All demodulation, FEC and transport parsing run in QUILL.
let receiver, python;

async function start(settings) {
  const base = new URL("./runtime/", import.meta.url).href;
  const { loadPyodide } = await import(new URL("pyodide.mjs", base).href);
  python = await loadPyodide({ indexURL: base, packageBaseUrl: base });
  await python.loadPackage("scipy");
  const archive = await fetch(new URL("quill.zip", base));
  if (!archive.ok) throw Error("The shared QUILL receiver package is unavailable.");
  python.unpackArchive(await archive.arrayBuffer(), "zip", { extractDir: "/receiver" });
  const Receiver = python.runPython(`
import sys
sys.path.insert(0, "/receiver")
from quill.modem.ssb import AudioReceiver
AudioReceiver
`);
  try {
    receiver = Receiver.callKwargs({
      center: settings.center,
      sideband: settings.sideband,
      binding: [settings.session, settings.source],
      call: settings.call,
    });
  } finally {
    Receiver.destroy();
  }
  self.postMessage({ ready: true });
}

self.onmessage = async ({ data }) => {
  try {
    if (data.settings) {
      await start(data.settings);
      return;
    }
    if (!(data instanceof Int16Array) || !receiver) return;
    const pcm = python.toPy(new Uint8Array(data.buffer, data.byteOffset, data.byteLength));
    try {
      const results = receiver.stream(pcm);
      try {
        for (const event of results.toJs({ dict_converter: Object.fromEntries })) self.postMessage({ event });
      } finally {
        results.destroy();
      }
    } finally {
      pcm.destroy();
    }
    self.postMessage({ consumed: data.length });
  } catch (error) {
    console.error(error);
    const summary = String(error.message || error)
      .trim()
      .split("\n")
      .pop();
    self.postMessage({ error: "QUILL HF decoder could not continue. " + summary });
  }
};
