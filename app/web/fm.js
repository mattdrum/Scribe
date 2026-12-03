import {feedAddress} from "./info-products.js";
// FM bulletin controls. Audio runs in the desktop or Android shell.
// Airtime here matches app/fm/src/airtime.rs (SPEC §33).

import {requestFields,readRequest,responder,showRequest} from "./info-service.js";
import * as editor from "./editor.js";

const $ = (id) => document.getElementById(id);
const SYMBOL = 0.18;
const CAP = { 16: 85, 15: 128, 14: 170 };
const MAGIC = [0x89, 0x53, 0x43, 0x52, 0x42, 0x0d, 0x0a, 0x1a];
let openBytes = () => {};
let listening = false;
let timer = null;
let waterfallY = 0;
let shot = false;
let shotView = "tx";
const seen = new Map();
let service, encodeDocument;

export function bind(open, encode) {
  encodeDocument=encode;
  const form=$("fm-request");
  const request=requestFields(form);
  form.onsubmit=async event=>{
    event.preventDefault();
    const button=form.querySelector("button");
    button.disabled=true;
    try {
      const bytes=request(encode);
      if (!listening) await toggleListen();
      if (listening) status(await invoke("transmit",{...opts(),documentB64:b64(bytes)}));
    } catch (error) {status(error.message || String(error));}
    finally {button.disabled=false;}
  };
  service=responder({encode,enabled:()=>listening && $("fm-responder").checked,
    station:()=>callsign().toUpperCase(),notice:status,transmit:async(bytes,caller)=>{
      const options=opts();
      await invoke("transmit",{...options,documentB64:b64(bytes)});
      push($("fm-rx-log"),"Reply to "+caller+" queued ("+bytes.length+" bytes).");
      const frames=Math.ceil(onAirLen(bytes)/(CAP[options.mode]-5))+options.parity;
      await new Promise(done=>setTimeout(done,1000*(options.leadS+7*frames*SYMBOL+0.5)));
    }});
  const feed=$("fm-news-feed");
  feed.value=localStorage.getItem("scribe-info-feed") || "";
  feed.onchange=()=>{
    try {
      const url=feedAddress(feed.value);
      if(url)localStorage.setItem("scribe-info-feed",url); else localStorage.removeItem("scribe-info-feed");
      feed.value=url;
      status(url?"Gateway news feed saved.":"Gateway news feed cleared.");
    } catch(error) {
      feed.value=localStorage.getItem("scribe-info-feed") || "";
      status(error.message);
    }
  };
  $("fm-responder").onchange=()=>{if(!$("fm-responder").checked)service.stop();};
  $("fm-call").addEventListener("input",()=>service.stop());
  openBytes = open;
  for (const id of ["fm-call", "fm-mode", "fm-parity", "fm-lead", "fm-cw", "fm-path"]) {
    $(id).addEventListener("input", refresh);
    $(id).addEventListener("change", refresh);
  }
  $("fm-send").onclick = () => sendBulletin();
  $("fm-text-send").onclick = () => sendText();
  $("fm-tone").onclick = () => tone();
  $("fm-listen").onclick = () => toggleListen();
  $("fm-end").onclick = () => endSession();
  const q = new URLSearchParams(location.search);
  shot = q.get("fmshot") === "1";
  shotView = q.get("fmview") || "tx";
  const saved = localStorage.getItem("scribe-fm-call");
  if (saved && !shot) $("fm-call").value = saved;
  refresh();
}

export function opened(bytes) {
  const request=readRequest(bytes,encodeDocument);
  if (!request) return;
  showRequest($("fm-request"),request);
  status("Opened "+request.product.name+" request for "+request.gateway+". Choose Listen, then Send bulletin.");
}

export function afterLoad() {
  if (shot) preview();
  else refresh();
}

function tauri() {
  const t = window.__TAURI_INTERNALS__;
  return t && t.invoke ? t : null;
}

function invoke(cmd, args) {
  const t = tauri();
  if (!t) return Promise.reject(new Error("The FM bulletin runs in the SCRIBE app on Android or the desktop. This page can still estimate airtime."));
  return t.invoke("plugin:scribefm|" + cmd, args || {});
}

function callsign() {
  return $("fm-call").value.trim();
}

function splitCall(full) {
  const t = full.trim();
  const i = t.indexOf("/");
  const suffix = i >= 0 ? t.slice(i) : "";
  return { suffix };
}

function onAirLen(bytes) {
  let n = bytes.length;
  if (n >= 8 && MAGIC.every((b, i) => bytes[i] === b)) n -= 8;
  return n + 1 + new TextEncoder().encode(splitCall(callsign()).suffix).length;
}

function estimate() {
  const bytes = editor.fileBytes();
  const mode = Number($("fm-mode").value) || 16;
  const parity = Math.max(0, Math.min(15, Number($("fm-parity").value) || 0));
  const lead = Math.max(0, Math.min(16, Math.round((Number($("fm-lead").value) || 0.36) / SYMBOL)));
  if (!bytes.length) return null;
  const cap = (CAP[mode] || 85) - 5;
  const app = onAirLen(bytes);
  const data = Math.ceil(app / cap);
  const frames = data + parity;
  return { app, data, frames, seconds: (lead + 7 * frames) * SYMBOL, mode, parity, lead };
}

function refresh() {
  localStorage.setItem("scribe-fm-call", callsign());
  let a = null;
  try { a = estimate(); } catch (e) { a = null; }
  const path = $("fm-path").value === "cable"
    ? "Cable or Digirig: set that USB device as the system sound input and output. The radio still keys by VOX."
    : "Phone against the radio: speaker to mic, mic to speaker.";
  if (!a) {
    $("fm-airtime").textContent = "Open a message to estimate airtime. " + path;
    return;
  }
  const cw = $("fm-cw").checked ? " CW ID (20 wpm) goes out every 10 minutes and when the session ends." : "";
  $("fm-airtime").textContent = `${a.seconds.toFixed(2)} s on the air, ${a.data} data frame${a.data === 1 ? "" : "s"} + ${a.parity} parity, mode ${a.mode}, lead-in ${(a.lead * SYMBOL).toFixed(2)} s. ${path}${cw}`;
}

function b64(bytes) {
  let s = "";
  for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
  return btoa(s);
}

function fromB64(s) {
  const bin = atob(s);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function opts() {
  return {
    callsign: callsign(),
    mode: Number($("fm-mode").value) || 16,
    parity: Math.max(0, Math.min(15, Number($("fm-parity").value) || 0)),
    leadS: Number($("fm-lead").value) || 0.36,
    cw: $("fm-cw").checked,
  };
}

function status(text) {
  $("fm-status").textContent = text;
}

async function sendBulletin() {
  refresh();
  const bytes = editor.fileBytes();
  if (!callsign()) { status("Enter the station callsign. A suffix such as /P is carried in the payload."); return; }
  if (!bytes.length) { status("Open or draw a message first."); return; }
  try {
    status(await invoke("transmit", { ...opts(), documentB64: b64(bytes) }));
  } catch (e) { status(e.message || String(e)); }
}

async function sendText() {
  if (!callsign()) { status("Enter the station callsign."); return; }
  const text = $("fm-text").value;
  if (!text) { status("Type the Rattlegram text to send."); return; }
  try {
    status(await invoke("transmit_text", { callsign: callsign(), text, leadS: opts().leadS, cw: opts().cw }));
  } catch (e) { status(e.message || String(e)); }
}

async function tone() {
  try { status(await invoke("level_test", { leadS: opts().leadS })); }
  catch (e) { status(e.message || String(e)); }
}

async function toggleListen() {
  if (listening) {
    try { await invoke("stop_listen"); } catch (e) { status(e.message || String(e)); }
    listening = false;
    $("fm-listen").textContent = "Listen";
    stopPoll();
    return;
  }
  if (!callsign()) { status("Enter the station callsign before listening."); return; }
  try {
    status(await invoke("start_listen", { callsign: callsign(), cw: opts().cw }));
    listening = true;
    $("fm-listen").textContent = "Stop listening";
    startPoll();
  } catch (e) { status(e.message || String(e)); }
}

async function endSession() {
  try {
    status(await invoke("end_session"));
  } catch (e) { status(e.message || String(e)); }
  listening = false;
  $("fm-listen").textContent = "Listen";
  stopPoll();
}

function startPoll() {
  stopPoll();
  timer = setInterval(poll, 200);
}
function stopPoll() {
  service?.stop();
  if (timer) clearInterval(timer);
  timer = null;
}

async function poll() {
  let out;
  try { out = await invoke("poll"); }
  catch (e) { return; }
  const bar = $("fm-meter").firstElementChild;
  bar.style.width = Math.round((out.level || 0) * 100) + "%";
  $("fm-frames").textContent = out.frames || "frames —";
  if (out.waterfall) drawRow(out.waterfall);
  for (const ev of out.events || []) {
    if (ev.kind === "text") push($("fm-text-log"), `${ev.call}: ${ev.text}`);
    else if (ev.kind === "status") status(ev.text);
    else if (ev.kind === "bulletin") {
      const key = ev.call + ":" + ev.msgId;
      push($("fm-rx-log"), `${ev.call} bulletin ${ev.frames} (${ev.msgId})`);
      if (ev.b64) {
        const bytes = fromB64(ev.b64);
        const req=readRequest(bytes,encodeDocument);
        if(req) {
          service.receive(bytes,ev.call.toUpperCase());
          status("Request from "+ev.call+" to "+req.gateway+" · "+req.product.name);
          continue;
        }
        if(seen.get(key)===ev.b64) continue;
        seen.set(key,ev.b64);
        if(seen.size>96)seen.delete(seen.keys().next().value);
        const name = (ev.call || "bulletin").replace(/[^\w.-]+/g, "") || "bulletin";
        openBytes(bytes, name + ".sbrd");
        status(`Opened a bulletin from ${ev.call}.`);
      }
    }
  }
}

function push(list, text) {
  const li = document.createElement("li");
  li.textContent = text;
  list.prepend(li);
  while (list.children.length > 40) list.removeChild(list.lastChild);
}

function drawRow(row) {
  const c = $("fm-waterfall");
  const g = c.getContext("2d");
  const img = g.getImageData(0, 0, c.width, c.height);
  const rowBytes = c.width * 4;
  img.data.copyWithin(0, rowBytes);
  for (let x = 0; x < c.width; x++) {
    const v = row[Math.floor(x * row.length / c.width)] || 0;
    const o = (c.height - 1) * rowBytes + x * 4;
    img.data[o] = Math.min(255, v);
    img.data[o + 1] = Math.min(255, 30 + Math.floor(v * 0.7));
    img.data[o + 2] = 90;
    img.data[o + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  waterfallY++;
}

function preview() {
  const examples = document.getElementById("examples");
  if (examples) examples.hidden = true;
  if (!$("fm-call").value) $("fm-call").value = "K4MBD/P";
  $("fm-parity").value = "1";
  try {
    const edit = $("mode");
    if (edit && edit.textContent === "Edit") edit.click();
  } catch (e) { /* core may still be settling; the panel still draws */ }
  refresh();
  $("fm-frames").textContent = "frames 4/8 · bulletin collecting";
  $("fm-meter").firstElementChild.style.width = "62%";
  const row = [];
  for (let i = 0; i < 96; i++) {
    const carrier = Math.exp(-((i - 48) ** 2) / 80);
    row.push(Math.round(40 + 180 * carrier + 30 * Math.sin(i / 3)));
  }
  for (let y = 0; y < 40; y++) drawRow(row.map((v, i) => Math.max(0, Math.min(255, v - y + ((i * 3 + y) % 17)))));
  push($("fm-text-log"), "K4MBD: Hello from the Rattlegram app");
  push($("fm-rx-log"), "K4MBD/P bulletin 7/8 (60)");
  status("Listening. Hold the phone against the radio speaker.");
  $("fm-listen").textContent = "Stop listening";
  const target = document.getElementById(shotView === "listen" ? "fm-waterfall" : "fm-coach");
  const aside = document.querySelector("aside");
  if (target && aside) {
    const y = target.getBoundingClientRect().top - aside.getBoundingClientRect().top + aside.scrollTop;
    aside.scrollTop = Math.max(0, y - 12);
  }
}
