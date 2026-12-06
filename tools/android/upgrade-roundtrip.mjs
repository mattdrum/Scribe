// Install build A, save two fictional responses, install build B over it, and
// check both responses after a force-stop. Requires adb and a booted emulator.
import { execFileSync } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";

const pkg = "org.scribe.viewer";
const first = "First fictional copy\nCedar line";
const second = "Second fictional copy\nMaple line";
const apkA = process.env.APK_A;
const apkB = process.env.APK_B;
if (!apkA || !apkB) throw new Error("Set APK_A and APK_B");

function adb(...args) {
  return execFileSync("adb", args, { encoding: "utf8", maxBuffer: 8 * 1024 * 1024 });
}
function activity() {
  const brief = adb("shell", "cmd", "package", "resolve-activity", "--brief", pkg).trim().split("\n").pop();
  if (!brief?.includes("/")) throw new Error(`No activity for ${pkg}: ${brief}`);
  return brief;
}
async function connect() {
  adb("shell", "am", "start", "-n", activity());
  let last = "";
  for (let attempt = 0; attempt < 60; attempt++) {
    let pid = "";
    try { pid = adb("shell", "pidof", pkg).trim().split(/\s+/)[0]; } catch { pid = ""; }
    if (pid) {
      try { adb("forward", "--remove", "tcp:9222"); } catch { /* none yet */ }
      try {
        adb("forward", "tcp:9222", `localabstract:webview_devtools_remote_${pid}`);
        const list = await (await fetch("http://127.0.0.1:9222/json/list")).json();
        const page = list.find(target => target.type === "page" && target.webSocketDebuggerUrl);
        if (!page) throw new Error("No WebView page");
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
        const send = (method, params = {}) => new Promise((resolve, reject) => {
          const id = ++seq;
          pending.set(id, { resolve, reject });
          ws.send(JSON.stringify({ id, method, params }));
        });
        await send("Runtime.enable");
        const evaluate = async expression => {
          const result = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
          if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
          return result.result?.value;
        };
        return { ws, evaluate };
      } catch (error) { last = error.message; }
    }
    await delay(500);
  }
  throw new Error(`WebView devtools did not open: ${last}`);
}

const pageJs = `
  window.confirm = () => true;
  const visible = node => node && !node.closest("[hidden]") && node.getClientRects().length;
  const button = name => [...document.querySelectorAll("button")].find(node => visible(node) && node.textContent.trim() === name);
  const group = name => [...document.querySelectorAll("fieldset")].find(node => visible(node) && node.querySelector("legend")?.textContent.trim() === name);
`;
let session = await connect();
async function run(body) {
  return session.evaluate(`(async () => { ${pageJs}\n${body}\n})()`);
}
async function until(description, body) {
  let last = "";
  for (let attempt = 0; attempt < 50; attempt++) {
    last = await run(body);
    if (last === true) return;
    await delay(400);
  }
  throw new Error(`${description} failed: ${last}`);
}
async function fill(ready, sector, notes) {
  await run(`location.assign(new URL("custom-forms.html", location.href).href); return true;`);
  await until("sample", `return !!button("Fill sample survey");`);
  await run(`button("Fill sample survey").click(); return true;`);
  await until("form", `return !!group("Ready to relay? (required)");`);
  await run(`
    const choose = (name, value) => {
      const field = group(name);
      const input = [...field.querySelectorAll("input, select, textarea")].find(node => (node.labels?.[0]?.textContent || "").includes(value));
      if (!input) throw new Error("Missing " + name + " " + value);
      if (input.type === "radio" || input.type === "checkbox") input.checked = true;
      else input.value = value;
      input.dispatchEvent(new Event("input", {bubbles:true}));
      input.dispatchEvent(new Event("change", {bubbles:true}));
    };
    choose("Ready to relay? (required)", ${JSON.stringify(ready)});
    group("Exercise sector (required)").querySelector("select").value = ${JSON.stringify(sector)};
    group("Exercise sector (required)").querySelector("select").dispatchEvent(new Event("change", {bubbles:true}));
    const notes = group("Exercise notes").querySelector("textarea");
    notes.value = ${JSON.stringify(notes)};
    notes.dispatchEvent(new Event("input", {bubbles:true}));
    button("Save in SCRIBE").click();
    return true;
  `);
  await until("saved " + notes.split("\n")[0], `return (document.querySelector("#saved-responses")?.textContent || "").includes(${JSON.stringify(notes.split("\n")[0])});`);
}

console.log("install A");
try { adb("uninstall", pkg); } catch { /* not installed yet */ }
try { adb("install", "-r", apkA); } catch (error) {
  throw new Error(error.stdout?.toString() || error.stderr?.toString() || error.message);
}
session.ws.close();
session = await connect();
await fill("No", "south", first);
await run(`button("Forms home").click(); return true;`);
await fill("Yes", "north", second);
console.log("install B over A");
const installed = adb("install", "-r", apkB);
if (!installed.includes("Success")) throw new Error(installed);
session.ws.close();
adb("shell", "am", "force-stop", pkg);
await delay(800);
session = await connect();
await run(`location.assign(new URL("custom-forms.html?start=saved", location.href).href); return true;`);
await until("both responses", `
  const text = document.querySelector("#saved-responses")?.textContent || "";
  return text.includes("Cedar line") && text.includes("Maple line");
`);
async function openAnswer(snippet, ready, sector, notes) {
  await run(`
    const row = [...document.querySelectorAll("#saved-responses li")].find(node => node.textContent.includes(${JSON.stringify(snippet)}));
    [...row.querySelectorAll("button")].find(node => node.textContent.trim() === "Open response").click();
    return true;
  `);
  await until("opened " + snippet, `return !!group("Ready to relay? (required)");`);
  const got = await run(`return {
    ready: [...group("Ready to relay? (required)").querySelectorAll("label")].find(node => node.textContent.includes(${JSON.stringify(ready)}))?.querySelector("input").checked,
    sector: group("Exercise sector (required)").querySelector("select").value,
    notes: group("Exercise notes").querySelector("textarea").value,
  };`);
  if (!got.ready || got.sector !== sector || got.notes !== notes) throw new Error(JSON.stringify(got));
  await run(`button("Forms home").click(); return true;`);
  await run(`button("Saved responses").click(); return true;`);
  await until("list", `return !!document.querySelector("#saved-responses li");`);
}
await openAnswer("Cedar line", "No", "south", first);
await openAnswer("Maple line", "Yes", "north", second);
console.log("in-place upgrade kept both responses");
session.ws.close();
