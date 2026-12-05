import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";

const fixtures = JSON.parse(readFileSync(new URL(
  "../../conformance/app-completeness/typed-form.json", import.meta.url,
), "utf8"));
test.use({ serviceWorkers: "block" });

for (const bundled of [true, false]) {
  test(`${bundled ? "packaged" : "Pages"} viewer paints typed form values and shows unavailable dictionaries`, async ({ page }) => {
    await page.goto(bundled ? "http://127.0.0.1:4187/?example=chart_bars" : "/");
    const canvas = page.locator(bundled ? "#viewport svg" : "#picture svg");
    await expect(canvas).toBeVisible();
    for (const fixture of fixtures) {
      const name = fixture.name + ".sbrd";
      await page.locator("#file").setInputFiles({
        name, mimeType: "application/vnd.scribe", buffer: Buffer.from(fixture.file_hex, "hex"),
      });
      await expect(page.locator(bundled ? "#meta" : "#name")).toContainText(name);
      const labels = canvas.locator("path > title.scribe-form-text");
      if (fixture.notice) {
        await expect(labels).toHaveCount(0);
        await expect(page.locator(bundled ? "#notices" : "#warnings")).toContainText(fixture.notice);
      } else {
        const rendered = await labels.evaluateAll(items => items.map(item => [
          item.textContent, item.parentElement.getAttribute("d"),
        ]));
        expect(rendered.every(([, drawing]) => drawing?.length > 0)).toBe(true);
        const content = rendered.map(([label]) => label).join(" ");
        for (const expected of fixture.expected) expect(content).toContain(expected);
        for (const absent of fixture.absent ?? []) expect(content).not.toContain(absent);
      }
    }
  });
}
