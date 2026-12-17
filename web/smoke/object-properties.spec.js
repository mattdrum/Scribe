import { expect, test } from "@playwright/test";
import { pickTool, openAdvanced } from "./tool-helper.mjs";
import { readFileSync } from "node:fs";

const rows = (page, op) => page.locator("#tree .node-line").filter({
  has: page.locator(".op", { hasText: new RegExp(`^${op}$`) }),
});
const property = (page, name) => page.locator("#props").getByLabel(name, { exact: true });

async function set(page, key, value) {
  const input = property(page, key);
  if (await input.evaluate(el => el.tagName === "SELECT")) return input.selectOption(String(value));
  await input.fill(String(value));
  await input.press("Tab");
}

async function openDiagram(page) {
  await page.goto("/");
  await page.locator('#samples [data-id="diagram"]').click();
  await expect(rows(page, "RRECT")).toHaveCount(4);
  await page.locator("#mode").click();
  await openAdvanced(page);
}

test("edit a selected station box, change one text colour, export and reopen", async ({ page }) => {
  await openDiagram(page);
  const boxes = rows(page, "RRECT");
  await boxes.first().click();
  await page.getByRole("button", { name: "Edit properties" }).click();
  await set(page, "Shape width", 112);
  await expect(property(page, "Shape height")).toBeFocused();
  await set(page, "Corner radius", 4);
  await property(page, "Fill").selectOption({ label: "Yellow" });
  await boxes.nth(1).click();
  await expect(boxes.nth(1)).toHaveAttribute("aria-selected", "true");
  await expect(property(page, "Shape width")).toHaveValue("130");
  await expect(property(page, "Fill")).toHaveValue("24");

  const words = rows(page, "TEXT");
  await words.filter({ hasText: "SOUND" }).click();
  await set(page, "Text", "AUDIO");
  await set(page, "Text colour", 5);
  await set(page, "Text colour", 13);
  await expect(words.filter({ hasText: "AUDIO" }).first()).toHaveAttribute("aria-selected", "true");
  await words.filter({ hasText: "INTERFACE" }).click();
  await expect(property(page, "Text colour")).toHaveValue("27");
  await page.locator("#undo").click();
  await words.filter({ hasText: "AUDIO" }).first().click();
  await expect(property(page, "Text colour")).toHaveValue("5");
  await page.locator("#redo").click();
  const event = page.waitForEvent("download");
  await page.locator("#save").click();
  const bytes = readFileSync(await (await event).path());
  await page.locator("#file").setInputFiles({ name: "edited.sbrd", mimeType: "application/octet-stream", buffer: bytes });
  await page.getByRole("button", {name:"Edit",exact:true}).click();
  await boxes.first().click();
  await expect(property(page, "Shape width")).toHaveValue("112");
  await expect(property(page, "Corner radius")).toHaveValue("4");
  await expect(property(page, "Fill")).toHaveValue("7");
  await words.filter({ hasText: "AUDIO" }).first().click();
  await expect(property(page, "Text colour")).toHaveValue("13");
});

test("four shipped arrow references render in both directions and can be edited individually", async ({ page }) => {
  await openDiagram(page);
  const arrows = rows(page, "USE");
  await expect(arrows).toHaveCount(4);
  await expect(rows(page, "POLYGON")).toHaveCount(0);
  await expect(page.locator("#picture path[fill='#37474f']")).toHaveCount(4);
  const extents = await page.locator("#picture path[fill='#37474f']").evaluateAll(paths => paths.map(path => {
    const points = [...path.getAttribute("d").matchAll(/[ML](-?[\d.]+) (-?[\d.]+)/g)].map(m => [+m[1], +m[2]]);
    return { tip: points[3], tail: points[0] };
  }));
  expect(extents.map(p => Math.sign(p.tip[0] - p.tail[0]))).toEqual([1, 1, -1, -1]);
  await arrows.first().click();
  await expect(page.locator('#props select[aria-label="Symbol"]')).toHaveValue("133");
  await set(page, "Symbol size (%)", 87.5);
  await arrows.nth(1).click();
  await expect(property(page, "Symbol size (%)")).toHaveValue("100");
});

test("a new ellipse exposes dimensions and rejects invalid radii from either selection route", async ({ page }) => {
  await page.goto("/");
  await page.locator("#new").click();
  await pickTool(page, "ellipse");
  const view = page.locator("#view");
  await view.dragTo(view, { sourcePosition: { x: 65, y: 65 }, targetPosition: { x: 145, y: 120 } });
  const radius = property(page, "Horizontal radius");
  const old = await radius.inputValue();
  await set(page, "Horizontal radius", -2);
  expect(await radius.evaluate(input => input.validity.rangeUnderflow)).toBe(true);
  await openAdvanced(page);
  await rows(page, "ELLIPSE").click();
  await expect(radius).toHaveValue(old);
  await set(page, "Horizontal radius", 33);
  await rows(page, "PUSH").click();
  await expect(radius).toHaveValue("33");
});

test("the font menus preview distinct pinned glyphs for outline and Hershey faces", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  await pickTool(page, "text");
  const family = page.locator('#font-tool select[aria-label="Font family"]');
  await family.focus();
  const base = await page.evaluate(() => CSS.supports("appearance", "base-select"));
  const visible = page.locator("#font-tool .face-list");
  if (!base) await page.locator("#font-tool button").filter({ hasText: "Preview fonts" }).first().click();
  const faces = base ? family.locator("option svg") : visible.first().locator("svg");
  await expect(faces).toHaveCount(48);
  const glyphs = await faces.evaluateAll(nodes => nodes.map(el => el.querySelector("path")?.getAttribute("d")));
  expect(glyphs.every(Boolean)).toBe(true);
  expect(new Set(glyphs).size).toBeGreaterThan(10);
  if (!base) await page.keyboard.press("Escape");
  await family.selectOption("hershey");
  const stroke = page.locator('#font-tool select[aria-label="Hershey face"]');
  await stroke.focus();
  if (!base) await page.locator("#font-tool button").filter({ hasText: "Preview stroke fonts" }).last().click();
  await expect(base ? stroke.locator("option svg") : visible.last().locator("svg")).toHaveCount(20);
});
