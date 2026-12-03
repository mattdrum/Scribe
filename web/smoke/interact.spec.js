import { test, expect } from "@playwright/test";

async function blank(page) {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await expect(page.locator("#status")).toContainText("New drawing");
}

test("clicking a text object opens its specs", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Text" }).click();
  await page.locator("#label").fill("REFDES");
  await page.locator("#view").click({ position: { x: 120, y: 80 } });
  await page.locator("#tools button", { hasText: "Select" }).click();
  await page.locator("#view").click({ position: { x: 120, y: 80 } });
  await expect(page.locator("#popover")).toContainText("REFDES");
  await expect(page.locator("#verify")).toBeHidden();
  await expect(page.locator("#picture svg")).toBeVisible();
});

test("screen-only moves do not change the exported file", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Text" }).click();
  await page.locator("#label").fill("PIN");
  await page.locator("#view").click({ position: { x: 100, y: 90 } });
  const before = await page.locator("#bytes").innerText();
  await page.locator("#viewonly").check();
  await page.locator("#tools button", { hasText: "Select" }).click();
  await page.locator("#view").dragTo(page.locator("#view"), {
    sourcePosition: { x: 100, y: 90 },
    targetPosition: { x: 180, y: 140 },
  });
  await expect(page.locator("#status")).toContainText(/screen/i);
  await expect(page.locator("#bytes")).toHaveText(before);
});

test("a chart shows its data and the clock can pause", async ({ page }) => {
  await blank(page);
  await page.locator("#tools button", { hasText: "Chart" }).click();
  await page.locator("#view").click({ position: { x: 160, y: 120 } });
  await page.locator("#tools button", { hasText: "Select" }).click();
  await page.locator("#view").click({ position: { x: 160, y: 120 } });
  await expect(page.locator("#popover")).toContainText("data");
  await expect(page.locator("#play")).toBeVisible();
  await expect(page.locator("#scrub")).toBeVisible();
});

test("a map wheel zoom leaves the verification chip in the page", async ({ page }) => {
  await page.goto("/");
  await page.locator('#samples button[data-id="ham"]').click();
  await expect(page.locator("#bytes")).toContainText("458 bytes");
  const view = page.locator("#view");
  const box = await view.boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + 80);
  await page.mouse.wheel(0, -200);
  await expect(page.locator("#picture svg")).toBeVisible();
  await expect(page.locator("#verify")).toBeAttached();
});
