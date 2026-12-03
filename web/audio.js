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

export function playClip(ops, ctx, when = 0) {
  if (!ops) return 0;
  const list = Array.isArray(ops) ? ops : [];
  let tempo = 120, tpq = 4, vol = 0.4;
  const prog = {};
  let cursor = 0;
  let end = when;
  const secPerTick = () => 60 / tempo / tpq;
  const tone = (t, freq, dur, gain, type) => {
    if (dur <= 0 || freq <= 0) return;
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.type = type || "sine";
    o.frequency.value = freq;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(Math.max(0.001, gain), t + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g);
    g.connect(ctx.destination);
    o.start(t);
    o.stop(t + dur + 0.02);
    end = Math.max(end, t + dur);
  };
  for (const op of list) {
    if (!Array.isArray(op) || typeof op[0] !== "string") continue;
    const name = op[0];
    if (name === "TEMPO") tempo = op[1] || 120;
    else if (name === "TPQ") tpq = op[1] || 4;
    else if (name === "VOLUME") vol = (op[1] || 180) / 255;
    else if (name === "PROGRAM") prog[op[1]] = op[2];
    else if (name === "WAIT") cursor += op[1] || 0;
    else if (name === "START") cursor = op[1] || 0;
    else if (name === "NOTES") {
      const ch = op[1];
      let t = cursor;
      for (const n of op[2] || []) {
        t += n[0] || 0;
        const dur = Math.max(0.05, (n[3] || 1) * secPerTick() * 0.9);
        const type = ch === 9 ? "square" : wave(prog[ch] || 0);
        const freq = ch === 9 ? 180 + (n[1] % 12) * 30 : 440 * 2 ** ((n[1] - 69) / 12);
        tone(when + t * secPerTick(), freq, dur, vol * ((n[2] || 100) / 127) * 0.35, type);
      }
    } else if (name === "CW") {
      const dt = op[1] || 0, wpm = op[2] || 20, hz = op[3] || 700, text = op[5] || "";
      cursor += dt;
      const unit = 1.2 / wpm;
      let t = cursor * secPerTick();
      for (const ch of String(text).toUpperCase()) {
        if (ch === " ") { t += unit * 4; continue; }
        const pat = MORSE[ch];
        if (!pat) continue;
        for (const el of pat) {
          const d = el === "-" ? unit * 3 : unit;
          tone(when + t, hz, d * 0.92, vol * 0.4, "sine");
          t += d + unit;
        }
        t += unit * 2;
      }
      cursor += t / secPerTick();
    } else if (name === "TONE") {
      const dt = op[1] || 0, freq = op[2] || 440, durTicks = op[3] || 4;
      cursor += dt;
      const types = ["sine", "square", "triangle", "sawtooth"];
      tone(when + cursor * secPerTick(), freq, durTicks * secPerTick(), vol * 0.3, types[op[5] || 0] || "sine");
      cursor += durTicks;
    } else if (name === "CHIRP") {
      const dt = op[1] || 0, f0 = op[2] || 400, f1 = op[3] || 800, durTicks = op[4] || 8;
      cursor += dt;
      const dur = durTicks * secPerTick();
      const t0 = when + cursor * secPerTick();
      const o = ctx.createOscillator();
      const g = ctx.createGain();
      o.frequency.setValueAtTime(f0, t0);
      o.frequency.linearRampToValueAtTime(f1, t0 + dur);
      g.gain.value = vol * 0.25;
      o.connect(g);
      g.connect(ctx.destination);
      o.start(t0);
      o.stop(t0 + dur);
      cursor += durTicks;
      end = Math.max(end, t0 + dur);
    }
  }
  return end - when;
}
