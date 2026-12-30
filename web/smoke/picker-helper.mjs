export async function pickLook(page, { template, theme, change = false }) {
  const dialog = page.getByRole("dialog", { name: "Choose a card look" });
  if (!await dialog.isVisible()) await page.locator(change ? "#change-look" : "#new-card").click();
  const key = await page.evaluate(async id => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.starter_palette()).templates.find(t => t.id === id).key;
  }, Number(template));
  const family = key.split("-")[0];
  await dialog.locator(`[data-family="${["classic", "minimal"].includes(family) ? "QSL" : family}"]`).click();
  await dialog.locator(`[data-paper="${key.replace(/-[lp]\b/, "")}"]`).click();
  await dialog.locator(`[data-template-id="${template}"]`).click();
  if (theme !== undefined) await dialog.locator(`[data-theme-id="${theme}"]`).click();
  await dialog.getByRole("button", { name: "Use this" }).click();
}
