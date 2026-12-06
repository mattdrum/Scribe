import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";

const fixtures = JSON.parse(readFileSync(new URL(
  "../../conformance/security/reference-parity.json", import.meta.url,
), "utf8")).vectors;
const packaged = "http://127.0.0.1:4187/";

test.use({ serviceWorkers: "block" });

async function openFixture(page, name) {
  const row = fixtures.find((candidate) => candidate.name === name);
  expect(row).toBeTruthy();
  await page.locator("#file").setInputFiles({
    name: name + ".sbrd", mimeType: "application/vnd.scribe", buffer: Buffer.from(row.hex, "hex"),
  });
  await expect(page.locator("#viewport svg")).toBeVisible();
  return row;
}

test("packaged viewer labels all references and keeps signed corrections as proposals", async ({ page }) => {
  await page.goto(packaged);
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  const panel = page.getByRole("region", { name: "Message references" });
  for (const name of ["multiple_entries_and_chunks", "verified_test_signature_still_proposals"]) {
    const row = await openFixture(page, name);
    await expect(panel).toBeVisible();
    const entries = panel.getByRole("listitem");
    await expect(entries).toHaveCount(row.entries.length);
    for (const [index, expected] of row.entries.entries()) {
      await expect(entries.nth(index)).toContainText(expected.target);
      if (expected.proposal) await expect(entries.nth(index)).toContainText("proposed correction");
    }
    // The labels are visible in viewing mode without opening the editor.
    await expect(page.locator("#mode-label")).toHaveText("viewer");
  }
});

test("packaged viewer replies to the known WASM-validated reference target", async ({ page }) => {
  await page.goto(packaged);
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  await expect(page.getByRole("button", { name: "Reply", exact: true })).toBeHidden();
  await expect(page.locator("#reply")).toBeDisabled();
  const row = await openFixture(page, "plain_rectangle");
  await page.getByRole("button", { name: "Reply", exact: true }).click();
  await expect(page.getByRole("region", { name: "Message references" }).getByRole("listitem"))
    .toHaveText("reply · " + row.id4);
});

test("a CRC-valid QR sequence piece can be previewed but not used as a reference target", async ({ page }) => {
  await page.goto(packaged);
  await expect(page.locator("#ex-grid button").first()).toBeAttached();
  await openFixture(page, "intact_qr_sequence_member");
  await expect(page.getByRole("button", { name: "Reply", exact: true })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Annotate", exact: true })).toBeDisabled();
  await expect(page.locator("#reference-status")).toContainText("incomplete or unverified");
  await page.getByRole("button", { name: "Edit", exact: true }).click();
  await expect(page.getByRole("button", { name: "Reply", exact: true })).toBeDisabled();
});
