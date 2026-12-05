import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";

const fixtures = JSON.parse(readFileSync(new URL(
  "../../conformance/app-completeness/spice.json", import.meta.url,
), "utf8"));
test.use({ serviceWorkers: "block" });

test("packaged SPICE downloads preserve decoded nets and disable unsupported topology", async ({ page }) => {
  await page.goto("http://127.0.0.1:4187/");
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  const control = page.getByRole("button", { name: "SPICE", exact: true });
  await expect(control).toBeDisabled();
  for (const fixture of fixtures) {
    await page.locator("#file").setInputFiles({
      name: fixture.name + ".sbrd", mimeType: "application/vnd.scribe",
      buffer: Buffer.from(fixture.hex, "hex"),
    });
    await expect(page.locator("#viewport svg")).toBeVisible();
    if (!fixture.rows) {
      await expect(control).toBeDisabled();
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
