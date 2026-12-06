import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";

// Packaged schematic documents without a palette use the Modern theme ink role.
const modernInk = "#1b2733";
const fixtures = JSON.parse(readFileSync(new URL(
  "../../conformance/app-completeness/spice.json", import.meta.url,
), "utf8"));
test.use({ serviceWorkers: "block" });

test("packaged SPICE downloads preserve decoded nets and disable unsupported topology", async ({ page }) => {
  await page.goto("http://127.0.0.1:4187/");
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  const control = page.getByRole("button", { name: "SPICE", exact: true });
  await expect(control).toBeHidden();
  await expect(page.locator("#spice")).toBeDisabled();
  for (const fixture of fixtures) {
    await page.locator("#file").setInputFiles({
      name: fixture.name + ".sbrd", mimeType: "application/vnd.scribe",
      buffer: Buffer.from(fixture.hex, "hex"),
    });
    await expect(page.locator("#meta")).toContainText(fixture.name + ".sbrd");
    await expect(page.locator("#viewport svg")).toBeVisible();
    for (const d of fixture.rendered_paths || []) {
      await expect(page.locator(`#viewport svg path[d="${d}"]`).first()).toHaveAttribute("stroke", modernInk);
    }
    if (!fixture.rows) {
      await expect(control).toBeDisabled();
      if (fixture.rendered_paths) {
        // The download handler itself must also fail closed, not just the control.
        const attempted = await control.evaluate(button => {
          const click = HTMLAnchorElement.prototype.click;
          let attempts = 0;
          HTMLAnchorElement.prototype.click = function () { attempts++; };
          try {
            button.onclick();
            return attempts;
          } finally {
            HTMLAnchorElement.prototype.click = click;
          }
        });
        expect(attempted).toBe(0);
      }
      continue;
    }
    await expect(control).toBeEnabled();
    const downloaded = page.waitForEvent("download");
    await control.click();
    const file = await downloaded;
    expect(file.suggestedFilename()).toMatch(/\.cir$/);
    const lines = readFileSync(await file.path(), "utf8").trim().split(/\r?\n/);
    expect(lines.at(-1)).toBe(".end");
    const rows = lines.filter(line => /^[RC]/.test(line));
    expect(rows).toHaveLength(fixture.rows.length);
    for (const [i, expected] of fixture.rows.entries()) {
      const [ref, a, b, value, ...trailing] = rows[i].split(/\s+/);
      expect(trailing).toEqual([]);
      expect([ref, a]).toEqual(expected.slice(0, 2));
      if (expected[2] === null) expect(b).toMatch(/^__scribe_open_/);
      else expect(b).toBe(expected[2]);
      expect(Number(value) / expected[3]).toBeCloseTo(1, 12);
    }
  }
});

test("a layer-filtered preview cannot turn two schematics into a SPICE export", async ({ page }) => {
  await page.goto("http://127.0.0.1:4187/");
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  const fixture = fixtures.find(row => row.name === "two_schematics");
  await page.locator("#file").setInputFiles({
    name: "two-schematics.sbrd", mimeType: "application/vnd.scribe",
    buffer: Buffer.from(fixture.hex, "hex"),
  });
  const svg = page.locator("#viewport svg");
  const spice = page.getByRole("button", { name: "SPICE", exact: true });
  await expect(svg).toBeVisible();
  await expect(spice).toBeDisabled();
  await page.locator("#mode").click();
  const sceneLength = (await svg.innerHTML()).length;
  await page.getByRole("button", { name: /● Layer 2/ }).dblclick();
  await expect(page.getByRole("button", { name: /○ Layer 2/ })).toBeVisible();
  expect((await svg.innerHTML()).length).toBeLessThan(sceneLength);
  await expect(spice).toBeDisabled();
});
