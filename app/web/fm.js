// FM bulletin controls. Audio runs in the desktop or Android shell.
// Airtime here matches app/fm/src/airtime.rs (SPEC §33).

import { addressedToStation } from "./address-match.mjs";
import { MAX_INPUT_BYTES, readBase64Bytes } from "./receive-input.mjs";
import { createListenActivity } from "./listen-activity.mjs";

const $ = (id) => document.getElementById(id);
const SYMBOL = 0.18;
const CAP = { 16: 85, 15: 128, 14: 170 };
const MAGIC = [0x89, 0x53, 0x43, 0x52, 0x42, 0x0d, 0x0a, 0x1a];
let openBytes = () => {};
let listening = false;
let timer = null;
let polling = false;
let waterfallY = 0;
let shot = false;
let shotView = "tx";


let reviewSend, getDocumentBytes, canSend, decodeCard, addBulletin;
let activity = null;
let listenSeq = 0;
export function bind(open, review, getBytes, validCard, decode, onReceipt) {
  decodeCard = decode;
  addBulletin = onReceipt;
  canSend = validCard;
  getDocumentBytes = getBytes;
  reviewSend = review;
  openBytes = open;
  for (const id of ["fm-call", "fm-mode", "fm-parity", "fm-lead", "fm-cw", "fm-path"]) {
    $(id).addEventListener("input", refresh);
    $(id).addEventListener("change", refresh);
  }
  $("fm-send").onclick = () => sendBulletin();
  $("fm-text-send").onclick = () => sendText();
  $("fm-tone").onclick = () => tone();
  $("fm-listen").onclick = () => toggleListen();
  activity = createListenActivity($("listen-activity-slot"), { status: $("fm-status") });
  $("fm-end").onclick = () => endSession();
  const q = new URLSearchParams(location.search);
  $("fm-text").addEventListener("input", refresh);
  shot = q.get("fmshot") === "1";
  shotView = q.get("fmview") || "tx";
  const saved = localStorage.getItem("scribe-fm-call");
  if (saved && !shot) $("fm-call").value = saved;
  refresh();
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

function estimate(bytes = getDocumentBytes()) {
  const mode = Number($("fm-mode").value) || 16;
  const parity = Math.max(0, Math.min(15, Number($("fm-parity").value) || 0));
  const lead = Math.max(0, Math.min(16, Math.round((Number($("fm-lead").value) || 0.36) / SYMBOL)));
  if (!bytes?.length) return null;
  const cap = (CAP[mode] || 85) - 5;
  const app = onAirLen(bytes);
  const data = Math.ceil(app / cap);
  const frames = data + parity;
  return { app, data, frames, seconds: (lead + 7 * frames) * SYMBOL, mode, parity, lead };
}

export function updateAirtime() { refresh(); }

function refresh() {
  localStorage.setItem("scribe-fm-call", callsign());
  let a = null;
  try { a = estimate(); } catch (e) { a = null; }
  $("fm-send").disabled = !a || !canSend() || !callsign() || a.data > 64;
  $("fm-send").dataset.reason = !a || !canSend() ? "Open a valid card" : !callsign() ? "Enter your callsign" : "The card exceeds 64 data frames";
  $("fm-text-send").disabled = !callsign() || !$("fm-text").value.trim() || new TextEncoder().encode($("fm-text").value).length > 170;
  $("fm-listen").disabled = !listening && !callsign();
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
  const bytes = getDocumentBytes();
  if (!callsign()) { status("Enter the station callsign. A suffix such as /P is carried in the payload."); return; }
  if (!bytes?.length) { status("Open or draw a message first."); return; }
  try {
    const options = opts();
    const air = estimate(bytes);
    if (air.data > 64) { status("This document exceeds 64 data frames in the selected mode. Choose a larger mode or shorten the document."); return; }
    const mode = $("fm-mode").selectedOptions[0].text + " · " + air.seconds.toFixed(1) + " s estimated airtime";
    if (!await reviewSend({bytes, call: options.callsign, mode, action: "Send bulletin"})) return;
    if (bytes !== getDocumentBytes() || options.callsign !== callsign()) return;
    status(await invoke("transmit", { ...options, documentB64: b64(bytes) }));
  } catch (e) { status(e.message || String(e)); }
}

async function sendText() {
  if (!callsign()) { status("Enter the station callsign."); return; }
  const text = $("fm-text").value;
  if (!text.trim()) { status("Type the Rattlegram text to send."); return; }
  if (new TextEncoder().encode(text).length > 170) { status("Rattlegram text can contain up to 170 bytes."); return; }
  try {
    const {callsign: call, leadS, cw} = opts();
    if (!await reviewSend({text, call, mode: "Rattlegram", action: "Send text"})) return;
    status(await invoke("transmit_text", {callsign: call, text, leadS, cw}));
    chatMessage(call + " (you)", text);
    if ($("fm-text").value === text) $("fm-text").value = "";
    refresh();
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
    activity?.show();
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
  if (timer) clearInterval(timer);
  timer = null;
}

async function poll() {
  if (polling) return;
  polling = true;
  let out;
  try { out = await invoke("poll"); }
  catch (e) { return; }
  finally { polling = false; }
  if (!out) return;
  const bar = $("fm-meter").firstElementChild;
  bar.style.width = Math.round((out.level || 0) * 100) + "%";
  $("fm-frames").textContent = out.frames || "frames —";
  if (out.waterfall) drawRow(out.waterfall);
  if (Array.isArray(out.listen)) {
    const fresh = out.listen.filter(ev => ev.seq > listenSeq);
    if (fresh.length) listenSeq = fresh[fresh.length - 1].seq;
    if (fresh.length || out.listenStatus) activity?.add(fresh, out.listenStatus, out.listenProgress);
    if (fresh.length || out.listenStatus) activity?.show();
  }
  if (listening && out.listening === false) {
    listening = false;
    $("fm-listen").textContent = "Listen";
    stopPoll();
  }
  for (const ev of out.events || []) {
    if (ev.kind === "text") chatMessage(ev.call, ev.text);
    else if (ev.kind === "status") status(ev.text);
    else if (ev.kind === "bulletin") {
      if (!ev.b64) continue;
      const list = $("fm-rx-log");
      if (Array.from(list.children).some(item => item.bulletinKey?.call === ev.call &&
          item.bulletinKey?.msgId === ev.msgId && item.bulletinKey?.encoded === ev.b64)) continue;
      let file;
      try {
        const stream = readBase64Bytes(ev.b64, MAX_INPUT_BYTES - MAGIC.length);
        file = new Uint8Array(MAGIC.length + stream.byteLength);
        file.set(MAGIC);
        file.set(stream, MAGIC.length);
      } catch (error) {
        status(error.message || String(error));
        continue;
      }
      let msg;
      try { msg = decodeCard(file)?.msg; } catch { /* Keep the original bulletin available. */ }
      const toMe = addressedToStation(msg, ev.call);
      const item = addBulletin(ev.call + " bulletin " + ev.frames, toMe);
      item.bulletinKey = { call: ev.call, msgId: ev.msgId, encoded: ev.b64 };
      const open = document.createElement("button");
      open.type = "button";
      open.textContent = "Open received bulletin";
      open.onclick = async () => {
        try {
          if (!await openBytes(file, ev.call.replace(/[^\w.-]+/g, "") + ".sbrd")) return;
          status("Opened a bulletin from " + ev.call + ".");
        } catch (error) { status(error.message || String(error)); }
      };
      item.append(" ", open);
      status("Received a bulletin from " + ev.call + "." + (toMe ? " · To you" : ""));
    }
  }
}

export function chatMessage(call, text) {
  const item = push($("fm-text-log"), "");
  const sender = document.createElement("strong");
  sender.textContent = call;
  item.append(sender, document.createTextNode(text));
}
function push(list, text) {
  const li = document.createElement("li");
  li.textContent = text;
  list.prepend(li);
  while (list.children.length > 40) list.removeChild(list.lastChild);
  return li;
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
  if (!$("fm-call").value) $("fm-call").value = "N0SIM/P";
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
  push($("fm-text-log"), "N0SIM: Hello from the Rattlegram app");
  push($("fm-rx-log"), "N0SIM/P bulletin 7/8 (60)");
  status("Listening. Hold the phone against the radio speaker.");
  $("fm-listen").textContent = "Stop listening";
  if (shotView !== "listen") $("fm-coach").closest("details").open = true;
}
