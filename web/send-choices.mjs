import { FILE_MAGIC, hasFileMagic, prefixInputBytes, scanQrCamera } from "./receive-input.mjs";
import { station } from "./station.mjs";
import { formatBytes } from "./core.js";

const $ = id => document.getElementById(id);
export const QR_LIMIT = 2953; // §17, version 40-L, one byte-mode segment.
const tooLarge = "Too large for one QR code";

export function bindSendChoices(send, getBytes) {
  const main = $("send-card"), toggle = $("send-as"), menu = $("send-menu");
  const items = Object.fromEntries([...menu.children].map(item => [item.dataset.send, item]));

  function updateDefault() {
    const item = items[station().send];
    main.disabled = item.disabled;
    main.dataset.disabledTitle = item.dataset.disabledTitle || "";
  }
  function update() {
    const bytes = getBytes();
    const size = bytes ? bytes.length + (hasFileMagic(bytes) ? 0 : FILE_MAGIC.length) : 0;
    const oversized = size > QR_LIMIT;
    items.qr.disabled = !bytes || oversized;
    items.qr.textContent = oversized ? `QR: ${formatBytes(size, true)} of ${formatBytes(QR_LIMIT, true)} max` : "QR code";
    items.qr.dataset.disabledTitle = oversized ? tooLarge : "";
    items.file.disabled = toggle.disabled = !bytes;
    updateDefault();
  }
  function showMenu(show) {
    menu.hidden = !show;
    toggle.setAttribute("aria-expanded", String(show));
    if (show) menu.querySelector(":enabled")?.focus();
  }
  main.onclick = () => send(station().send);
  toggle.onclick = () => showMenu(menu.hidden);
  menu.onclick = event => {
    const item = event.target.closest("[data-send]");
    if (!item || item.disabled) return;
    showMenu(false);
    toggle.focus();
    send(item.dataset.send);
  };
  $("send-control").onfocusout = event => {
    if (!event.currentTarget.contains(event.relatedTarget)) showMenu(false);
  };
  document.addEventListener("pointerdown", event => {
    if (!menu.hidden && !event.target.closest("#send-control")) showMenu(false);
  });
  $("send-control").onkeydown = event => {
    if (event.key === "Escape" && !menu.hidden) {
      showMenu(false);
      toggle.focus();
    } else if (["ArrowDown", "ArrowUp"].includes(event.key) && event.target !== main) {
      if (menu.hidden) showMenu(true);
      else {
        const enabled = [...menu.querySelectorAll(":enabled")];
        const step = event.key === "ArrowDown" ? 1 : -1;
        enabled[(enabled.indexOf(event.target) + step + enabled.length) % enabled.length]?.focus();
      }
    } else return;
    event.preventDefault();
    event.stopPropagation();
  };
  return {
    update,
    setAudioAvailable(available) {
      items.audio.disabled = !available;
      updateDefault();
    },
  };
}

export function showCardQr(api, bytes) {
  const file = hasFileMagic(bytes) ? bytes : prefixInputBytes(FILE_MAGIC, bytes, QR_LIMIT);
  const modules = api.qr_modules(file);
  const width = Math.sqrt(modules.length);
  const canvas = $("card-qr");
  const scale = 6, quiet = 4;
  canvas.width = canvas.height = (width + quiet * 2) * scale;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "white";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "black";
  for (let i = 0; i < modules.length; i++) {
    if (modules[i]) ctx.fillRect((i % width + quiet) * scale, (Math.floor(i / width) + quiet) * scale, scale, scale);
  }
  $("qr-dialog").showModal();
}

export function bindQrScanner(confirmReplace, openBytes) {
  const dialog = $("scan-dialog"), button = $("scan-qr");
  const video = dialog.querySelector("video");
  let session;
  function stop() {
    session?.abort();
    session = null;
  }
  dialog.onclose = () => { if (!dialog.open) stop(); };
  window.addEventListener("pagehide", () => {
    stop();
    if (dialog.open) dialog.close();
  });
  button.onclick = async () => {
    if (!await confirmReplace()) return;
    button.title = "Scan QR code";
    const camera = session = new AbortController();
    dialog.showModal();
    try {
      const bytes = await scanQrCamera(video, camera.signal, hasFileMagic);
      if (bytes && dialog.open && session === camera) {
        dialog.close();
        await openBytes(bytes, "qr.sbrd");
      }
    } catch (error) {
      if (session === camera) button.title = error.message;
    } finally {
      if (dialog.open && session === camera) dialog.close();
    }
  };
}
