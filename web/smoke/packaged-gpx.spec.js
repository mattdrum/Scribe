import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const fixture = JSON.parse(readFileSync(new URL("../../conformance/app/f03-route.json", import.meta.url), "utf8"));
const checker = fileURLToPath(new URL("../../conformance/app/check_gpx.py", import.meta.url));

test.use({ serviceWorkers: "block" });

test("packaged GPX download contains ordered routes and schema-valid geometry", async ({ page }) => {
  await page.goto("http://127.0.0.1:4187/");
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  const exporter = page.getByRole("button", { name: "GPX geometry only" });
  await expect(exporter).toBeHidden();
  await expect(page.locator("#gpx")).toBeDisabled();
  await page.locator("#file").setInputFiles({
    name: "f03-route.sbrd", mimeType: "application/vnd.scribe", buffer: Buffer.from(fixture.hex, "hex"),
  });
  await expect(exporter).toBeEnabled();
  const [file] = await Promise.all([page.waitForEvent("download"), exporter.click()]);
  expect(file.suggestedFilename()).toMatch(/\.gpx$/);
  const schema = process.env.GPX11_XSD ? ["--schema", process.env.GPX11_XSD] : [];
  execFileSync(process.env.SCRIBE_PYTHON || "python3", [checker, await file.path(), ...schema], { stdio: "pipe" });
});
