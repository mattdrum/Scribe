import { pickLook } from "./picker-helper.mjs";
import { test, expect, devices } from "@playwright/test";
import { readFileSync } from "node:fs";

test.use({ ...devices["Pixel 7"] });

async function save(page) {
  const next = page.waitForEvent("download");
  await page.locator("#save").tap();
  return readFileSync(await (await next).path());
}

async function openReplyChoices(page) {
  const dialog = page.locator(".station-dialog");
  await expect(dialog).toBeAttached();
  await page.locator("#menubar summary").filter({ hasText: /^File$/ }).click();
  await page.getByRole("button", { name: "My station…", exact: true }).click();
  await dialog.getByText("Default reply card", { exact: true }).click();
  return dialog;
}

async function openCard(page, spec, records = [], caps = 0) {
  const bytes = await page.evaluate(async ({ spec, records, caps }) => {
    const api = await (await import("/core.js")).loadCore();
    const card = api.starter_card(JSON.stringify(spec));
    const doc = JSON.parse(api.decode_json(card));
    doc.caps |= caps;
    doc.chunks.push(...records);
    return [...api.encode(JSON.stringify(doc))];
  }, { spec, records, caps });
  const buffer = Buffer.from(bytes);
  await page.locator("#file").setInputFiles({
    name: "contact.sbrd", mimeType: "application/octet-stream", buffer,
  });
  await expect(page.locator("#name")).toHaveText("contact.sbrd");
  await expect(page.getByLabel("Your callsign", { exact: true })).toHaveValue(spec.slots.call);
  return buffer;
}

function openStarterWithRecord(page, record, capability) {
  return openCard(page, { template: 2, by_ref: true, slots: { call: "W1AW", their_call: "K2XYZ" } },
    [record], 32 | capability);
}

async function savedReference(page) {
  return page.evaluate(async bytes => {
    const api = await (await import("/core.js")).loadCore();
    const doc = JSON.parse(api.decode_json(Uint8Array.from(bytes)));
    const ref = doc.chunks.find(c => c.ext_id === 67);
    return { chunks: doc.chunks, spec: JSON.parse(api.starter_read(ref.data.$hex)) };
  }, [...await save(page)]);
}

test("toggling animation keeps received switches, extra slots, headers and artwork", async ({page}) => {
  await page.goto("/");
  const slots = {call: "K2XYZ", message: "Line one\nLine two"};
  const header_ext = [[34, "0012"]], switches = [[14, 0], [6, 1]];
  const drawing = {type: "D", cmode: 0, pass: 0, ops: [["MOVE", [20, 20]], ["LINE", [80, 80]]]};
  const original = await openCard(page, {template: 40, style: 72, lib_version: 2, slots,
    header_ext, switches, received_switches: switches}, [drawing]);
  for (const animated of [true, false]) {
    await page.locator("#change-look").click();
    const picker = page.getByRole("dialog", { name: "Choose a card look" });
    await picker.getByLabel("Animate", {exact: true}).setChecked(animated);
    await picker.getByRole("button", {name: "Use this"}).click();
    const {chunks, spec} = await savedReference(page);
    expect(chunks).toHaveLength(2);
    expect(chunks[1]).toMatchObject(drawing);
    expect(spec).toMatchObject({slots, header_ext, switches: animated ? [...switches, [13, 1]] : switches});
  }
  expect(await save(page)).toEqual(original);
});

test("editing battery preserves a received multiline message", async ({page}) => {
  await page.goto("/");
  const slots = {call: "K2XYZ", message: "Line one\nLine two", battery: "85"};
  await openCard(page, {template: 51, style: 72, lib_version: 2, slots});
  await page.locator('[data-slot="battery"]').fill("86");
  expect((await savedReference(page)).spec.slots).toEqual({...slots, battery: "86"});
});

test("art power carries only whole watts into a starter card", async ({page}) => {
  await page.addInitScript(() => localStorage.setItem("scribe.station.v1", JSON.stringify({call: "K2XYZ"})));
  await page.goto("/");
  for (const [power, expected] of [["5.5", ""], ["5", "5"]]) {
    await openCard(page, {template: 215, style: 68, lib_version: 2, slots: {call: "K2XYZ"}});
    await page.locator('[data-slot="power"]').fill(power);
    await page.locator("#change-look").click();
    await page.getByRole("button", {name: "Starter cards"}).click();
    await pickLook(page, {template: 2, change: true});
    await expect(page.locator('[data-slot="power_w"]')).toHaveValue(expected);
    await expect(page.locator("#radio-send")).toBeEnabled();
    const {spec} = await savedReference(page);
    expect(spec.template).toBe(2);
    expect(spec.slots.power_w ?? "").toBe(expected);
  }
});

test("first-run station setup saves a profile or can be skipped", async ({ browser, baseURL }) => {
  for (const action of ["Save station", "Skip"]) {
    await test.step(action, async () => {
      const context = await browser.newContext({ baseURL, storageState: { cookies: [], origins: [] } });
      try {
        const page = await context.newPage();
        await page.goto("/");
        const dialog = page.locator(".station-dialog");
        await expect(dialog).toBeVisible();
        await expect(dialog).toHaveAccessibleName("My station");
        if (action === "Save station") {
          await dialog.getByLabel("Callsign").fill("K4NEW");
          await dialog.getByLabel("Grid square").fill("FN31");
          await dialog.getByLabel("Default send method").selectOption({ label: "QR code" });
        }
        await dialog.getByRole("button", { name: action, exact: true }).click();
        await expect(dialog).toBeHidden();
        if (action === "Save station") await expect(page.locator("#radio-call")).toHaveValue("K4NEW");
        await page.reload();
        await expect(dialog).toBeAttached();
        await expect(dialog).toBeHidden();
        if (action === "Save station") {
          const profile = await page.evaluate(() => JSON.parse(localStorage.getItem("scribe.station.v1")));
          expect(profile).toMatchObject({ call: "K4NEW", grid: "FN31", send: "qr" });
          await page.locator("#menubar summary").getByText("File", { exact: true }).click();
          await page.getByRole("button", { name: "My station…", exact: true }).click();
          await expect(dialog).toBeVisible();
          await expect(dialog.getByLabel("Callsign")).toHaveValue("K4NEW");
        }
      } finally {
        await context.close();
      }
    });
  }
});

test("My station saves and reloads default reply card choices", async ({ page }) => {
  await page.goto("/");
  const dialog = await openReplyChoices(page);
  const classic = dialog.getByLabel(/^Classic QSL/);
  const ics = dialog.getByLabel(/^ICS 213/);
  await expect(classic.locator("option:checked")).toHaveText("Sender's card");
  await expect(ics.locator("option:checked")).toHaveText("Same form");
  await classic.selectOption("2");
  await ics.selectOption({ label: "QSL card" });
  await dialog.getByRole("button", { name: "Save station" }).click();
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("scribe.station.v1")).replies))
    .toEqual({ classic: "2", ics213: "qsl" });
  await page.reload();
  await openReplyChoices(page);
  await expect(classic).toHaveValue("2");
  await expect(ics).toHaveValue("qsl");
});

test("My station omits Contest from default reply card choices", async ({ page }) => {
  await page.goto("/");
  const dialog = await openReplyChoices(page);
  await expect(dialog.getByLabel(/^Classic QSL/)).toBeVisible();
  await expect(dialog.getByLabel(/^Contest/)).toHaveCount(0);
});

test("changing a starter design preserves a reply REF after the starter reference", async ({ page }) => {
  await page.goto("/");
  const ref = { type: "p", data: { $hex: "0001020304" } };
  await openStarterWithRecord(page, ref, 16384);

  await pickLook(page, { template: 1, change: true });
  const saved = await save(page);
  const result = await page.evaluate(async bytes => {
    const api = await (await import("/core.js")).loadCore();
    const { chunks } = JSON.parse(api.decode_json(Uint8Array.from(bytes)));
    const starter = chunks.find(c => c.ext_id === 67);
    return {
      template: JSON.parse(api.starter_read(starter.data.$hex)).template,
      replyRef: chunks.find(c => c.type === "p")?.data,
    };
  }, [...saved]);
  expect(result).toEqual({ template: 1, replyRef: ref.data });
});

test("dismissing the signed starter edit warning restores the field and preserves the card", async ({ page }) => {
  await page.goto("/");
  const original = await openStarterWithRecord(page, { type: "r", ops: [
    ["SIG", 1, "W1AW", { $hex: "00".repeat(32) }, { $hex: "00".repeat(64) }],
  ] }, 1024);
  const svg = page.locator("#picture svg.recv");
  await expect(svg).toBeVisible();
  const displayed = await svg.innerHTML();
  const call = page.getByLabel("Your callsign", { exact: true });
  const warning = page.waitForEvent("dialog").then(async dialog => {
    await dialog.dismiss();
    expect(dialog.type()).toBe("confirm");
    expect(dialog.message()).toContain("Editing invalidates this document’s signature");
  });

  await Promise.all([warning, call.fill("K4TST")]);
  await expect(call).toHaveValue("W1AW");
  expect(await svg.innerHTML()).toBe(displayed);
  expect(await save(page)).toEqual(original);
});

test("station profile prefills callsigns for a new QSO card", async ({page}) => {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({call:"K2XYZ",name:"Pat",grid:"FN31pr",send:"qr"}));
  });
  await page.goto("/");
  await page.locator("#qso-library > summary").click();
  await pickLook(page, { template: 5 });
  await expect(page.getByLabel("Your callsign", {exact:true})).toHaveValue("K2XYZ");
  await expect(page.locator("#radio-call")).toHaveValue("K2XYZ");
  await expect(page.locator('#qso-form [data-slot="grid"]')).toHaveValue("FN31pr");
  expect(await page.locator("#qso-form input").evaluateAll(inputs => inputs.every(input =>
    input.type === (input.getAttribute("aria-label") === "Pick date" ? "date" :
      input.getAttribute("aria-label") === "Custom accent color" ? "color" : "text")))).toBe(true);
});

test("customizing a local Fill saves the drawing with blank station slots", async ({page}) => {
  await page.addInitScript(() => localStorage.setItem("scribe.station.v1",
    JSON.stringify({call:"K2XYZ", name:"Rowan", grid:"FN31pr", send:"file"})));
  await page.goto("/");
  await page.locator("#qso-library > summary").click();
  await pickLook(page, {template: 2});
  await page.getByLabel("Contact callsign").fill("W1AW");
  await page.locator("#customize").tap();
  await expect(page.locator("#tools")).toBeVisible();
  const saved = await save(page);
  const drawing = await page.evaluate(async bytes => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.decode_json(Uint8Array.from(bytes))).chunks;
  }, [...saved]);
  for (const value of ["K2XYZ", "W1AW", "Rowan", "FN31pr"]) expect(JSON.stringify(drawing)).not.toContain(value);
  expect(drawing.some(chunk => chunk.type === "D" && chunk.ops.length > 0)).toBe(true);
});

test("fill, decorate, reopen and unlock a compact QSO card on a phone", async ({page}, info) => {
  await page.goto("/");
  await page.locator("#qso-library > summary").click();
  await expect(page.locator("#bytes")).toContainText("bytes");
  await pickLook(page, { template: 5 });
  await expect(page.locator("#tools")).toBeHidden();
  const call = page.getByLabel("Your callsign", {exact:true});
  await call.fill("K2XYZ");
  await page.getByLabel("Contact callsign").fill("W1AW");
  const report = page.getByLabel("Signal report sent");
  await report.fill("5X");
  await expect(page.locator("#save")).toBeDisabled();
  await expect(page.locator("#radio-send")).toBeDisabled();
  await report.fill("599");
  await page.getByLabel("Signal report received").fill("579");
  await page.getByLabel("UTC", {exact:true}).fill("1432");
  await page.getByLabel("Date", {exact:true}).fill("2026-12-03");
  await page.getByLabel("Band", {exact:true}).fill("20 m");
  await page.getByLabel("Mode", {exact:true}).fill("SSB");
  await pickLook(page, { template: 5, theme: 13, change: true });
  const svg = page.locator("#picture svg.recv");
  await page.getByLabel("Library symbol").selectOption({label:"star"});
  const before = await svg.innerHTML();
  await page.getByRole("button",{name:"Place symbol"}).tap();
  await svg.tap({position:{x:48,y:33}});
  const artwork = await svg.innerHTML();
  expect(artwork).not.toBe(before);
  await svg.tap({position:{x:48,y:33}});
  await page.keyboard.press("Delete");
  expect(await svg.innerHTML()).toBe(artwork);
  await svg.screenshot({path: info.outputPath("qso-card.png")});
  const original = await save(page);
  const describe = bytes => page.evaluate(async bytes => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.decode_json(Uint8Array.from(bytes)));
  }, [...bytes]);
  expect(original.subarray(0, 8)).toEqual(Buffer.from("89534352420d0a1a", "hex"));
  expect(original[8] & 7).toBe(2);
  const compact = await describe(original);
  expect(compact.grammar).toBe(2);
  expect(compact.chunks.map(c=>c.type)).toEqual(["x","D"]);
  expect(compact.chunks[0].ext_id).toBe(67);
  expect(compact.chunks[1].ops).toContainEqual(["USE",132,[0,0],16]);
  await page.locator("#file").setInputFiles({name:"contact.sbrd",mimeType:"application/octet-stream",buffer:original});
  await expect(page.locator("#name")).toHaveText("contact.sbrd");
  await expect(call).toHaveValue("K2XYZ");
  await expect(report).toHaveValue("599");
  expect(await save(page)).toEqual(original);
  await expect(svg).toBeVisible();
  expect(await svg.innerHTML()).toBe(artwork);
  await page.locator("#change-look").click();
  await expect(page.locator('[data-theme-id="13"]')).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("dialog", { name: "Choose a card look" }).getByRole("button", { name: "Cancel" }).click();
  await page.getByRole("button",{name:"Customize"}).tap();
  await expect(page.locator("#tools")).toBeVisible();
  const expandedBytes = await save(page);
  expect(expandedBytes.subarray(0, 8)).toEqual(original.subarray(0, 8));
  expect(expandedBytes[8] & 7).toBe(2);
  const expanded = await describe(expandedBytes);
  expect(expanded.grammar).toBe(2);
  expect(expanded.chunks.some(c=>c.ext_id===67)).toBe(false);
  expect(expanded.chunks.flatMap(c=>c.ops)).toContainEqual(["USE",132,[0,0],16]);
  expect(JSON.stringify(expanded.chunks)).not.toContain("K2XYZ");
});

test("every listed QSO layout can be themed, saved and reopened", async ({page}) => {
  await page.goto("/");
  await page.locator("#qso-library > summary").click();
  test.setTimeout(180000);
  await page.locator("#new-card").click();
  const tiles = page.locator("[data-family]");
  await expect(tiles).toHaveCount(11);
  const options = [];
  for (const tile of await tiles.all()) {
    await tile.click();
    options.push(...await page.locator("[data-template-id]").evaluateAll(items => items.map(b => b.dataset.templateId)));
  }
  expect(options).toHaveLength(26);
  for (const id of options) {
    await pickLook(page, { template: id, theme: 13 });
    await page.getByLabel("Your callsign", {exact:true}).fill("TEST" + id);
    const bytes = await save(page);
    await page.locator("#file").setInputFiles({name:"bench.sbrd",mimeType:"application/octet-stream",buffer:bytes});
    await expect(page.locator("#name")).toHaveText("bench.sbrd");
    await page.locator("#change-look").click();
    await expect(page.locator(`[data-template-id="${id}"]`)).toHaveAttribute("aria-pressed", "true");
    await page.getByRole("dialog", { name: "Choose a card look" }).getByRole("button", { name: "Cancel" }).click();
    await expect(page.getByLabel("Your callsign", {exact:true})).toHaveValue("TEST" + id);
    expect(await save(page)).toEqual(bytes);
  }
});

test.describe("first visit", () => {
  test.use({ serviceWorkers: "block" });

  test("a late gallery download keeps the card already being filled in", async ({page}) => {
    let deliverSample;
    const pending = new Promise(resolve => { deliverSample = resolve; });
    await page.route("**/samples/qsl.sbrd", async route => {
      await pending;
      await route.fulfill({body: readFileSync(new URL("../dist/samples/qsl.sbrd", import.meta.url))});
    });
    const requested = page.waitForRequest("**/samples/qsl.sbrd");
    await page.goto("/", {waitUntil: "domcontentloaded"});
    await requested;
    await page.locator("#qso-library > summary").click();
    await pickLook(page, { template: 4 });
    const call = page.getByLabel("Your callsign", {exact:true});
    await call.fill("TEST4");
    const displayed = await save(page);
    // The pending startup sample is cancelled once another card is chosen, so its
    // request may end as a response or as a cancelled request.
    deliverSample();
    await page.waitForTimeout(300);
    // A round trip through the UI allows the fetch continuation to update the drawing.
    expect(await save(page)).toEqual(displayed);
    await expect(call).toHaveValue("TEST4");
  });
});

test("search the library and save user-entered multi-contact rows", async ({page}) => {
  await page.goto("/");
  await page.locator("#qso-library > summary").click();
  await page.locator("#new-card").click();
  await expect(page.locator("[data-family]")).toHaveCount(11);
  const multi = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.starter_palette()).templates.find(t => t.slots.includes("qsos"));
  });
  await page.getByLabel("Find a template").fill(multi.label);
  await expect(page.locator("[data-family]")).toHaveCount(1);
  await pickLook(page, { template: multi.id });
  await expect(page.locator("#template-cost")).toContainText("Expanded");
  await page.getByRole("button",{name:"Add contact"}).click();
  const row = page.getByRole("group",{name:"Contact 1"});
  for (const [i,value] of ["W1AW","1430","20 m","CW","579","599"].entries())
    await row.locator("input").nth(i).fill(value);
  const bytes = await save(page);
  await page.locator("#file").setInputFiles({name:"multi.sbrd",mimeType:"application/octet-stream",buffer:bytes});
  await expect(page.locator("#name")).toHaveText("multi.sbrd");
  await expect(row.getByLabel("Callsign")).toHaveValue("W1AW");
  await expect(page.getByLabel("Your callsign",{exact:true})).toBeEmpty();
  expect(await save(page)).toEqual(bytes);
});

test("dismissing the signature warning keeps a signed card's layout when changing designs", async ({ page }) => {
  await page.goto("/");
  const original = await openStarterWithRecord(page, { type: "r", ops: [
    ["SIG", 1, "W1AW", { $hex: "00".repeat(32) }, { $hex: "00".repeat(64) }],
  ] }, 1024);
  const svg = page.locator("#picture svg.recv");
  const displayed = await svg.innerHTML();
  let asked = 0;
  page.on("dialog", async dialog => {
    asked++;
    expect(dialog.message()).toContain("Editing invalidates this document’s signature");
    await dialog.dismiss();
  });
  await pickLook(page, { template: 1, change: true });
  expect(asked).toBe(1);
  expect(await svg.innerHTML()).toBe(displayed);
  expect(await save(page)).toEqual(original);
  await expect(page.getByLabel("Your callsign", { exact: true })).toHaveValue("W1AW");
});

test("reopening an art reference displays aliases, preserves its bytes and carries shared fields", async ({page}) => {
  const vectors = JSON.parse(readFileSync(new URL("../../spec/library/art-style-vectors.json", import.meta.url)));
  const cases = [
    ["POTA Activation", {park: "US-0000"}],
    ["SOTA Summit", {summit: "W0X/XX-000"}],
    ["Boatanchor Shack", {rig: "Tube transceiver", power: "50"}],
    // Ridge Runner's station views also expose the Boatanchor vector's antenna.
    ["Boatanchor Shack", {antenna: "Dipole"}, {style: 32}],
  ];
  for (const [name, fields, overrides] of cases) {
    await page.goto("/");
    const spec = {...vectors.find(v => v.name === name).spec, ...overrides};
    const bytes = await page.evaluate(async spec => {
      const api = await (await import("/core.js")).loadCore();
      return [...api.starter_card(JSON.stringify(spec))];
    }, spec);
    const buffer = Buffer.from(bytes);
    await page.locator("#file").setInputFiles({name: "art.sbrd", mimeType: "application/octet-stream", buffer});
    const checkFields = async () => {
      for (const [key, value] of Object.entries(fields))
        await expect(page.locator(`#qso-form [data-slot="${key}"]`)).toHaveValue(value);
    };
    await checkFields();
    expect(await save(page)).toEqual(buffer);
    await page.locator("#change-look").click();
    const picker = page.getByRole("dialog", { name: "Choose a card look" });
    await picker.locator(`[data-portrait="${spec.style % 2 === 0}"]`).click();
    await picker.getByRole("button", { name: "Use this" }).click();
    await checkFields();
  }
});
