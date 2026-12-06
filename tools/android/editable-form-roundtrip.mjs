// Drives a debug APK on a local emulator through Android's document picker.
// The page is controlled over the WebView debugger. Saves and opens use the
// real system picker. Fictional Harbor Watch answers only.
import { execFileSync } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";

const notes = "Fictional relay café\n第二行 stays\nLast line";
const edited = "Edited fictional line\nStill café";
const pkg = process.env.SCRIBE_PACKAGE || "org.scribe.viewer";

function adb(...args) {
  return execFileSync("adb", args, { encoding: "utf8", maxBuffer: 8 * 1024 * 1024 });
}
function dumpUi() {
  let last = "";
  for (let attempt = 0; attempt < 4; attempt++) {
    try {
      adb("shell", "uiautomator", "dump", "/sdcard/scribe-ui.xml");
      return adb("shell", "cat", "/sdcard/scribe-ui.xml");
    } catch (error) {
      last = error.stderr?.toString() || error.message;
      execFileSync("sleep", ["0.4"]);
    }
  }
  throw new Error(last || "uiautomator dump failed");
}
function boundsCenter(bounds) {
  const match = /\[(\d+),(\d+)\]\[(\d+),(\d+)\]/.exec(bounds);
  if (!match) return null;
  return [Math.round((+match[1] + +match[3]) / 2), Math.round((+match[2] + +match[4]) / 2)];
}
function nodes(xml) {
  const found = [];
  const pattern = /<node\b([^>]*)\/?>/g;
  let match;
  while ((match = pattern.exec(xml))) {
    const attrs = match[1];
    const value = name => new RegExp(`${name}="([^"]*)"`).exec(attrs)?.[1] ?? "";
    found.push({
      text: value("text"), desc: value("content-desc"), id: value("resource-id"),
      pkg: value("package"), bounds: value("bounds"),
    });
  }
  return found;
}
function inPicker(xml) {
  return /com\.(google\.)?android\.documentsui|com\.android\.providers\.downloads/.test(xml);
}
async function tapVisibleText(label) {
  let last = "";
  for (let attempt = 0; attempt < 25; attempt++) {
    last = dumpUi();
    const hit = nodes(last).find(node => node.text === label || node.desc === label);
    if (hit?.bounds && !hit.bounds.startsWith("[0,0][0,0]")) {
      tapNode(hit);
      return;
    }
    await delay(400);
  }
  throw new Error(`Could not tap ${label}.\n${last.slice(0, 1500)}`);
}
function tapNode(node) {
  const point = boundsCenter(node.bounds);
  if (!point) throw new Error(`No bounds for ${node.text || node.desc || node.id}`);
  adb("shell", "input", "tap", String(point[0]), String(point[1]));
}
async function saveWithPicker() {
  let seen = false;
  let last = "";
  for (let attempt = 0; attempt < 40; attempt++) {
    last = dumpUi();
    if (inPicker(last)) {
      seen = true;
      const list = nodes(last);
      const replace = list.find(node => /^(replace|overwrite)$/i.test(node.text));
      if (replace) { tapNode(replace); await delay(700); continue; }
      const save = list.find(node => /^(save|save to)$/i.test(node.text) || /^save$/i.test(node.desc));
      if (save) { tapNode(save); await delay(900); continue; }
      const downloads = list.find(node => node.text === "Downloads" || node.desc === "Downloads");
      if (downloads) { tapNode(downloads); await delay(700); continue; }
    } else if (seen) return;
    await delay(400);
  }
  throw new Error(`Document save did not finish.\n${last.slice(0, 4000)}`);
}
async function openSavedFile(name) {
  const needle = name.replace(/\.json$|\.sbrd$/i, "");
  let last = "";
  for (let attempt = 0; attempt < 40; attempt++) {
    last = dumpUi();
    const list = nodes(last);
    const file = list.find(node => node.text === name)
      || list.find(node => node.text.startsWith(needle) && !node.text.includes("(1)"));
    if (file) {
      tapNode(file);
      await delay(900);
      if (!inPicker(dumpUi())) return;
      continue;
    }
    const folder = list.find(node => /^(recent|downloads)$/i.test(node.text) || /show roots/i.test(node.desc));
    if (folder && attempt % 4 === 0) tapNode(folder);
    await delay(500);
  }
  throw new Error(`Could not find ${name}.\n${last.slice(0, 4000)}`);
}
function newestDownload(prefix, suffix) {
  const listing = adb("shell", "ls", "-t", "/sdcard/Download");
  const name = listing.split("\n").map(line => line.trim()).find(line => line.startsWith(prefix) && line.endsWith(suffix));
  if (!name) throw new Error(`No ${prefix}*${suffix} in Downloads`);
  return name;
}
function activity() {
  const brief = adb("shell", "cmd", "package", "resolve-activity", "--brief", pkg).trim().split("\n").pop();
  if (!brief?.includes("/")) throw new Error(`No activity for ${pkg}: ${brief}`);
  return brief;
}
async function attach() {
  const list = await (await fetch("http://127.0.0.1:9222/json/list")).json();
  const page = list.find(target => target.type === "page" && target.webSocketDebuggerUrl);
  if (!page) throw new Error("No WebView page target");
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    ws.addEventListener("open", resolve, { once: true });
    ws.addEventListener("error", reject, { once: true });
  });
  let seq = 0;
  const pending = new Map();
  ws.addEventListener("message", event => {
    const message = JSON.parse(event.data);
    const waiter = pending.get(message.id);
    if (!waiter) return;
    pending.delete(message.id);
    if (message.error) waiter.reject(new Error(JSON.stringify(message.error)));
    else waiter.resolve(message.result);
  });
  function send(method, params = {}) {
    const id = ++seq;
    return new Promise((resolve, reject) => {
      pending.set(id, { resolve, reject });
      ws.send(JSON.stringify({ id, method, params }));
    });
  }
  await send("Runtime.enable");
  async function evaluate(expression) {
    const result = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (result.exceptionDetails) {
      throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text || "Page evaluation failed");
    }
    return result.result?.value;
  }
  return { ws, evaluate };
}
async function connect() {
  adb("shell", "am", "start", "-n", activity());
  let last = "";
  for (let attempt = 0; attempt < 40; attempt++) {
    let pid = "";
    try { pid = adb("shell", "pidof", pkg).trim().split(/\s+/)[0]; } catch { pid = ""; }
    if (pid) {
      try { adb("forward", "--remove", "tcp:9222"); } catch { /* none yet */ }
      try {
        adb("forward", "tcp:9222", `localabstract:webview_devtools_remote_${pid}`);
        return await attach();
      } catch (error) { last = error.message; }
    }
    await delay(500);
  }
  throw new Error(`WebView devtools did not open for ${pkg}: ${last}`);
}
async function relaunch(session) {
  session.ws.close();
  adb("shell", "am", "force-stop", pkg);
  await delay(800);
  return connect();
}

const pageJs = `
  window.confirm = () => true;
  const visible = node => node && !node.closest("[hidden]") && node.getClientRects().length;
  const control = (role, name) => [...document.querySelectorAll("button, a, input, select, textarea, label")].find(node => {
    const text = (node.labels?.[0]?.textContent || node.textContent || node.getAttribute("aria-label") || "").replace(/\\s+/g, " ").trim();
    return visible(node) && text === name;
  });
  const group = name => [...document.querySelectorAll("fieldset")].find(node => visible(node) && node.querySelector("legend")?.textContent.trim() === name);
`;

let session = await connect();
async function run(body) {
  const expression = `(async () => { ${pageJs}\n${body}\n})()`;
  try { return await session.evaluate(expression); }
  catch (error) {
    if (!/closed|socket|disconnect|not open/i.test(String(error.message))) throw error;
    session = await attach();
    return session.evaluate(expression);
  }
}
async function until(description, body) {
  let last = "";
  for (let attempt = 0; attempt < 40; attempt++) {
    last = await run(body);
    if (last === true || (last && last.ok)) return last;
    await delay(400);
  }
  throw new Error(`${description} failed: ${last}`);
}

try {
  adb("shell", "sh", "-c", "rm -f /sdcard/Download/scribe-response-*.json /sdcard/Download/Harbor\\ Watch*.sbrd");
} catch { /* Downloads may not exist yet. */ }
const started = Date.now();
await run(`location.assign(new URL("custom-forms.html", location.href).href); return true;`);
await until("sample design", `return !!control("button", "Edit sample design");`);
await run(`control("button", "Edit sample design").click(); return true;`);
await until("title field", `return !!document.querySelector("#title");`);
await run(`
  const input = document.querySelector("#title");
  input.focus();
  input.value = "Harbor Watch";
  input.dispatchEvent(new Event("input", {bubbles:true}));
  if (input.value !== "Harbor Watch") throw new Error("Title did not stick");
  control("button", "Save to library").click();
  return true;
`);
await until("version A saved", `return [...document.querySelectorAll("button")].some(node => visible(node) && node.textContent.includes("Harbor Watch ·"));`);
const versionA = await run(`return [...document.querySelectorAll("button")].find(node => visible(node) && node.textContent.includes("Harbor Watch ·"))?.textContent.split("·")[1].trim();`);
if (!versionA) throw new Error("Version A hash was not shown");
console.log("version A", versionA);
await run(`[...document.querySelectorAll("button")].find(node => visible(node) && node.textContent.includes(${JSON.stringify(versionA)})).click(); return true;`);
await until("designer", `return !!control("button", "Add field");`);
await run(`control("button", "Add field").click(); return true;`);
await until("new field", `
  const field = group("Field 6");
  if (!field) return false;
  const key = [...field.querySelectorAll("label")].find(node => node.textContent.startsWith("Field key"))?.querySelector("input");
  const label = [...field.querySelectorAll("label")].find(node => node.textContent.startsWith("Field label"))?.querySelector("input");
  key.value = "dispatch"; label.value = "Dispatch log";
  key.dispatchEvent(new Event("input", {bubbles:true}));
  label.dispatchEvent(new Event("input", {bubbles:true}));
  return true;
`);
await run(`control("button", "Save to library").click(); return true;`);
await until("version B saved", `return [...document.querySelectorAll("button")].filter(node => visible(node) && node.textContent.includes("Harbor Watch ·")).length === 2;`);
await run(`
  const row = [...document.querySelectorAll("#library li")].find(node => node.textContent.includes(${JSON.stringify(versionA)}));
  [...row.querySelectorAll("button")].find(node => node.textContent === "Fill Harbor Watch").click();
  return true;
`);
await until("version A form", `return !!group("Exercise notes") && !group("Dispatch log");`);
await run(`
  const choose = (name, value) => { const field = group(name); const input = [...field.querySelectorAll("input, select, textarea")].find(node => (node.labels?.[0]?.textContent || "").includes(value) || node.value === value); if (input.type === "radio" || input.type === "checkbox") input.checked = true; else input.value = value; input.dispatchEvent(new Event("input", {bubbles:true})); input.dispatchEvent(new Event("change", {bubbles:true})); };
  choose("Ready to relay? (required)", "No");
  choose("Resources available", "Battery");
  choose("Resources available", "Spare antenna");
  group("Exercise sector (required)").querySelector("select").value = "south";
  group("Exercise sector (required)").querySelector("select").dispatchEvent(new Event("change", {bubbles:true}));
  const relay = group("Relay point").querySelector("select");
  relay.value = "#other"; relay.dispatchEvent(new Event("change", {bubbles:true}));
  const written = group("Relay point").querySelector("input");
  written.value = "Café 水"; written.dispatchEvent(new Event("input", {bubbles:true}));
  const notes = group("Exercise notes").querySelector("textarea");
  notes.value = ${JSON.stringify(notes)}; notes.dispatchEvent(new Event("input", {bubbles:true}));
  return true;
`);
await run(`control("button", "Save editable response").click(); return true;`);
await saveWithPicker();
await until("editable save", `return document.querySelector("#status")?.textContent.includes("Editable response saved");`);
console.log("saved editable response");

async function reopen(name) {
  session = await relaunch(session);
  await until("workspace ready", `const button = document.querySelector("[data-open-file]"); return !!(button && !button.disabled);`);
  await tapVisibleText("Open file");
  await openSavedFile(name);
  await until("reopened file", `return location.href.includes("open=device") && !!group("Exercise notes");`);
}
await reopen(`scribe-response-${versionA}.json`);
const restored = await run(`return {
  version: document.querySelector("#form-version").textContent,
  notes: group("Exercise notes").querySelector("textarea").value,
  battery: [...group("Resources available").querySelectorAll("label")].find(node => node.textContent.includes("Battery")).querySelector("input").checked,
  antenna: [...group("Resources available").querySelectorAll("label")].find(node => node.textContent.includes("Spare antenna")).querySelector("input").checked,
  sector: group("Exercise sector (required)").querySelector("select").value,
  written: group("Relay point").querySelector("input").value,
  dispatch: !!group("Dispatch log"),
};`);
if (!restored.version.includes(versionA)) throw new Error(`Wrong version ${restored.version}`);
if (restored.dispatch) throw new Error("Opened the other Harbor Watch version");
if (restored.notes !== notes || !restored.battery || !restored.antenna || restored.sector !== "south" || restored.written !== "Café 水") {
  throw new Error(`Restored answers did not match ${JSON.stringify(restored)}`);
}
console.log("reopened the saved version");

await run(`
  const notes = group("Exercise notes").querySelector("textarea");
  notes.value = ${JSON.stringify(edited)}; notes.dispatchEvent(new Event("input", {bubbles:true}));
  const battery = [...group("Resources available").querySelectorAll("label")].find(node => node.textContent.includes("Battery")).querySelector("input");
  battery.checked = false; battery.dispatchEvent(new Event("change", {bubbles:true}));
  control("button", "Save editable response").click();
  return true;
`);
await saveWithPicker();
await until("edited save", `return document.querySelector("#status")?.textContent.includes("Editable response saved");`);
const editedName = newestDownload("scribe-response-", ".json");
console.log("edited file", editedName);
await reopen(editedName);
const second = await run(`return {
  notes: group("Exercise notes").querySelector("textarea").value,
  battery: [...group("Resources available").querySelectorAll("label")].find(node => node.textContent.includes("Battery")).querySelector("input").checked,
  antenna: [...group("Resources available").querySelectorAll("label")].find(node => node.textContent.includes("Spare antenna")).querySelector("input").checked,
};`);
if (second.notes !== edited || second.battery || !second.antenna) throw new Error(`Edited answers did not round-trip ${JSON.stringify(second)}`);

await run(`control("button", "Review & send").click(); return true;`);
await until("document link", `return !!control("a", "View document");`);
await run(`control("a", "View document").click(); return true;`);
await until("drawing", `return !!document.querySelector("#viewport svg");`);
await run(`control("button", "Save .sbrd").click(); return true;`);
await saveWithPicker();
await until("drawing saved", `return document.querySelector("#file-save-result")?.textContent.startsWith("Saved ");`);
session = await relaunch(session);
await until("workspace again", `const button = document.querySelector("[data-open-file]"); return !!(button && !button.disabled);`);
await tapVisibleText("Open file");
await openSavedFile(newestDownload("Harbor Watch", ".sbrd"));
await until("opened drawing", `return !!document.querySelector("#viewport svg") && !document.querySelector("#answer-fields");`);
const transcriptReady = await run(`
  document.querySelector("#document-text summary")?.click();
  return document.querySelector("#document-text pre")?.textContent || "";
`);
if (!transcriptReady.includes("Edited fictional line") || !transcriptReady.includes("Still café")) {
  throw new Error(`Drawing text did not keep the answer: ${transcriptReady.slice(0, 300)}`);
}
console.log(`editable form round-trip passed in ${Math.round((Date.now() - started) / 1000)}s`);
session.ws.close();
