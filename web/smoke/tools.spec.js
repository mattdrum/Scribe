import { test, expect } from "@playwright/test";
import { pickTool, openLibBranch } from "./tool-helper.mjs";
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
  await pickTool(page, "line");
  await drag(page, 40, 40, 180, 90);
  await placed(page, "LINE");
});

test("polyline", async ({ page }) => {
  await blank(page);
  await pickTool(page, "polyline");
  await page.locator("#view").click({ position: { x: 40, y: 40 } });
  await page.locator("#view").click({ position: { x: 120, y: 50 } });
  await page.locator("#view").click({ position: { x: 90, y: 120 } });
  await page.keyboard.press("Enter");
  await placed(page, "POLYLINE");
});

test("rect", async ({ page }) => {
  await blank(page);
  await pickTool(page, "rect");
  await drag(page, 50, 40, 200, 140);
  await placed(page, "RECT");
});

test("ellipse", async ({ page }) => {
  await blank(page);
  await pickTool(page, "ellipse");
  await drag(page, 60, 50, 200, 150);
  await placed(page, "ELLIPSE");
});

test("arc", async ({ page }) => {
  await blank(page);
  await pickTool(page, "arc");
  await page.locator("#view").click({ position: { x: 120, y: 100 } });
  await page.locator("#view").click({ position: { x: 180, y: 100 } });
  await page.locator("#view").click({ position: { x: 120, y: 40 } });
  await placed(page, "ARC");
});

test("text", async ({ page }) => {
  await blank(page);
  await pickTool(page, "text");
  await page.locator("#label").fill("HELLO");
  await page.locator("#view").click({ position: { x: 80, y: 70 } });
  await placed(page, "HELLO");
});

test("arrow", async ({ page }) => {
  await blank(page);
  await pickTool(page, "arrow");
  await drag(page, 40, 80, 200, 80);
  await placed(page, "LINE");
});

test("icon", async ({ page }) => {
  await blank(page);
  await page.locator("#libraries button", { hasText: "tower" }).click();
  await page.locator("#view").click({ position: { x: 140, y: 100 } });
  await placed(page, "USE");
  await expect(page.locator("#inventory")).toContainText("tower");
});

test("pin", async ({ page }) => {
  await blank(page);
  await pickTool(page, "pin");
  await page.locator("#label").fill("camp");
  await page.locator("#view").click({ position: { x: 160, y: 120 } });
  await placed(page, "GEOMARK");
});

test("path", async ({ page }) => {
  await blank(page);
  await pickTool(page, "path");
  await page.locator("#view").click({ position: { x: 80, y: 80 } });
  await page.locator("#view").click({ position: { x: 180, y: 140 } });
  await page.keyboard.press("Enter");
  await placed(page, "GEOPATH");
});

test("chart", async ({ page }) => {
  await blank(page);
  await pickTool(page, "chart");
  await page.locator("#view").click({ position: { x: 160, y: 110 } });
  await placed(page, "CHART");
});

test("empty QR label uses K2XYZ", async ({ page }) => {
  await blank(page);
  await pickTool(page, "qr");
  await page.locator("#label").fill("");
  await page.locator("#view").click({ position: { x: 120, y: 90 } });
  await placed(page, "QR");
  await expect(page.locator("#tree")).toContainText("K2XYZ");
});

test("image", async ({ page }) => {
  const path = join(tmpdir(), "dot.png");
  writeFileSync(path, Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==", "base64"));
  await blank(page);
  await page.locator("#image-file").setInputFiles(path);
  await pickTool(page, "image");
  await page.locator("#view").click({ position: { x: 100, y: 80 } });
  await placed(page, "IMAGE");
});

test("dim", async ({ page }) => {
  await blank(page);
  await pickTool(page, "dim");
  await drag(page, 40, 60, 180, 60);
  await placed(page, "TEXT");
  await expect(page.locator("#tree")).toContainText("LINE");
  await expect(page.locator("#tree")).not.toContainText("XOP");
  await expect(page.locator("#verify")).not.toContainText("DIMS_NO_CONTEXT");
  await expect(page.locator("#picture")).not.toContainText("DIMS_NO_CONTEXT");
  await expect(page.locator("#status")).not.toContainText("DIMS_NO_CONTEXT");
});

test("select, resize and library symbol stay in the tree", async ({ page }) => {
  await blank(page);
  await openLibBranch(page, "Circuit symbols");
  await openLibBranch(page, "Passives");
  await page.locator("#libraries button", { hasText: "resistor" }).click();
  await page.locator("#view").click({ position: { x: 160, y: 120 } });
  await expect(page.locator("#tree")).toContainText("USE");
  await pickTool(page, "select");
  await page.locator("#view").click({ position: { x: 160, y: 120 } });
  await expect(page.locator("#props")).toContainText("Symbol size");
  const scale = page.getByLabel("Symbol size (%)",{exact:true});
  await scale.fill("200");
  await scale.dispatchEvent("change");
  await expect(page.locator("#tree")).toContainText("×32");
});
