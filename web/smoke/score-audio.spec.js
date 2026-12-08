import {test, expect} from "@playwright/test";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";

// A machine without a sound device runs Chromium's audio clock far slower than real time,
// which truncates and shifts the recorded track. The fake output sink keeps a real-time clock.
test.use({ launchOptions: { args: ["--no-sandbox", "--disable-dev-shm-usage", "--disable-audio-output", "--disable-features=FileSystemAccessAPI,FileSystemAccessLocal"] } });

test("the gallery jingle's note onsets match the Python reference", async ({page}) => {
  const bytes = readFileSync(new URL("../../app/web/examples/audio_jingle/audio_jingle.sbrd", import.meta.url));
  await page.goto("/");
  const times = await page.evaluate(async bytes => {
    const api = await (await import("/core.js")).loadCore();
    const {playClip} = await import("/audio.js");
    const doc = JSON.parse(api.decode_json(Uint8Array.from(bytes)));
    const ops = doc.chunks.find(c => c.type === "u").ops;
    const starts = [];
    const param = {setValueAtTime(){}, exponentialRampToValueAtTime(){}, linearRampToValueAtTime(){}};
    const ctx = {createOscillator: () => ({connect(){}, stop(){}, frequency:param, start(t){ starts.push(Math.round(t*1000)); }}),
      createGain: () => ({connect(){}, gain:param})};
    // Omit the chirp and Morse audio while preserving their score deltas.
    playClip(ops.map(op => ["CW","CHIRP"].includes(op[0]) ? ["WAIT",op[1]] : op), ctx);
    return starts;
  }, [...bytes]);
  expect(times).toHaveLength(74);
  // SHA-256 of the millisecond onsets from scribe.audio.clip_events(audio_jingle).
  expect(createHash("sha256").update(JSON.stringify(times)).digest("hex")).toBe("52165e9189b75d4114bc590b23d706f5918311fe5a1d694e502aaa8875468ba7");
});

test("WebM includes audible score data at the animation key", async ({page}) => {
  await page.goto("/");
  await page.locator("#name").click(); // A user gesture unlocks Web Audio in Chromium.
  const result = await page.evaluate(async () => {
    const {recordWebm} = await import("/animation.js");
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 64;
    const render = async t => { const c = canvas.getContext("2d"); c.fillStyle = t ? "red":"blue"; c.fillRect(0,0,64,64); return canvas; };
    const clip = [["START_KEY",7,0,1],["TEMPO",120],["TPQ",4],["TONE",0,440,3,255,0]];
    const doc = {chunks:[{type:"A",ops:[["TRACK",7,0,0,[[0,0],[45,1]]]]}]};
    const blob = await recordWebm(render, 1000, [clip], doc);
    const ctx = new AudioContext();
    try {
      const audio = await ctx.decodeAudioData(await blob.arrayBuffer());
      const peak = (a,b) => audio.getChannelData(0).slice(a*audio.sampleRate,b*audio.sampleRate).reduce((m,v)=>Math.max(m,Math.abs(v)),0);
      return [peak(.05,.3), peak(.5,.7)];
    } finally { await ctx.close(); }
  });
  expect(result[0]).toBeLessThan(.005);
  expect(result[1]).toBeGreaterThan(.03);
});
