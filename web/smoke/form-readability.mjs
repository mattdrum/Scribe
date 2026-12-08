import {expect} from "@playwright/test";

// The same writing surface runs in Pages, Tauri desktop and Android System WebView.
export async function checkFormPaper(page) {
  const dialog = page.getByRole("dialog", {name:"Form data entry"});
  // On a phone the Template library holding Fill form data starts collapsed.
  const templates = page.locator("#qso-library > summary");
  if (!await page.locator("#fill-form").isVisible() && await templates.count()) await templates.click();
  await page.locator("#fill-form").click();
  await dialog.getByLabel("Form record").selectOption("new-1");
  const apply = dialog.getByRole("button", {name:"Apply form data"});
  const incident = dialog.getByLabel(/Incident Name/);
  await expect(apply).toBeDisabled();
  await incident.fill("   ");
  await expect(apply).toBeDisabled();
  await incident.fill("Lantern Field exercise");
  const message = dialog.getByLabel("7. Message", {exact:true});
  await message.fill("Lanterns ready.\nK2XYZ at the supply desk.");
  await expect(apply).toBeEnabled();
  for (const field of [incident, message, dialog.getByLabel("Form record")]) {
    await expect(field).toHaveCSS("background-color", "rgb(255, 255, 255)");
    await expect(field).toHaveCSS("color", "rgb(0, 0, 0)");
    await expect(field).toHaveCSS("border-top-color", "rgb(88, 99, 104)");
    await field.focus();
    await expect(field).toHaveCSS("outline-color", "rgb(20, 99, 76)");
    await expect(field).toHaveCSS("outline-style", "solid");
  }
  await expect(dialog).toHaveCSS("background-color", "rgb(250, 248, 241)");
  for (const text of await dialog.locator("h2,h3,label").all()) {
    await expect(text).toHaveCSS("color", "rgb(25, 38, 43)");
    await expect(text).toHaveCSS("opacity", "1");
  }
  await incident.fill("");
  await message.fill("");
  // Older Android System WebView builds don't resolve ::placeholder in
  // getComputedStyle and return the field's own color. There, confirm the
  // shipped placeholder rule applies to this field instead.
  const placeholder = await message.evaluate(el => {
    const computed = getComputedStyle(el, "::placeholder").color;
    if (computed !== getComputedStyle(el).color) return computed;
    for (const sheet of document.styleSheets) {
      let rules; try { rules = sheet.cssRules; } catch { continue; }
      for (const rule of rules) {
        const sel = rule.selectorText || "";
        if (!sel.includes("::placeholder")) continue;
        const host = sel.replace(/::placeholder/g, "").trim() || "*";
        let matches = false; try { matches = el.matches(host.endsWith(" ") ? host + "*" : host) || el.closest(host.split(/\s+/)[0]) !== null; } catch {}
        if (matches && rule.style.color) {
          const probe = document.createElement("span");
          probe.style.color = rule.style.color; document.body.append(probe);
          const value = getComputedStyle(probe).color; probe.remove();
          return value;
        }
      }
    }
    return computed;
  });
  expect(placeholder).toBe("rgb(75, 85, 89)");
  await expect(apply).toBeDisabled();
  await expect(apply).toHaveCSS("opacity", "1");
  await dialog.getByLabel("Form record").selectOption("new-3");
  await dialog.getByRole("button", {name:"Add row"}).first().click();
  await expect(apply).toBeDisabled();
  await dialog.getByLabel(/Zone Grp/).first().fill("A");
  await expect(apply).toBeEnabled();
  await dialog.getByRole("button", {name:"Remove row"}).first().click();
  await expect(apply).toBeDisabled();
  await dialog.getByRole("button", {name:"Close", exact:true}).click();
}
