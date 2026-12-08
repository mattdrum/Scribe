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
  const before = await page.locator("#bytes").textContent();
  await paper.selectOption({ label: "Black" });
  await expect(page.locator("#status")).toContainText("Paper colour changed");
  await expect(page.locator("#bytes")).not.toHaveText(before);
  await expect(paper).toHaveValue("1");
});

test("a blank contact field shows a short message, not a raw error (#187)", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#bytes")).toContainText("bytes", { timeout: 20000 });
    await page.locator("#new").click();
    await page.locator(".lib-tabs [data-lib-jump=templates]").click();
    await page.getByLabel("Card design").selectOption("3");
    await page.getByRole("button", { name: "Add contact" }).click();
    const row = page.locator("fieldset").first();
    await row.getByLabel("Callsign").fill("W1AW");
    await expect(page.locator("#qso-form p[role=status]")).toHaveText(/^Check the contact's .+\.$/);
    await expect(page.locator("#qso-form p[role=status]")).not.toContainText("invalid");
});
