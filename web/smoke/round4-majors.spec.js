import { pickLook } from "./picker-helper.mjs";
import { test, expect } from "@playwright/test";

test.use({ serviceWorkers: "block" });

test("editing the Label of a bare text object keeps the new text (#174)", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator('#samples [data-id="diagram"]').click();
  await page.locator("#mode").click();
  await page.locator("#layers").getByText("Text: DIPOLE", { exact: true }).click();
  await page.locator("#label").fill("K2XYZ");
  await page.locator("#label").press("Enter");
  await expect(page.locator("#layers")).toContainText("Text: K2XYZ");
});

test("Card details has a paper colour control (#175)", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await page.locator("#menubar .mb-menu > summary", { hasText: /^File$/ }).click();
  await page.getByRole("button", { name: "Card details and export…" }).click();
  const paper = page.locator("#paper-colour");
  await expect(paper).toBeEnabled();
  await expect(paper).toHaveValue("0");
  const picture = page.locator("#picture svg.recv");
  const before = await picture.innerHTML();
  await paper.selectOption({ label: "Black" });
  await expect(page.locator("#status")).toContainText("Paper colour changed");
  await expect.poll(() => picture.innerHTML()).not.toBe(before);
  await expect(paper).toHaveValue("1");
});

test("a blank contact field shows a short message, not a raw error (#187)", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
    await page.locator("#new").click();
    await page.locator(".lib-tabs [data-lib-jump=templates]").click();
    await pickLook(page, { template: 3 });
    await page.getByRole("button", { name: "Add contact" }).click();
    const row = page.locator("#qso-form fieldset").first();
    await row.getByLabel("Callsign").fill("W1AW");
    await expect(page.locator("#qso-form p[role=status]")).toHaveText(/^Check the contact's .+\.$/);
    await expect(page.locator("#qso-form p[role=status]")).not.toContainText("invalid");
});

test("double-clicking a placed Text object edits its text in place (#174)", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  const box = await page.locator("#view").boundingBox();
  const at = [box.x + box.width * 0.4, box.y + box.height * 0.4];
  await page.locator("#view").hover();
  await page.keyboard.press("t");
  await page.mouse.click(at[0], at[1]);
  await page.keyboard.press("Escape");
  await page.mouse.dblclick(at[0], at[1]);
  const editor = page.locator("#text-editor");
  await expect(editor).toBeFocused();
  await editor.fill("K2XYZ");
  await editor.press("Enter");
  await expect(page.locator("#layers")).toContainText("Text: K2XYZ");
  await expect(page.locator("#tree")).toContainText("TEXTK2XYZ");
});

test("New drawing and template open return to Select and drop an unfinished polyline (#178 #200 #201)", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  const box = await page.locator("#view").boundingBox();
  const tool = () => page.locator('#tools [data-tool][aria-pressed="true"]').first().getAttribute("data-tool");
  await page.locator("#new").click();
  await page.locator("#view").hover();
  await page.keyboard.press("p");
  await page.mouse.click(box.x + 100, box.y + 100);
  await page.locator("#new").click();
  await expect.poll(tool).toBe("select");
  await page.keyboard.press("p");
  await page.mouse.click(box.x + 300, box.y + 200);
  await page.mouse.click(box.x + 400, box.y + 260);
  await page.keyboard.press("Enter");
  await expect(page.locator("#tree")).toContainText("POLYLINE2 pts");
  await page.keyboard.press("p");
  await page.locator(".lib-tabs [data-lib-jump=templates]").click();
  await pickLook(page, { template: 1 });
  await page.locator("#replace-discard").click();
  await expect.poll(tool).toBe("select");
});

test("an invalid Signal report sent on the starter form shows a friendly message (#187)", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await page.locator(".lib-tabs [data-lib-jump=templates]").click();
  await pickLook(page, { template: 3 });
  await page.getByLabel("Signal report sent").fill("abc");
  await expect(page.locator("#qso-form p[role=status]")).toHaveText("Check the contact's Signal report sent.");
});

test("File → Card details and export shows Paper colour on a narrow screen (#175)", async ({ page }) => {
  await page.setViewportSize({ width: 800, height: 900 });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
  await page.locator("#new").click();
  await page.locator("#menubar .mb-menu > summary", { hasText: /^File$/ }).click();
  await page.getByRole("button", { name: "Card details and export…" }).click();
  await expect(page.locator("#paper-colour")).toBeVisible();
});
