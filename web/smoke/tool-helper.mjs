// The paint tools live in the top bar. Other subtypes live in rail flyouts.
export async function pickTool(page, id) {
  const button = page.locator(`#tools [data-tool="${id}"], #fill-section [data-tool="${id}"]`);
  if (!(await button.isVisible())) await page.locator(`#tools .tool-group:has([data-tool="${id}"]) .flyout-toggle`).click();
  await button.click();
}

export async function openLibBranch(page, name) {
  const branch = page.locator(".lib-branch").filter({ visible: true }).filter({ has: page.locator(":scope > summary .lib-branch-name", { hasText: name }) }).first();
  await branch.locator(":scope > summary .lib-branch-name").waitFor();
  if (!(await branch.evaluate(el => el.open))) await branch.locator(":scope > summary").click();
}

export async function pickLineKind(page, kind) {
  await page.locator("#line-style").click();
  const cell = page.locator(`#line-group-0-kind-${kind}`);
  await cell.click();
  await cell.press("Escape");
}

export async function pickMarker(page, side, type) {
  await page.locator("#line-style").click();
  await page.locator(`#line-marker-${side}-toggle`).click();
  const cell = page.locator(`#line-marker-${side}-${type}`);
  await cell.click();
  await cell.press("Escape");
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
