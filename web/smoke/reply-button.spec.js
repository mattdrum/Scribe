import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";

test.use({ serviceWorkers: "block" });

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "K2XYZ", grid: "FN31pr", send: "file" }));
    Object.defineProperty(navigator, "canShare", { value: () => false });
  });
  await page.goto("/");
  await expect(page.locator("#bytes")).toContainText("bytes");
});

async function qsl(page) {
  return page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    const card = api.starter_card(JSON.stringify({ template: 2, by_ref: true, slots: {
      call: "W1AW", their_call: "K2XYZ", rst_s: "59", rst_r: "57", qth: "Example Ridge",
    } }));
    const doc = JSON.parse(api.decode_json(card));
    doc.msg = { from: "W1AW", to: [{ call: "K2XYZ" }] };
    return [...api.encode(JSON.stringify(doc))];
  });
}

async function openFile(page, bytes, name = "received.sbrd") {
  await page.locator("#file").setInputFiles({ name, mimeType: "application/octet-stream", buffer: Buffer.from(bytes) });
  await expect(page.locator("#name")).toHaveText(name);
}

async function reply(page) {
  await page.locator("#reply-card").click();
  await expect(page.locator("body")).toHaveClass(/\breply-mode\b/);
  await expect(page.locator(".template-picker")).toBeHidden();
  await expect(page.locator("#reply-card")).toBeHidden();
}

async function checkActions(page, action) {
  await expect(page.locator("header.top button:visible")).toHaveCount(0);
  await expect(page.locator("#fill-bar button:visible")).toHaveText(["Send", "▾", action]);
  await expect(page.locator("#save")).toBeHidden();
}

for (const trigger of ["click", "a", "A"]) {
  test(`Received via ${trigger} prepares an acknowledgment and waits for Send`, async ({ page }) => {
    const downloads = [];
    page.on("download", download => downloads.push(download));
    const parent = await qsl(page);
    await openFile(page, parent);
    const received = page.locator("#received-card");
    await expect(received).toBeVisible();

    if (trigger === "click") {
      await received.click();
    } else {
      const qth = page.locator('[data-slot="qth"]');
      await qth.press("End");
      await qth.press("a");
      await expect(qth).toHaveValue("Example Ridgea");
      await expect(received).toBeVisible();
      await expect(page.locator("#replace-dialog")).toBeHidden();
      await page.locator("#view").focus();
      await page.keyboard.press(trigger);
      await page.locator("#replace-discard").click();
    }

    await expect(page.locator("body")).toHaveClass(/\breply-mode\b/);
    await checkActions(page, "Change card");
    await expect(received).toBeHidden();
    await expect(page.locator("#reply-card")).toBeHidden();
    await expect(page.getByLabel("Your callsign")).toHaveValue("K2XYZ");
    await expect(page.getByLabel("Contact callsign")).toHaveValue("W1AW");
    await expect(page.getByLabel("Signal report received")).toHaveValue("59");
    await expect(page.locator('[data-slot="qth"]')).toHaveValue("Example Ridge");
    await expect(page.locator("#qr-dialog[open]")).toHaveCount(0);
    expect(downloads).toHaveLength(0);

    const next = page.waitForEvent("download");
    await page.locator("#send-card").click();
    const sent = [...await readFile(await (await next).path())];
    const result = await page.evaluate(async ({ parent, sent }) => {
      const api = await import("/pkg/scribe_preview.js");
      const core = await api.default();
      // inspect() exposes the frame table. Use the core REF inspector for entry kinds.
      function refs(bytes) {
        const input = core.scribe_in(bytes.length);
        new Uint8Array(core.memory.buffer).set(bytes, input);
        const ptr = core.scribe_refs(bytes.length, 1);
        const length = new DataView(core.memory.buffer).getUint32(ptr, true);
        return JSON.parse(new TextDecoder().decode(new Uint8Array(core.memory.buffer, ptr + 4, length)));
      }
      return { msg: JSON.parse(api.decode_json(Uint8Array.from(sent))).msg, entries: refs(sent).entries, parentId: refs(parent).id4 };
    }, { parent, sent });
    expect(result.msg).toMatchObject({ from: "K2XYZ", to: [{ call: "W1AW" }] });
    expect(result.entries).toEqual([expect.objectContaining({ kind: "ack", target: result.parentId, origin: "W1AW" })]);
    await expect(page.locator("#qr-dialog")).toBeHidden();
    expect(downloads).toHaveLength(1);
  });
}

test("Reply fills the QSL from the station and parent, and card taps focus its fields", async ({ page }) => {
  await openFile(page, await qsl(page));
  await reply(page);
  await checkActions(page, "Change card");
  await expect(page.getByLabel("Your callsign")).toHaveValue("K2XYZ");
  await expect(page.getByLabel("Contact callsign")).toHaveValue("W1AW");
  await expect(page.getByLabel("Signal report received")).toHaveValue("59");
  await expect(page.getByLabel("Signal report sent")).toHaveValue("");
  await expect(page.locator('[data-slot="qth"]')).toHaveValue("Example Ridge");
  await expect(page.locator("#bytes")).toContainText(" · QR max 2.9 KB");

  const ink = page.locator("#picture path").filter({ has: page.locator("title", { hasText: /^W1AW$/ }) });
  await ink.first().click();
  await expect(page.getByLabel("Contact callsign")).toBeFocused();
  await page.locator("#picture svg.recv").click({ position: { x: 2, y: 2 } });
  await expect(page.getByLabel("Signal report sent")).toBeFocused();
});

test("a transport sender and measured report belong to one receipt", async ({ page }) => {
  const bytes = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    return [...api.starter_card(JSON.stringify({ template: 2, slots: { rst_s: "59" } }))];
  });
  await page.evaluate(async data => {
    const { openBytes } = await import(document.querySelector('script[src*="app.js"]').src);
    await openBytes(Uint8Array.from(data), "bulletin", { report: "55", transportSender: "W1AW" });
  }, bytes);
  await reply(page);
  await expect(page.getByLabel("Signal report sent")).toHaveValue("55");
  await expect(page.getByLabel("Contact callsign")).toHaveValue("W1AW");
  await openFile(page, bytes);
  await expect(page.locator("body")).not.toHaveClass(/\breply-mode\b/);
  await expect(page.locator("#change-look")).toHaveText("Change look");
  await reply(page);
  await expect(page.getByLabel("Signal report sent")).toHaveValue("");
  await expect(page.getByLabel("Contact callsign")).toHaveValue("");
});

test("Change card offers valid designs and sends the typed fields and parent reference", async ({ page }) => {
  const parent = await qsl(page);
  await openFile(page, parent);
  await reply(page);
  await page.getByLabel("Signal report sent").fill("56");
  await page.locator("#change-look").click();
  const picker = page.getByRole("dialog", { name: "Choose a card look" });
  await expect(picker.locator("[data-family]")).toHaveCount(1);
  await expect(picker.locator("[data-family]")).toHaveAttribute("data-family", "QSL");
  const ids = await picker.locator("[data-template-id]").evaluateAll(nodes => nodes.map(n => Number(n.dataset.templateId)));
  expect(ids.sort()).toEqual([1, 2, 3, 4]);
  await picker.locator('[data-template-id="1"]').click();
  await picker.getByRole("button", { name: "Use this" }).click();
  await expect(page.locator("body")).toHaveClass(/\breply-mode\b/);
  await expect(page.getByLabel("Signal report sent")).toHaveValue("56");
  const next = page.waitForEvent("download");
  await page.locator("#send-card").click();
  const sent = [...await readFile(await (await next).path())];
  const result = await page.evaluate(async ({ parent, sent }) => {
    const api = await (await import("/core.js")).loadCore();
    const { chunks, msg } = JSON.parse(api.decode_json(Uint8Array.from(sent)));
    const card = chunks.find(c => c.ext_id === 67);
    const { bindHeaderCalls } = await import("/qso-cards.js");
    return { msg, spec: bindHeaderCalls(JSON.parse(api.starter_read(card.data.$hex)), msg), ref: chunks.find(c => c.type === "p")?.data.$hex,
      expected: JSON.parse(api.reply_info(Uint8Array.from(parent))).reply_ref };
  }, { parent, sent });
  expect(result.msg).toMatchObject({ from: "K2XYZ", to: [{ call: "W1AW" }] });
  expect(result.ref).toBe(result.expected);
  expect(result.spec).toMatchObject({ template: 1, slots: { their_call: "W1AW", rst_s: "56", qth: "Example Ridge" } });
});

test("an ICS 213 reply opens Fill form at the reply section", async ({ page }) => {
  const forms = JSON.parse(await readFile(new URL("../../conformance/app-completeness/typed-form.json", import.meta.url)));
  const form = forms.find(f => f.name === "field-report");
  await openFile(page, Buffer.from(form.file_hex, "hex"));
  await reply(page);
  await checkActions(page, "Fill form");
  await page.getByRole("button", { name: "Fill form", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Form data entry" });
  await expect(dialog.getByPlaceholder("Enter a reply")).toBeFocused();
  await expect(dialog.getByLabel(/Subject/)).toHaveValue(/^Re: /);
  await dialog.getByPlaceholder("Enter a reply").fill("Received");
  await dialog.getByRole("button", { name: "Apply form data" }).click();
  await expect(dialog).toBeHidden();
  await checkActions(page, "Fill form");
});

test("a truncated document has no Reply or Received action", async ({ page }) => {
  const parent = await qsl(page);
  await openFile(page, parent);
  await expect(page.locator("#reply-card")).toBeVisible();
  await expect(page.locator("#received-card")).toBeVisible();
  await openFile(page, parent.slice(0, -1), "partial.sbrd");
  await expect(page.locator("#reply-card")).toBeHidden();
  await expect(page.locator("#received-card")).toBeHidden();
});

test("Edit scrubs a transport receipt even without a From", async ({page}) => {
  const bytes = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    const doc = JSON.parse(api.blank(320, 240));
    doc.msg = {subject: "Carried subject"};
    doc.chunks.push({type:"r", ops:[["VCARD", [[19,"W1AW"]]]]});
    doc.caps |= 32;
    const bytes = api.encode(JSON.stringify(doc));
    const {openBytes} = await import(document.querySelector('script[src*="app.js"]').src);
    await openBytes(bytes, "bulletin", {receivedViaTransport: true});
    return [...bytes];
  });
  await page.locator("#mode").click();
  const next = page.waitForEvent("download");
  await page.locator("#save").click();
  const saved = await readFile(await (await next).path());
  const edited = await page.evaluate(async bytes => {
    const api = await (await import("/core.js")).loadCore();
    return JSON.parse(api.decode_json(Uint8Array.from(bytes)));
  }, [...saved]);
  expect(edited.msg).toBeUndefined();
  expect(edited.chunks.some(c => c.type === "r")).toBe(false);
  expect([...saved]).not.toEqual(bytes);
});

test("Customize opens the received design as an unsaved design and keeps its signed original", async ({ page }) => {
  const parent = await page.evaluate(async () => {
    const api = await (await import("/core.js")).loadCore();
    const card = api.starter_card(JSON.stringify({ template: 2, theme: 7, slots: {
      call: "W1AW", their_call: "K2XYZ", grid: "FN31pr", rst_s: "59", greeting: "Field contact",
    } }));
    const doc = JSON.parse(api.decode_json(card));
    doc.msg = {from:"W1AW", subject:"Carried subject"};
    doc.caps |= 32 | 1024 | 16384;
    doc.chunks.splice(1, 0, { type: "p", data: { $hex: "0001020304" } });
    doc.chunks.push({ type: "r", ops: [
      ["META", [[1, "Field day"], [3, "W1AW"]]],
      ["SIG", 1, "W1AW", { $hex: "00".repeat(32) }, { $hex: "00".repeat(64) }],
    ] });
    return [...api.encode(JSON.stringify(doc))];
  });
  await openFile(page, parent);
  await page.locator("#customize").click();
  const warning = page.getByRole("dialog", {name: "Edit a signed document?"});
  await warning.getByRole("button", {name: "Cancel"}).click();
  await expect(page.getByLabel("Your callsign", {exact:true})).toHaveValue("W1AW");
  await page.locator("#customize").click();
  await warning.getByRole("button", {name: "Confirm unsigned edit"}).click();
  await expect(page.locator("#tools")).toBeVisible();
  await expect(page.locator("#reply-card")).toBeHidden();
  const original = page.waitForEvent("download");
  await page.locator("#save-original").click();
  expect(await readFile(await (await original).path())).toEqual(Buffer.from(parent));
  await page.locator("#new").click();
  await page.locator("#replace-cancel").click();
  const download = page.waitForEvent("download");
  await page.locator("#save").click();
  const saved = await readFile(await (await download).path());
  const result = await page.evaluate(async bytes => {
    const api = await (await import("/core.js")).loadCore();
    const decode = b => JSON.parse(api.decode_json(b)).chunks;
    const doc = JSON.parse(api.decode_json(Uint8Array.from(bytes)));
    const chunks = doc.chunks;
    const blank = decode(api.starter_card(JSON.stringify({ template: 2, theme: 7, slots: {rst_s:"59", greeting:"Field contact"}, by_ref: false })));
    return { header: doc.msg ?? null, layoutMatches: JSON.stringify(chunks.filter(c => c.type !== "r")) === JSON.stringify(blank),
      records: chunks.filter(c => c.type === "r").flatMap(c => c.ops) };
  }, [...saved]);
  expect(result).toEqual({ header:null, layoutMatches: true, records: [] });
});

test("Reply asks before replacing edits to the parent", async ({ page }) => {
  await openFile(page, await qsl(page));
  const sent = page.getByLabel("Signal report sent");
  await sent.fill("58");
  await page.locator("#reply-card").click();
  const dialog = page.locator("#replace-dialog");
  await dialog.getByRole("button", { name: "Cancel" }).click();
  await expect(sent).toHaveValue("58");
  await page.locator("#reply-card").click();
  await dialog.locator("#replace-discard").click();
  await expect(page.getByLabel("Signal report received")).toHaveValue("59");
});
