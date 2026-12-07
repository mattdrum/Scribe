// Tools live in Paint Shop-style flyout groups; open the group when needed.
export async function pickTool(page, id) {
  const button = page.locator(`#tools [data-tool="${id}"]`);
  if (!(await button.isVisible())) await page.locator(`#tools .tool-group:has([data-tool="${id}"]) .flyout-toggle`).click();
  await button.click();
}
