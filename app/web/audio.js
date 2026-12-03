// Receiver-side synth for a SCRIBE audio chunk: GM-ish tones, CW, and sweeps.
const MORSE = {
  A: ".-", B: "-...", C: "-.-.", D: "-..", E: ".", F: "..-.", G: "--.", H: "....", I: "..", J: ".---",
  K: "-.-", L: ".-..", M: "--", N: "-.", O: "---", P: ".--.", Q: "--.-", R: ".-.", S: "...", T: "-",
  U: "..-", V: "...-", W: ".--", X: "-..-", Y: "-.--", Z: "--..",
  0: "-----", 1: ".----", 2: "..---", 3: "...--", 4: "....-", 5: ".....", 6: "-....", 7: "--...", 8: "---..", 9: "----.",
  "/": "-..-.", "?": "..--..", ".": ".-.-.-", ",": "--..--",
};

function wave(prog) {
  const p = prog | 0;
  if (p >= 32 && p <= 40) return "sawtooth";
  if (p >= 40 && p <= 48) return "triangle";
  if (p >= 48 && p <= 55) return "square";
  if (p === 80 || p === 81) return "square";
  return "sine";
}

export function playClip(ops, ctx, when = 0, offset = 0, doc, destination = ctx?.destination) {
  if (!Array.isArray(ops)) return 0;
  let bpm = 120, tpq = 4, volume = 1, startTime = 0;
  for (const [name, a, prop, key] of ops) {
    if (name === "TEMPO" && a > 0) bpm = a;
    if (name === "TPQ" && a > 0) tpq = a;
    if (name === "VOLUME") volume = a / 255;
    if (name === "START") startTime = a / 100;
    if (name === "START_KEY") {
      for (const chunk of doc?.chunks || []) {
        if (chunk.type !== "A") continue;
        for (const track of chunk.ops) {
          if (track[0] !== "TRACK" || track[1] !== a || track[2] !== prop || !track[4].length) continue;
          startTime = track[4][Math.min(key, track[4].length - 1)][0] / 100;
        }
      }
    }
  }
  const tick = 60 / (bpm * tpq);
  const prog = new Map(), patterns = new Map();
  let cursor = 0, end = 0, events = 0;
  const tone = (start, freq, dur, gain, type, endFreq = freq) => {
    if (++events > 8192) return;
    start += startTime;
    if (dur <= 0 || freq <= 0) return;
    end = Math.max(end, start + dur);
    if (!ctx || !gain || start + dur <= offset) return;
    const elapsed = Math.max(0, offset - start);
    const t = when + Math.max(0, start - offset);
    const stop = t + dur - elapsed;
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.type = type;
    o.frequency.setValueAtTime(freq + (endFreq - freq) * elapsed / dur, t);
    if (endFreq !== freq) o.frequency.linearRampToValueAtTime(endFreq, stop);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(Math.max(0.001, gain), Math.min(stop, t + 0.01));
    g.gain.exponentialRampToValueAtTime(0.0001, stop);
    o.connect(g);
    g.connect(destination);
    o.start(t);
    o.stop(stop);
  };
  function notes(ch, items, at) {
    for (const [dt, note, velocity, length] of items) {
      if (events >= 8192) break;
      at += dt;
      const freq = ch === 9 ? 180 + (note % 12) * 30 : 440 * 2 ** ((note - 69) / 12);
      tone(at * tick, freq, Math.max(1, length) * tick, volume * velocity / 127 * 0.35,
        ch === 9 ? "square" : wave(prog.get(ch) || 0));
    }
  }
  for (const op of ops) {
    if (events >= 8192) break;
    const [name, a, b, c, d, e] = op;
    if (name === "PROGRAM") prog.set(a, b);
    else if (name === "WAIT") cursor += a;
    else if (name === "NOTES") notes(a, b, cursor);
    else if (name === "PATDEF") patterns.set(a, [b, c]);
    else if (name === "PLAY") {
      cursor += a;
      const pattern = patterns.get(b);
      if (pattern?.[1].length) {
        for (let i = 0; i < c && events < 8192; i++) notes(...pattern, cursor + i * d);
      }
    } else if (name === "CW") {
      cursor += a;
      const unit = 1.2 / Math.max(1, b);
      let t = cursor * tick;
      for (const ch of String(e).toUpperCase()) {
        if (events >= 8192) break;
        if (ch === " ") { t += unit * 4; continue; }
        const pat = MORSE[ch];
        if (!pat) continue;
        for (const el of pat) {
          const duration = el === "-" ? unit * 3 : unit;
          tone(t, c, duration * 0.92, volume * d / 255 * 0.4, "sine");
          t += duration + unit;
        }
        t += unit * 2;
      }
    } else if (name === "TONE") {
      cursor += a;
      tone(cursor * tick, b, c * tick, volume * d / 255 * 0.3, ["sine","square","triangle","sawtooth"][e] || "sine");
    } else if (name === "CHIRP") {
      cursor += a;
      tone(cursor * tick, b, d * tick, volume * e / 255 * 0.25, "sine", c);
    }
  }
  return end;
}
