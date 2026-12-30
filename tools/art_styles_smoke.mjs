// Run after node web/build.mjs and npm ci in web/.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { join, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import * as core from "../web/dist/pkg/scribe_preview.js";

const root = fileURLToPath(new URL("../", import.meta.url));
const { chromium, expect } = createRequire(join(root, "web/package.json"))("@playwright/test");
const dist = join(root, "web/dist");
const output = process.env.ART_RENDER_DIR || "/workspace/scribe-integ/renders";
mkdirSync(output, {recursive: true});
core.initSync({module: readFileSync(join(dist, "pkg/scribe_preview_bg.wasm"))});
const browser = await chromium.launch({args: ["--no-sandbox", "--disable-dev-shm-usage"]});
try {
  const page = await browser.newPage({serviceWorkers: "block", viewport: {width: 1440, height: 960}});
  // Serve the built site in-process, without reserving a port.
  await page.route("**/*", route => {
    const url = new URL(route.request().url());
    const path = resolve(dist, "." + (url.pathname === "/" ? "/index.html" : url.pathname));
    if (url.origin !== "http://localhost" || !path.startsWith(dist + sep)) return route.abort();
    return route.fulfill({path});
  });
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", "{}");
    window.addEventListener("scribe:save", event => {
      event.preventDefault();
      window.savedCard = Array.from(event.detail.bytes);
    });
  });
  await page.goto("http://localhost/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new-card").click();
  const picker = page.locator(".template-picker");
  const click = name => picker.getByRole("button", {name, exact: true}).click();
  await click("CQ");
  await expect(picker.locator("[data-art]")).toHaveCount(40);
  await click("Field Day");
  const colors = picker.getByRole("group", {name: "Color Theme"});
  await expect(colors.getByRole("button")).toHaveText(["June Field Noon", "Field Day Night"]);
  await click("Field Day Night");
  await expect(colors.locator('[data-art-variant="1"]')).toHaveAttribute("aria-pressed", "true");
  await click("June Field Noon");
  const animated = picker.getByLabel("Animate");
  await expect(animated).not.toBeChecked();
  await animated.check();
  const image = picker.locator(".picker-preview image");
  const before = await image.getAttribute("href");
  await expect.poll(() => image.getAttribute("href")).not.toBe(before);
  await click("Portrait");
  await expect(animated).toBeHidden();
  const tile = picker.locator('[data-art][aria-pressed="true"]');
  await tile.evaluate(el => el.scrollIntoView({block: "center"}));
  await expect(tile.locator("image")).toHaveAttribute("href", /^data:image/);
  await page.screenshot({path: join(output, "picker-field-day-portrait.png")});
  await picker.locator("[data-art]").first().scrollIntoViewIfNeeded();
  await expect(picker.locator("[data-art] image").first()).toHaveAttribute("href", /^data:image/);
  await page.screenshot({path: join(output, "picker-art-styles.png")});
  await click("Use this");
  const field = name => page.locator('#qso-form [data-slot="' + name + '"]');
  const slots = {call: "K2XYZ", grid: "FN31PR", freq: "14.250", mode: "SSB"};
  for (const [name, value] of Object.entries(slots)) await field(name).fill(value);
  await expect(page.locator("#template-cost")).toContainText("By reference 46 bytes");
  await page.screenshot({path: join(output, "picker-filled-preview.png")});
  await page.locator("#save").click();
  await page.waitForFunction(() => window.savedCard);
  const bytes = Buffer.from(await page.evaluate(() => window.savedCard));
  const file = join(output, "field-day-cq-P.sbrd");
  writeFileSync(file, bytes);
  const doc = JSON.parse(core.decode_json(bytes));
  // Grammar-2 file: the canvas rides in the stream header instead of an H chunk.
  assert.deepEqual(doc.chunks.map(c => c.type), ["x"]);
  const [ref] = doc.chunks;
  assert.deepEqual([doc.canvas.w, doc.canvas.h, ref.ext_id], [408, 640, 67]);
  const spec = JSON.parse(core.starter_read(ref.data.$hex));
  assert.deepEqual([spec.lib_version, spec.template, spec.style, spec.switches], [2, 40, 73, undefined]);
  assert.deepEqual(spec.slots, {...slots, grid: "FN31pr"});
  const payload = ref.data.$hex.length / 2;
  assert.equal(ref.data.$hex, "580228490406054b3258595a10c999ed0220012ca4d908");
  assert.deepEqual([bytes.length, payload], [46, 23]);
  console.log(`On air: ${bytes.length} file bytes, ${payload} ext 67 payload bytes`);

  // Reopen the exported file before checking both the receiver and the edit handoff.
  await page.reload();
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#file").setInputFiles(file);
  await expect(field("call")).toHaveValue(slots.call);
  const picture = page.locator("#picture svg.recv");
  await expect(picture).toBeVisible();
  assert.ok(await picture.locator("path").count() > 100);
  await picture.screenshot({path: join(output, "picker-received-full-style.png")});

  // The browser WASM always embeds the art, so use the Python receiver's Lite path.
  execFileSync("python3", ["-c", `
import sys
from pathlib import Path
from scribe import art_styles, format as F, tplref
from scribe.render import render_png
doc = F.decode(Path(sys.argv[1]).read_bytes())
ref = next(c for c in doc if c.type == "x" and c.ext_id == 67)
art_styles.LIBRARY = Path(sys.argv[1]) / "missing"
assert tplref.get_pack().resolve(tplref.decode(ref.data))[0] == 6
render_png(doc, scale=1).write_to_png(sys.argv[2])
`, file, join(output, "picker-received-fallback.png")],
  {cwd: root, stdio: "inherit", env: {...process.env, PYTHONPATH: "scribe"}});
} finally {
  await browser.close();
}
