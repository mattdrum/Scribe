import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const file = (name) => fileURLToPath(new URL(name, import.meta.url));
const picture = (page) => page.locator("#picture svg.recv");
async function ready(page) {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("497 bytes");
}

test("place a real component and reuse a logo on a personalized card", async ({
  page,
}, info) => {
  await ready(page);
  await page
    .getByLabel("Template", { exact: true })
    .selectOption({ label: "Business card" });
  await page.getByLabel("Name", { exact: true }).fill("Field Station");
  await page.getByRole("button", { name: "Open template in editor" }).click();
  await expect(page.locator("#tree")).toContainText("Field Station");
  await page.locator("#snap").uncheck();
  await picture(page).screenshot({
    path: info.outputPath("business-card.png"),
  });
  await page.locator("#symbol-search").fill("2N3904");
  await page.getByRole("button", { name: "2N3904", exact: true }).click();
  await picture(page).click({ position: { x: 100, y: 70 } });
  await expect(page.locator("#tree")).toContainText("SCHEM");
  await expect(page.locator("#popover")).toContainText(/npn|3904/i);
  await page.locator("#symbol-search").fill("logos");
  await page
    .locator("#libraries")
    .screenshot({ path: info.outputPath("logos.png") });
  await page.getByRole("button", { name: "KiCad", exact: true }).click();
  await picture(page).click({ position: { x: 120, y: 120 } });
  await picture(page).click({ position: { x: 220, y: 120 } });
  await expect(page.locator("#tree")).not.toContainText("SYMDEF");
  await expect(page.locator("#tree")).not.toContainText("IMAGE");
  await expect(page.locator("#tree")).toContainText("REQLIB");
  await expect(page.locator("#tree .node-line").filter({hasText:/USE.*#644/})).toHaveCount(2);
  await expect(page.locator("#inventory")).toContainText("KiCad");
});

test("repeat clicks cycle the stack and a drag moves the selected layer", async ({
  page,
}) => {
  await ready(page);
  await page.locator("#new").click();
  await page.locator('[data-tool="rect"]').click();
  const svg = picture(page);
  for (let i = 0; i < 2; i++)
    await svg.dragTo(svg, {
      sourcePosition: { x: 85, y: 90 },
      targetPosition: { x: 225, y: 200 },
    });
  await page.locator('[data-tool="select"]').click();
  await svg.click({ position: { x: 145, y: 130 } });
  const selected = page.locator('#tree [aria-selected="true"]');
  const top = await selected.getAttribute("data-id");
  await svg.click({ position: { x: 145, y: 130 } });
  const lower = await selected.getAttribute("data-id");
  expect(lower).not.toBe(top);
  const position = page.locator("#props label").filter({hasText:/^X$/}).locator("xpath=following-sibling::input[1]");
  const before = await position.inputValue();
  await svg.dragTo(svg, {
    sourcePosition: { x: 145, y: 130 },
    targetPosition: { x: 165, y: 130 },
  });
  await expect(selected).toHaveAttribute("data-id", lower);
  expect(
    await position.inputValue(),
  ).not.toBe(before);
});

test("map tries the online tile again and displays its cached copy on failure", async ({
  page,
}) => {
  await ready(page);
  const fixture = file("../../conformance/valid/diagram.png");
  let offline = false,
    attempts = 0;
  await page.route("https://basemap.nationalmap.gov/**", (r) => {
    attempts++;
    return offline
      ? r.abort()
      : r.fulfill({ contentType: "image/png", path: fixture });
  });
  const show = () => page.locator('#samples [data-id="map_repeater"]').click();
  await show();
  await expect(
    page.locator('#picture image[href^="data:image/"]').first(),
  ).toBeVisible();
  const online = attempts;
  await page.locator('#samples [data-id="diagram"]').click();
  offline = true;
  await show();
  await expect(
    page.locator('#picture image[href^="data:image/"]').first(),
  ).toBeVisible();
  expect(attempts).toBeGreaterThan(online);
});

test("tampered remote land is refused and the verified local copy draws", async ({
  page,
}) => {
  await ready(page);
  await page.route("https://raw.githubusercontent.com/**/ne_basemap.neb", (r) =>
    r.fulfill({ body: "changed" }),
  );
  await page.locator('#samples [data-id="ham"]').click();
  await expect(page.locator("#status")).toContainText(
    "Using the local Natural Earth map",
  );
  await expect(page.locator("#picture svg.recv > path").first()).toBeVisible();
});

test("Listen decodes a native FM bulletin from a microphone stream and stops its track", async ({
  page,
}) => {
  await ready(page);
  const recording = readFileSync(file("./fixtures/bulletin.wav")).toString(
    "base64",
  );
  await page.evaluate(async (base64) => {
    const context = new AudioContext();
    const output = context.createMediaStreamDestination();
    const signal = context.createBufferSource();
    signal.buffer = await context.decodeAudioData(
      Uint8Array.from(atob(base64), (c) => c.charCodeAt(0)).buffer,
    );
    signal.connect(output);
    navigator.mediaDevices.getUserMedia = async () => output.stream;
    window.transmitFixture = async () => {
      await context.resume();
      signal.start();
    };
    window.rxTrack = output.stream.getAudioTracks()[0];
  }, recording);
  await page.locator("#listen").click();
  await expect(page.locator("#rx-status")).toContainText(
    "Listening for SCRIBE",
  );
  await page.evaluate(() => window.transmitFixture());
  await expect(page.locator("#rx-status")).toContainText(
    "Received a bulletin from TEST",
    { timeout: 15000 },
  );
  await expect(page.locator("#name")).toHaveText("QSL card");
  await page.locator("#rx-open").click();
  await expect(page.locator("#tree")).toContainText("73");
  await expect(page.locator("#bytes")).toHaveText("28 bytes");
  await page.locator("#listen").click();
  expect(await page.evaluate(() => window.rxTrack.readyState)).toBe("ended");
});

test("moving one divider component preserves the other component's grid position", async ({
  page,
}) => {
  await ready(page);
  await page.locator('#samples [data-id="voltage-divider"]').click();
  await expect(page.locator("#name")).toHaveText("Voltage divider");
  await expect(picture(page)).toBeVisible();
  const svg = picture(page);
  const bounds = await svg.boundingBox();
  const at = (x, y) => ({
    x: (x * bounds.width) / 640,
    y: (y * bounds.height) / 390,
  });
  await svg.click({ position: at(176, 195) });
  await expect(page.locator("#props")).toContainText("R1");
  await svg.dragTo(svg, {
    sourcePosition: at(176, 195),
    targetPosition: at(192, 195),
  });
  await expect(page.getByLabel("Grid X")).toHaveValue("14");
  await svg.click({ position: at(400, 195) });
  await expect(page.locator("#props")).toContainText("R2");
  await expect(page.getByLabel("Grid X")).toHaveValue("40");
});
