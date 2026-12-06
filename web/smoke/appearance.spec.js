import {expect, test} from "@playwright/test";

const packaged = "http://127.0.0.1:4187/";

test("packaged appearance is dark first, then light, then system", async ({page}) => {
  await page.emulateMedia({colorScheme: "light"});
  await page.goto(packaged);
  await expect(page.locator("html")).toHaveAttribute("data-mode", "dark");
  const appearance = page.getByLabel("Appearance");
  await expect(appearance.locator("option")).toHaveText(["Dark", "Light", "System"]);
  await expect(appearance).toHaveValue("dark");
  const startup = await page.locator("#startup").evaluate(node => getComputedStyle(node).backgroundColor);
  expect(startup).toBe("rgb(25, 38, 43)");

  await appearance.selectOption("light");
  await expect(page.locator("html")).toHaveAttribute("data-mode", "light");
  await page.emulateMedia({colorScheme: "dark"});
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-mode", "light");
  await expect(page.getByLabel("Appearance")).toHaveValue("light");
  expect(await page.locator("#startup").evaluate(node => getComputedStyle(node).backgroundColor)).toBe("rgb(25, 38, 43)");

  await page.getByLabel("Appearance").selectOption("system");
  await page.emulateMedia({colorScheme: "light"});
  await expect(page.locator("html")).toHaveAttribute("data-mode", "light");
  await page.emulateMedia({colorScheme: "dark"});
  await expect(page.locator("html")).toHaveAttribute("data-mode", "dark");
  await expect(page.locator('meta[name="theme-color"]')).toHaveAttribute("content", "#19262B");
});
