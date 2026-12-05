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

// Local preview guards, not limits on the wire format.
export const MAX_PLAYBACK_SECONDS = 600;
const PLAYBACK_WORK = 65536;
const PLAYBACK_EVENTS = 8192;

export function previewFps(fps) {
  return Number.isFinite(fps) && fps > 0 ? Math.min(24, Math.max(1, fps)) : 12;
}

export function previewDuration(value) {
  return Number.isFinite(value) && value > 0 ? Math.min(MAX_PLAYBACK_SECONDS, value) : 0;
}

// Build one bounded plan for all clips before scheduling any Web Audio nodes.
export function prepareScore(clips, doc, { maxEvents = PLAYBACK_EVENTS, maxWork = PLAYBACK_WORK,
    maxSeconds = MAX_PLAYBACK_SECONDS } = {}) {
  const out = { duration: 0, events: [], limited: false };
  if (!Array.isArray(clips)) return out;
  let remaining = Math.min(PLAYBACK_WORK, maxWork);
  const seconds = Math.min(MAX_PLAYBACK_SECONDS, maxSeconds);
  const eventLimit = Math.min(PLAYBACK_EVENTS, maxEvents);
  const stop = Symbol("preview limit");
  const charge = () => { if (!(remaining > 0)) throw stop; remaining--; };
  let tracks;
  function trackAt(id, property, key) {
    if (!tracks) {
      tracks = new Map();
      for (const chunk of doc?.chunks || []) {
        charge();
        if (chunk.type !== "A" || !Array.isArray(chunk.ops)) continue;
        for (const track of chunk.ops) {
          charge();
          if (track[0] === "TRACK" && track[4]?.length) tracks.set(track[1] + ":" + track[2], track[4]);
        }
      }
    }
    const values = tracks.get(id + ":" + property);
    return values?.[Math.min(key, values.length - 1)]?.[0];
  }
  function clip(ops) {
    if (!Array.isArray(ops)) return;
    let bpm = 120, tpq = 4, volume = 1, startTime = 0;
    for (const [name, a, prop, key] of ops) {
      charge();
      if (name === "TEMPO" && a > 0) bpm = a;
      if (name === "TPQ" && a > 0) tpq = a;
      if (name === "VOLUME") volume = a / 255;
      if (name === "START") startTime = a / 100;
      if (name === "START_KEY") {
        const resolved = trackAt(a, prop, key);
        if (resolved !== undefined) startTime = resolved / 100;
      }
    }
    const tick = 60 / (bpm * tpq);
    const prog = new Map(), patterns = new Map();
    let cursor = 0;
    const tone = (start, freq, dur, gain, type, endFreq = freq) => {
      charge();
      start += startTime;
      const end = start + dur;
      if (!Number.isFinite(start) || !Number.isFinite(end) || start < 0 || end > seconds ||
          out.events.length >= eventLimit) throw stop;
      if (dur <= 0 || !Number.isFinite(freq) || !Number.isFinite(endFreq) ||
          freq <= 0 || endFreq < 0 || !Number.isFinite(gain) || gain < 0) return;
      out.duration = Math.max(out.duration, end);
      out.events.push({ start, freq, dur, gain, type, endFreq });
    };
    function notes(ch, items, at) {
      if (!Array.isArray(items)) return;
      for (const [dt, note, velocity, length] of items) {
        charge();
        at += dt;
        const freq = ch === 9 ? 180 + (note % 12) * 30 : 440 * 2 ** ((note - 69) / 12);
        tone(at * tick, freq, Math.max(1, length) * tick, volume * velocity / 127 * 0.35,
          ch === 9 ? "square" : wave(prog.get(ch) || 0));
      }
    }
    for (const op of ops) {
      charge();
      const [name, a, b, c, d, e] = op;
      if (name === "PROGRAM") prog.set(a, b);
      else if (name === "WAIT") cursor += a;
      else if (name === "NOTES") notes(a, b, cursor);
      else if (name === "PATDEF") patterns.set(a, [b, c]);
      else if (name === "PLAY") {
        cursor += a;
        const pattern = patterns.get(b);
        if (pattern?.[1].length) {
          for (let i = 0; i < c; i++) {
            charge();
            notes(...pattern, cursor + i * d);
          }
        }
      } else if (name === "CW") {
        cursor += a;
        const unit = 1.2 / Math.max(1, b);
        let t = cursor * tick;
        for (const input of String(e)) {
          charge();
          for (const ch of input.toUpperCase()) {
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
        }
      } else if (name === "TONE") {
        cursor += a;
        tone(cursor * tick, b, c * tick, volume * d / 255 * 0.3, ["sine","square","triangle","sawtooth"][e] || "sine");
      } else if (name === "CHIRP") {
        cursor += a;
        tone(cursor * tick, b, d * tick, volume * e / 255 * 0.25, "sine", c);
      }
    }
  }
  try {
    for (const ops of clips) { charge(); clip(ops); }
  } catch (err) {
    if (err !== stop) throw err;
    out.limited = true;
  }
  return out;
}

export function scheduleScore(score, ctx, when = 0, offset = 0, destination = ctx?.destination) {
  if (!ctx || !Number.isFinite(when) || when < 0 || !Number.isFinite(offset) || offset < 0) return;
  for (const { start, freq, dur, gain, type, endFreq } of score.events) {
    if (!gain || start + dur <= offset) continue;
    const elapsed = Math.max(0, offset - start);
    const t = when + Math.max(0, start - offset);
    const stop = t + dur - elapsed;
    if (!(stop > t) || !Number.isFinite(stop)) continue;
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
  }
}

// Single-clip compatibility for callers which do not own a full document score.
export function playClip(ops, ctx, when = 0, offset = 0, doc, destination = ctx?.destination) {
  const score = prepareScore([ops], doc);
  scheduleScore(score, ctx, when, offset, destination);
  return score.duration;
}
