import { MAX_PLAYBACK_SECONDS, prepareScore, scheduleScore } from "./audio.js";

const MAX_FRAME_PIXELS = 4 * 1024 * 1024;
const MAX_EXPORT_PIXELS = 128 * 1024 * 1024;
const MAX_VIDEO_MS = 60_000;
const MAX_VIDEO_BYTES = 64 * 1024 * 1024;

export function checkRasterSize(width, height) {
  const pixels = width * height;
  if (!Number.isSafeInteger(width) || !Number.isSafeInteger(height) ||
      width < 1 || height < 1 || width > 4096 || height > 4096 || pixels > MAX_FRAME_PIXELS) {
    throw new Error("Frame exceeds the receiver’s export pixel limit.");
  }
  return pixels;
}

function checkDuration(duration, limit) {
  if (!Number.isFinite(duration) || duration <= 0 || duration > limit) {
    throw new Error("Animation exceeds the receiver’s export duration limit.");
  }
}

// Both formats sample the same exported view as a still frame. Time is in seconds
// at the renderer boundary and milliseconds in the decoded timeline.
export async function animatedGif(render, timeline, GifWriter) {
  checkDuration(timeline.duration_ms, MAX_PLAYBACK_SECONDS * 1000);
  const ticks = Math.max(1, Math.round(timeline.duration_ms / 10));
  const first = await render(0);
  const width = first.width, height = first.height;
  const pixels = checkRasterSize(width, height);
  const count = Math.min(300, Math.ceil(ticks / 10), Math.floor(MAX_EXPORT_PIXELS / pixels));
  if (Math.ceil(ticks / count) > 65535) throw new Error("Animation exceeds the GIF frame delay range.");
  let writer;
  try {
    writer = new GifWriter(width, height, Boolean(timeline.loop));
    for (let i = 0; i < count; i++) {
      const start = Math.round(ticks * i / count);
      const canvas = i ? await render(start / 100) : first;
      if (canvas.width !== width || canvas.height !== height) throw new Error("GIF frame size changed.");
      const frame = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height);
      writer.append(frame.data, Math.round(ticks * (i + 1) / count) - start);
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
  checkDuration(duration, MAX_VIDEO_MS);
  const score = prepareScore(clips, doc);
  if (score.limited) throw new Error("Score exceeds the receiver’s export sound limit.");
  const audio = score.events.length ? new AudioContext() : null;
  let stream, recorder;
  try {
    if (audio) await audio.resume();
    const canvas = await render(0);
    const width = canvas.width, height = canvas.height;
    const pixels = checkRasterSize(width, height);
    const frames = Math.ceil(duration / 100) + 1;
    if (frames * pixels > MAX_EXPORT_PIXELS) throw new Error("Video exceeds the receiver’s cumulative export pixel limit.");
    const ctx = canvas.getContext("2d");
    stream = canvas.captureStream(10);
    const mix = audio?.createMediaStreamDestination();
    if (mix) stream.addTrack(mix.stream.getAudioTracks()[0]);
    recorder = new MediaRecorder(stream, { mimeType: webmType(Boolean(mix)) });
    const chunks = [];
    let size = 0, fault;
    recorder.ondataavailable = ({ data }) => {
      if (fault || !data.size) return;
      if (data.size > MAX_VIDEO_BYTES - size) {
        fault = new Error("Video exceeds the receiver’s export byte limit.");
        if (recorder.state === "recording") recorder.stop();
        return;
      }
      size += data.size;
      chunks.push(data);
    };
    const stopped = new Promise((resolve, reject) => {
      recorder.onstop = resolve;
      recorder.onerror = event => reject(event.error || new Error("Video recording failed."));
    });
    const paint = async () => {
      recorder.start(500);
      if (audio) scheduleScore(score, audio, audio.currentTime, 0, mix);
      const start = performance.now();
      for (let i = 1; i < frames && recorder.state === "recording"; i++) {
        const due = Math.min(duration, i * 100);
        await new Promise(resolve => setTimeout(resolve, Math.max(0, start + due - performance.now())));
        if (recorder.state !== "recording") break;
        const current = await render(due / 1000);
        if (current.width !== width || current.height !== height) throw new Error("Video frame size changed.");
        ctx.drawImage(current, 0, 0);
      }
      if (recorder.state === "recording") recorder.stop();
    };
    await Promise.all([paint(), stopped]);
    if (fault) throw fault;
    return new Blob(chunks, { type: "video/webm" });
  } finally {
    if (recorder?.state === "recording") recorder.stop();
    for (const track of stream?.getTracks() || []) track.stop();
    if (audio) await audio.close().catch(() => {});
  }
}
