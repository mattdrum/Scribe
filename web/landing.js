import { creditsOf, formatBytes, loadCore, paint, showCredit } from "./core.js";

const $ = (id) => document.getElementById(id);

async function main() {
  const [catalog, size] = await Promise.all([
    fetch("samples/catalog.json").then((r) => r.json()),
    fetch("size.json").then((r) => r.json()).catch(() => null),
  ]);
  const api = await loadCore();
  if (size && size.gzip) {
    $("engine").textContent = `Preview engine ${formatBytes(size.raw)} (${formatBytes(size.gzip)} gzip).`;
  } else {
    $("engine").textContent = "Preview engine loaded.";
  }
  const landing = catalog.filter((item) => item.landing);
  const hero = landing[0];
  const rest = landing.slice(1);
  if (hero) await show(api, hero, $("hero"), $("hero-title"), $("hero-bytes"), $("hero-credit"));
  const host = $("more");
  for (const item of rest) {
    const fig = document.createElement("figure");
    fig.className = "paper";
    const canvas = document.createElement("canvas");
    canvas.width = 320;
    canvas.height = 200;
    canvas.setAttribute("aria-label", item.title);
    const cap = document.createElement("figcaption");
    cap.className = "caption";
    const name = document.createElement("span");
    const bytes = document.createElement("b");
    const credit = document.createElement("p");
    credit.className = "credit";
    credit.hidden = true;
    name.textContent = item.title;
    bytes.textContent = "…";
    cap.append(name, bytes);
    fig.append(canvas, cap, credit);
    host.append(fig);
    await show(api, item, canvas, name, bytes, credit);
  }
}

async function show(api, item, canvas, title, bytesEl, creditEl) {
  title.textContent = item.title;
  const res = await fetch(item.file);
  if (!res.ok) {
    bytesEl.textContent = "missing";
    return;
  }
  const buf = new Uint8Array(await res.arrayBuffer());
  bytesEl.textContent = formatBytes(buf.length);
  try {
    const frame = api.render(buf);
    paint(canvas, frame);
    showCredit(creditEl, creditsOf(frame));
  } catch (err) {
    bytesEl.textContent = String(err);
  }
}

main().catch((err) => {
  $("engine").textContent = "The preview engine did not load. " + err;
});
