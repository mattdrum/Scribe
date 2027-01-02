const storageKey = "scribe.trustedKeys.v1";
export const demoKey = "03a107bff3ce10be1d70dd18e74bc09967e4d6309ba50d5f1ddc8664125531b8";
export const normalizeCall = call => call.trim().replace(/[a-z]/g, c => c.toUpperCase());
const validKey = key => typeof key === "string" && /^[0-9a-f]{64}$/i.test(key);

export function readKeys(storage) {
  const keys = Object.create(null);
  try {
    for (const [call, key] of Object.entries(JSON.parse((storage ?? localStorage).getItem(storageKey)) || {})) {
      if (normalizeCall(call) && validKey(key) && key.toLowerCase() !== demoKey) keys[normalizeCall(call)] = key.toLowerCase();
    }
  } catch { /* An unavailable or malformed store has no usable pins. */ }
  return keys;
}

export function saveKey(call, key, storage = localStorage) {
  const keys = readKeys(storage);
  call = normalizeCall(call);
  if (!call) throw Error("Enter a callsign.");
  if (key === null) delete keys[call];
  else {
    if (!validKey(key) || key.toLowerCase() === demoKey) throw Error("Choose a station key.");
    keys[call] = key.toLowerCase();
  }
  storage.setItem(storageKey, JSON.stringify(keys));
  globalThis.dispatchEvent?.(new Event("scribe-keys-changed"));
}

export function syncKeys(update, repaint) {
  const sync = () => update(JSON.stringify(readKeys()));
  const changed = () => { sync(); repaint(); };
  sync();
  window.addEventListener("scribe-keys-changed", changed);
  window.addEventListener("storage", event => {
    if (!event.key || event.key === storageKey) changed();
  });
}

const labels = {
  verified: "Verified", unknown_key: "Signed · unknown key", demo_key: "Demo key",
  key_mismatch: "Key mismatch", partial: "Partially signed", invalid: "Unverified",
};
const colors = {verified:"#146e32",unknown_key:"#445262",demo_key:"#8a6622",key_mismatch:"#b04812",partial:"#9c3418",invalid:"#8c2814"};

export function signatureChip(chip, info, changed) {
  chip.hidden = !info;
  if (!info) return;
  const {status, signer, fingerprint} = info;
  const suffix = status === "unknown_key" ? fingerprint :
    ["verified","demo_key","key_mismatch"].includes(status) ? signer : "";
  chip.textContent = (changed ? "Unsigned edit · original " : "") + labels[status] + (suffix ? " · " + suffix : "");
  chip.style.backgroundColor = changed ? colors.unknown_key : colors[status];
  chip.style.color = "white";
  chip.style.borderColor = "transparent";
  chip.title = [signer, fingerprint].filter(Boolean).join(" · ");
  chip.onclick = () => inspectKeys(info);
}

export function inspectKeys(info) {
  const dialog = document.createElement("dialog");
  dialog.setAttribute("aria-label", "Signing keys");
  function add(tag, text, parent = dialog) {
    const el = document.createElement(tag);
    el.textContent = text;
    parent.append(el);
    return el;
  }
  function button(label, action, parent = dialog) {
    add("button", label, parent).onclick = action;
  }
  function action(call, key) {
    try { saveKey(call, key); dialog.close(); }
    catch (error) { add("p", error.message); }
  }
  add("h2", info ? "Signature" : "Saved keys");
  const keys = readKeys();
  if (info) {
    const fields = add("dl", "");
    for (const [name, value] of [["Signer",info.signer],["Status",labels[info.status]],["Fingerprint",info.fingerprint]]) {
      add("dt", name, fields);
      add("dd", value || "Unavailable", fields);
    }
    if (info.intact && !info.is_demo_key && info.signer && validKey(info.key_hex) && keys[info.signer] !== info.key_hex) {
      button(keys[info.signer] ? "Replace key" : "Pin key", () => action(info.signer, info.key_hex));
    }
    add("h3", "Saved keys");
  }
  for (const [call, key] of Object.entries(keys)) {
    const row = add("p", call + " ");
    const display = add("code", key, row);
    display.style.overflowWrap = "anywhere";
    button("Remove key", () => action(call, null), row);
  }
  if (!Object.keys(keys).length) add("p", "No saved keys");
  button("Close", () => dialog.close());
  document.body.append(dialog);
  dialog.addEventListener("close", () => dialog.remove(), {once:true});
  dialog.showModal();
}
