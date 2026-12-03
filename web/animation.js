import { playClip } from "./audio.js";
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

export function webmType(hasAudio = false) {
  if (!globalThis.MediaRecorder || !HTMLCanvasElement.prototype.captureStream) return "";
  const formats = [hasAudio ? "video/webm;codecs=vp8,opus" : "video/webm;codecs=vp8", "video/webm"];
  return formats.find(type => MediaRecorder.isTypeSupported(type)) || "";
}

export async function recordWebm(render, duration, clips = [], doc) {
  const audio = clips?.length ? new AudioContext() : null;
  let stream;
  try {
    if (audio) await audio.resume();
    const canvas = await render(0);
    const ctx = canvas.getContext("2d");
    stream = canvas.captureStream(10);
    const mix = audio?.createMediaStreamDestination();
    if (mix) stream.addTrack(mix.stream.getAudioTracks()[0]);
    const recorder = new MediaRecorder(stream, { mimeType: webmType(Boolean(mix)) });
    const chunks = [];
    recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
    const stopped = new Promise((resolve, reject) => {
      recorder.onstop = resolve;
      recorder.onerror = event => reject(event.error || new Error("Video recording failed."));
    });
    const paint = async () => {
      recorder.start();
      if (audio) {
        const when = audio.currentTime;
        for (const clip of clips) playClip(clip, audio, when, 0, doc, mix);
      }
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
    for (const track of stream?.getTracks() || []) track.stop();
    if (audio) await audio.close();
  }
}
