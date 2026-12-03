// Both formats sample the same exported view as a still frame. Time is in seconds
// at the renderer boundary and milliseconds in the decoded timeline.
export async function animatedGif(render, timeline, GifWriter) {
  const ticks = Math.max(1, Math.round(timeline.duration_ms / 10));
  const count = Math.min(300, Math.ceil(ticks / 10));
  if (Math.ceil(ticks / count) > 65535) throw new Error("Animation exceeds the GIF frame delay range.");
  let writer;
  try {
    for (let i = 0; i < count; i++) {
      const start = Math.round(ticks * i / count);
      const canvas = await render(start / 100);
      writer ??= new GifWriter(canvas.width, canvas.height, Boolean(timeline.loop));
      const pixels = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height);
      writer.append(pixels.data, Math.round(ticks * (i + 1) / count) - start);
    }
    const finished = writer;
    writer = null; // finish consumes the WASM encoder.
    return finished.finish();
  } finally {
    writer?.free();
  }
}

export function webmType() {
  if (!globalThis.MediaRecorder || !HTMLCanvasElement.prototype.captureStream) return "";
  return ["video/webm;codecs=vp8", "video/webm"].find(type => MediaRecorder.isTypeSupported(type)) || "";
}

export async function recordWebm(render, duration) {
  const canvas = await render(0);
  const ctx = canvas.getContext("2d");
  const stream = canvas.captureStream(10);
  try {
    const recorder = new MediaRecorder(stream, { mimeType: webmType() });
    const chunks = [];
    recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
    const stopped = new Promise((resolve, reject) => {
      recorder.onstop = resolve;
      recorder.onerror = event => reject(event.error || new Error("Video recording failed."));
    });
    const paint = async () => {
      recorder.start();
      const start = performance.now();
      do {
        const elapsed = performance.now() - start;
        ctx.drawImage(await render(Math.min(elapsed, duration) / 1000), 0, 0);
        await new Promise(resolve => setTimeout(resolve, Math.min(100, Math.max(0, duration - elapsed))));
      } while (recorder.state === "recording" && performance.now() - start < duration);
      if (recorder.state === "recording") recorder.stop();
    };
    await Promise.all([paint(), stopped]);
    return new Blob(chunks, { type: "video/webm" });
  } finally {
    for (const track of stream.getTracks()) track.stop();
  }
}
