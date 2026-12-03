import { test, expect } from "@playwright/test";
import { writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

async function blank(page) {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
}

async function drag(page, x1, y1, x2, y2) {
  await page.locator("#view").dragTo(page.locator("#view"), {
    sourcePosition: { x: x1, y: y1 },
    targetPosition: { x: x2, y: y2 },
  });
}

async function placed(page, opcode) {
  await expect(page.locator("#status")).toContainText("Edited");
  await expect(page.locator("#tree")).toContainText(opcode);
  const svg = await page.locator("#picture").innerHTML();
  expect(svg.length).toBeGreaterThan(200);
  expect(svg).toMatch(/<(path|text|image|polygon|polyline)\b/);
}

test("line", async ({ page }) => {
  await blank(page);
  await page.locator('#tools button[data-tool="line"]').click();
  await drag(page, 40, 40, 180, 90);
  await placed(page, "LINE");
});

test("polyline", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Polyline" }).click();
  await page.locator("#view").click({ position: { x: 40, y: 40 } });
  await page.locator("#view").click({ position: { x: 120, y: 50 } });
  await page.locator("#view").click({ position: { x: 90, y: 120 } });
  await page.keyboard.press("Enter");
  await placed(page, "POLYLINE");
});

test("rect", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Rect" }).click();
  await drag(page, 50, 40, 200, 140);
  await placed(page, "RECT");
});

test("ellipse", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Ellipse" }).click();
  await drag(page, 60, 50, 200, 150);
  await placed(page, "ELLIPSE");
});

test("arc", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Arc" }).click();
  await page.locator("#view").click({ position: { x: 120, y: 100 } });
  await page.locator("#view").click({ position: { x: 180, y: 100 } });
  await page.locator("#view").click({ position: { x: 120, y: 40 } });
  await placed(page, "ARC");
});

test("text", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Text" }).click();
  await page.locator("#label").fill("HELLO");
  await page.locator("#view").click({ position: { x: 80, y: 70 } });
  await placed(page, "HELLO");
});

test("arrow", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Arrow" }).click();
  await drag(page, 40, 80, 200, 80);
  await placed(page, "LINE");
});

test("icon", async ({ page }) => {
  await blank(page);
  await page.locator("#symbol-search").fill("tower");
  await page.locator('[data-folder^="Drawing symbols/"]').getByRole("button", { name: "tower", exact: true }).click();
  await page.locator("#view").click({ position: { x: 140, y: 100 } });
  await placed(page, "USE");
  await expect(page.locator("#inventory")).toContainText("tower");
});

test("pin", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Pin" }).click();
  await page.locator("#label").fill("camp");
  await page.locator("#view").click({ position: { x: 160, y: 120 } });
  await placed(page, "GEOMARK");
});

test("path", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Path" }).click();
  await page.locator("#view").click({ position: { x: 80, y: 80 } });
  await page.locator("#view").click({ position: { x: 180, y: 140 } });
  await page.keyboard.press("Enter");
  await placed(page, "GEOPATH");
});

test("chart", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Chart" }).click();
  await page.locator("#view").click({ position: { x: 160, y: 110 } });
  await placed(page, "CHART");
});

test("qr", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "QR" }).click();
  await page.locator("#label").fill("K4MBD");
  await page.locator("#view").click({ position: { x: 120, y: 90 } });
  await placed(page, "QR");
});

test("image", async ({ page }) => {
  const path = join(tmpdir(), "dot.png");
  writeFileSync(path, Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==", "base64"));
  await blank(page);
  await page.locator("#bitmap-import summary").click();
  await page.locator("#image-file").setInputFiles(path);
  await page.locator("#place-bitmap").click();
  await page.locator("#view").click({ position: { x: 100, y: 80 } });
  await placed(page, "IMAGE");
});

test("dim", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Dim" }).click();
  await drag(page, 40, 60, 180, 60);
  await placed(page, "XOP");
});

test("select, resize and library symbol stay in the tree", async ({ page }) => {
  await blank(page);
  await page.locator("#symbol-search").fill("resistor");
  await page.locator('[data-folder^="Drawing symbols/"]').getByRole("button", { name: "resistor", exact: true }).click();
  await page.locator("#view").click({ position: { x: 160, y: 120 } });
  await expect(page.locator("#tree")).toContainText("USE");
  await page.locator("#tools button", { hasText: "Select" }).click();
  await page.locator("#view").click({ position: { x: 160, y: 120 } });
  await expect(page.locator("#props")).toContainText("Symbol scale");
  const scale = page.locator("#props input[type='number']").last();
  await scale.fill("32");
  await scale.dispatchEvent("change");
  await expect(page.locator("#tree")).toContainText("×32");
});
