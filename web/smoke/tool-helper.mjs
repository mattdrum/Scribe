// Tools live in Paint Shop-style flyout groups; open the group when needed.
export async function pickTool(page, id) {
  const button = page.locator(`#tools [data-tool="${id}"]`);
  if (!(await button.isVisible())) await page.locator(`#tools .tool-group:has([data-tool="${id}"]) .flyout-toggle`).click();
  await button.click();
}

export async function openLibBranch(page, name) {
  const branch = page.locator(".lib-branch").filter({ visible: true }).filter({ has: page.locator(":scope > summary .lib-branch-name", { hasText: name }) }).first();
  await branch.locator(":scope > summary .lib-branch-name").waitFor();
  if (!(await branch.evaluate(el => el.open))) await branch.locator(":scope > summary").click();
}

export async function pickDash(page, name) {
  await page.locator("#dash-style").click();
  const pop = page.locator("#dash-pop");
  await pop.waitFor();
  await pop.locator("button").filter({ hasText: name }).first().click();
}

export async function pickMarker(page, which, name) {
  await page.locator(which === "start" ? "#marker-start" : "#marker-end").click();
  const pop = page.locator("#marker-pop");
  await pop.waitFor();
  await pop.locator("button").filter({ hasText: name }).first().click();
}

export async function openFreehandStudy(page) {
  const btn = page.locator("#freehand-study");
  if (await btn.isVisible()) { await btn.click(); return; }
  await page.locator("#menubar .mb-menu").filter({ has: page.locator(":scope > summary", { hasText: /^View$/ }) }).locator("summary").click();
  await btn.click();
}

// The raw command tree and "Add any command" sit behind the Layers panel's Advanced toggle.
export async function openAdvanced(page) {
  const adv = page.locator("#advanced-tree");
  if (!(await adv.evaluate(el => el.open))) await adv.locator(":scope > summary").click();
}
