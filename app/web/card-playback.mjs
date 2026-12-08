import {prepareScore, previewDuration, scheduleScore} from "./audio.js";

// Each card surface owns its clock. Only one preview can play audio at a time.
let foreground;
export function cardPlayback(controls, paint, onError) {
  const play = controls.querySelector("[data-play]");
  const stop = controls.querySelector("[data-stop]");
  let frame, audio, time = 0, duration = 0, visual = 0, loop = false, score, finishPreview, editing = false;
  function buttons() {
    controls.hidden = editing || !duration;
    play.textContent = frame == null ? "Play" : "Pause";
    stop.hidden = frame == null && !time;
  }
  function pause() {
    cancelAnimationFrame(frame);
    frame = null;
    if (foreground === pause) foreground = null;
    if (audio) { audio.close().catch(() => {}); audio = null; }
    buttons();
    const done = finishPreview;
    finishPreview = null;
    done?.();
  }
  function seek(seconds) {
    time = Math.min(duration, Math.max(0, seconds));
    paint(time);
    buttons();
  }
  function start(previewFinished) {
    if (!duration || frame != null) return;
    foreground?.();
    finishPreview = previewFinished;
    if (time >= duration && !previewFinished) seek(0);
    const offset = time;
    const origin = performance.now() - offset * 1000;
    if (score.events.length) {
      const ctx = audio = new AudioContext();
      const sound = () => {
        if (ctx === audio) scheduleScore(score, ctx, ctx.currentTime, (performance.now() - origin) / 1000);
      };
      if (ctx.state === "running") sound();
      else {
        // A browser can require a gesture for sound. Keep an audio-only
        // card at its first frame until the operator can use Play.
        if (!visual && navigator.userActivation && !navigator.userActivation.hasBeenActive) { pause(); return; }
        ctx.resume().then(sound).catch(() => {});
      }
    }
    foreground = pause;
    function tick(now) {
      try {
        const elapsed = Math.max(0, (now - origin) / 1000);
        const sample = Math.min(elapsed, duration);
        if (sample !== time) { time = sample; paint(time); }
        if (elapsed >= duration) {
          pause();
          if (loop && !previewFinished) start();
        } else frame = requestAnimationFrame(tick);
      } catch (error) { pause(); onError(error); }
    }
    frame = requestAnimationFrame(tick);
    buttons();
  }
  function configure(view, doc) {
    const raw = (view.timeline?.duration_ms || 0) / 1000;
    visual = previewDuration(raw);
    score = prepareScore(view.audio, doc);
    duration = Math.max(visual, score.duration);
    loop = Boolean(view.timeline?.loop);
    if (!duration) { pause(); time = 0; }
    buttons();
    return {duration, limited: score.limited || visual < raw};
  }
  function reset() { pause(); time = 0; buttons(); }
  play.onclick = () => frame == null ? start() : pause();
  stop.onclick = () => { pause(); seek(0); };
  window.addEventListener("pagehide", pause);
  buttons();
  return {
    configure, reset, pause,
    setEditing(value) { editing = value; reset(); },
    preview(seconds, done) {
      if (!duration || !editing) return false;
      pause();
      seek(seconds);
      start(done);
      return true;
    },
    autoplay() { if (!editing && document.documentElement.dataset.autoplay !== "off") start(); },
    seek(seconds) {
      const resume = frame != null;
      pause();
      seek(seconds);
      if (resume) start();
    },
  };
}
