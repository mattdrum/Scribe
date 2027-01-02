import {exerciseYagi} from "./animation-mode.mjs";
import {checkFormPaper} from "./form-readability.mjs";
import { test, expect } from "@playwright/test";
import {generateKeyPairSync, sign} from "node:crypto";
import { readFileSync } from "node:fs";
import * as core from "../dist/pkg/scribe_preview.js";
import {
  mesh,
  signed,
  symbol,
  received,
  newerForm,
  decode,
  frame,
} from "./shared-editor-fixtures.js";

import { newDrawingDoc } from "../../app/web/editor-model.mjs";
import { formRecordCodec } from "../../app/web/form-record.mjs";

const fileMagic = Buffer.from("89534352420d0a1a", "hex");
const encode = doc => Buffer.from(core.encode(JSON.stringify(doc)));
const compressed = Buffer.concat([fileMagic, Buffer.from(
  JSON.parse(readFileSync(new URL("../../spec/vectors/v02-header.json", import.meta.url)))
    .find(vector => vector.name === "receive-compressed-canvas").hex, "hex",
)]);

function expectGrammar2(bytes) {
  expect(bytes.subarray(0, 8)).toEqual(fileMagic);
  expect(bytes[8] & 7).toBe(2);
  expect(decode(bytes).grammar).toBe(2);
}

for (const host of ["Pages", "Web", "Desktop", "Android"]) {
  const bundled = host !== "Pages",
    mobile = host === "Android";
  test.describe(host, () => {
    test.use({
      viewport: mobile
        ? { width: 390, height: 844 }
        : { width: 1440, height: 900 },
      ...(mobile
        ? {
            userAgent:
              "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/140.0 Mobile Safari/537.36",
          }
        : {}),
    });
    test.beforeEach(async ({ page }) => {
      if (host === "Desktop" || mobile)
        await page.addInitScript(
          ({ desktop }) => {
            window.__TAURI_INTERNALS__ = {
              invoke: async (name, args) => {
                if (name === "desktop_workspace") return desktop;
                if (name === "save_android_document") {
                  window.savedFile = args.bytes;
                  return true;
                }
                return null;
              },
            };
          },
          { desktop: host === "Desktop" },
        );
      await page.goto(
        bundled ? "http://127.0.0.1:4187/?example=chart_bars" : "/",
      );
      await expect(
        page.locator(bundled ? "#viewport svg" : "#picture svg.recv"),
      ).toBeVisible();
    });
    async function open(page, bytes, name) {
      await page.locator("#file").setInputFiles({
        name,
        mimeType: "application/vnd.scribe",
        buffer: bytes,
      });
      await expect(
        page.locator(bundled ? "#document-title" : "#name"),
      ).toContainText(name);
    }
    async function saved(page, id = "#save") {
      if (mobile) {
        await page.evaluate(() => {
          window.savedFile = null;
        });
        await page.locator(id).click();
        await expect
          .poll(() => page.evaluate(() => Boolean(window.savedFile)))
          .toBe(true);
        return Buffer.from(
          await page.evaluate(() => window.savedFile),
          "base64",
        );
      }
      const pending = page.waitForEvent("download");
      await page.locator(id).click();
      if (id === "#save-new" && !bundled) await page.getByRole("button", { name: "Save copy" }).click();
      return readFileSync(await (await pending).path());
    }
    async function editMode(page) {
      await page.getByRole("button", {name:"Edit", exact:true}).click();
    }
    async function point(page, x, y) {
      const svg = page.locator(bundled ? "#viewport svg" : "#picture svg.recv");
      await svg.scrollIntoViewIfNeeded();
      const b = await svg.boundingBox();
      return { x: b.x + (x * b.width) / 480, y: b.y + (y * b.height) / 300 };
    }
    async function tap(page, x, y) {
      const p = await point(page, x, y);
      await page.mouse.click(p.x, p.y);
    }
    async function set(page, label, value) {
      const box = page.getByLabel(label, { exact: true });
      await box.fill(String(value));
      await box.press("Tab");
    }
    test("New writes grammar 2 and reopening a compressed card preserves its bytes", async ({page}) => {
      if (bundled) await page.goto("http://127.0.0.1:4187/#workspace");
      await page.locator(bundled ? "#newdoc" : "#new").click();
      const blank = await saved(page);
      expectGrammar2(blank);
      expect(decode(blank).canvas).toMatchObject({ w: 800, h: 500 });

      await open(page, compressed, "compressed.sbrd");
      const reopened = await saved(page);
      expectGrammar2(reopened);
      expect(decode(reopened).chunks[0].cmode).toBe(1);
      expect(reopened).toEqual(compressed);
    });

    for (const from of ["W1AW", "K2XYZ", undefined]) {
      test("Edit ownership for disk card from " + (from ?? "unknown"), async ({page}) => {
        await page.evaluate(() => localStorage.setItem("scribe.station.v1", JSON.stringify({ call: "k2xyz" })));
        const doc = newDrawingDoc();
        doc.msg = { subject: "Carried subject", to: [{call:"K2XYZ"}], loc: {grid:"FN31pr"}, ...(from && {from}) };
        doc.caps |= 32 | 16384 | 262144;
        const art = [["TEXT", [10, 30], "W1AW on the air"]];
        doc.chunks[0].ops = art;
        const codec = formRecordCodec(raw => JSON.parse(core.form_info(raw)));
        const form = codec.create(1);
        doc.chunks.push(codec.write(form, new Map([[2, "K2XYZ"], [3, "W1AW"], [7, "Keep the message"]])),
          {type:"p", data:{$hex:"0001020304"}},
          {type:"r", ops:[["GRID", 123, 6], ["GEO", 0, 10, 15, []], ["VCARD", [[19, "W1AW"]]],
            ["META", [[1, "Carried title"]]]]});
        const original = encode(doc);
        await open(page, original, "design.sbrd");
        expect(await saved(page)).toEqual(original);
        await editMode(page);
        const bytes = await saved(page);
        if (from !== "W1AW") { expect(bytes).toEqual(original); return; }
        const edited = decode(bytes);
        expect(edited.msg).toBeUndefined();
        expect(edited.chunks.map(c => c.type)).toEqual(["D", "x"]);
        expect(edited.chunks[0].ops).toEqual(art);
        expect(codec.read(edited.chunks[1]).meta.fields.map(f => [f.id, f.value])).toEqual([[7, "Keep the message"]]);
        expect(await saved(page, "#save-original")).toEqual(original);
      });
    }

    test("a blank stored reference fills from My station on Send while Save keeps the design", async ({page}) => {
      await page.evaluate(() => {
        localStorage.setItem("scribe.station.v1", JSON.stringify({call:"K2XYZ", name:"Rowan", grid:"FN31pr", send:"file"}));
        Object.defineProperty(navigator, "canShare", {value: () => false});
      });
      const doc = decode(core.starter_card(JSON.stringify({template: 2, slots:{greeting:"Field contact"}})));
      // An ordinary custom layer makes this a drawing as well as a bound starter.
      doc.chunks.unshift({type:"D", pass:0, ops:[["TEXT", [10, 30], "Club artwork"]]});
      const design = encode(doc);
      await open(page, design, "local-design.sbrd");
      expect(await saved(page)).toEqual(design);
      const air = decode(await saved(page, bundled ? "#share" : "#export"));
      const slots = JSON.parse(core.starter_read(air.chunks.find(c => c.ext_id === 67).data.$hex)).slots;
      expect(air.msg.from).toBe("K2XYZ");
      expect(slots).toMatchObject({name:"Rowan", grid:"FN31pr"});
      expect(air.chunks[0].ops).toContainEqual(["TEXT", [10, 30], "Club artwork"]);
      expect(await saved(page)).toEqual(design);
    });

    if (!bundled) test("Save as new writes an edited alpha copy as grammar 2", async ({page}) => {
      const alpha = encode({ form: "file", version: 1, caps: 1, libset: 1, chunks: [
        { type: "H", w: 480, h: 300, bg: 2, ops: [] },
        { type: "D", pass: 0, ops: [["MOVE", [20, 20]], ["LINE", [50, 50]]] },
      ] });
      await open(page, alpha, "alpha.sbrd");
      expect(await saved(page)).toEqual(alpha);
      await editMode(page);
      await page.locator("#paper-colour").selectOption("4");
      const copy = await saved(page, "#save-new");
      expectGrammar2(copy);
      expect(decode(copy).canvas.bg).toBe(4);
      expect(await saved(page, "#save-original")).toEqual(alpha);
    });

    test("rotating Yagi interpolates in View and Preview, preserves originals and edits V1 rotation", async ({page}) => {
      const bytes = readFileSync(new URL("../../app/web/examples/model_yagi/model_yagi.sbrd", import.meta.url));
      await open(page, bytes, "model_yagi.sbrd");
      const edited = await exerciseYagi(page, {surface:bundled ? "#viewport svg" : "#picture svg.recv", bytes, save:()=>saved(page)});
      const track = decode(edited).chunks.flatMap(c=>c.ops || []).find(op=>op[0] === "TRACK");
      expect(track[3]).toBe(128 + 2);
      expect(track[4]).toHaveLength(3);
      expect(track[4].at(-1)).toEqual([600,track[4][0][1] - 2048]);
      if (bundled) page.once("dialog", dialog=>dialog.accept());
      await open(page, edited, "reopened.sbrd");
      await editMode(page);
      await expect(page.getByLabel("Rotation angle")).toHaveValue("720");
      await expect(page.getByLabel("Rotation direction")).toHaveValue("-1");
    });
    test("signature inspector pins, replaces and removes station keys", async ({page}) => {
      function stationCard() {
        const {publicKey, privateKey} = generateKeyPairSync("ed25519");
        const doc = decode(signed);
        const record = doc.chunks.pop();
        const unsigned = encode(doc);
        const prefix = unsigned.subarray(unsigned.subarray(0, 8).equals(fileMagic) ? 8 : 0);
        const key = publicKey.export({format:"jwk"}).x;
        record.ops = [["SIG", 1, "W1QTH", {$hex:Buffer.from(key,"base64url").toString("hex")},
          {$hex:sign(null,prefix,privateKey).toString("hex")}]];
        doc.chunks.push(record);
        const bytes = encode(doc);
        expect(frame(bytes).signature.status).toBe("unknown_key");
        return bytes;
      }
      const chip = page.locator(bundled ? "#signature-status" : "#verify");
      const badge = page.locator(bundled ? "#viewport .scribe-verification" : "#picture .scribe-verification").first();
      await open(page, stationCard(), "first.sbrd");
      await expect(chip).toHaveText(/^Signed · unknown key · [0-9a-f:]+$/);
      const unknownPaint = await badge.getAttribute("fill");
      async function change(name) {
        await chip.click();
        await page.getByRole("dialog", {name:"Signing keys"}).getByRole("button", {name,exact:true}).click();
      }
      await change("Pin key");
      await expect(chip).toHaveText("Verified · W1QTH");
      await expect(badge).not.toHaveAttribute("fill", unknownPaint);
      await open(page, stationCard(), "second.sbrd");
      await expect(chip).toHaveText("Key mismatch · W1QTH");
      await change("Replace key");
      await expect(chip).toHaveText("Verified · W1QTH");
      await change("Remove key");
      await expect(chip).toHaveText(/^Signed · unknown key/);
      await expect(badge).toHaveAttribute("fill", unknownPaint);
    });

    test("saves untouched noncanonical and signed receipts, confirms once, retains and restores verified bytes", async ({
      page,
    }) => {
      await open(page, received, "Form binding.sbrd");
      expect(await saved(page)).toEqual(received);
      if (!bundled) {
        expect(await saved(page, "#export")).toEqual(Buffer.concat([fileMagic, received]));
        expect(await saved(page, "#save-new")).toEqual(received);
      } else {
        // Capture the File handed to the OS, without launching a real share.
        await page.evaluate(() => {
          Object.defineProperties(navigator, {
            canShare: { configurable: true, value: () => true },
            share: {
              configurable: true,
              value: async ({ files }) => {
                window.sharedReceipt = Array.from(
                  new Uint8Array(await files[0].arrayBuffer()),
                );
              },
            },
          });
        });
        await page.locator("#share").click();
        await expect
          .poll(() => page.evaluate(() => window.sharedReceipt))
          .toEqual([...fileMagic, ...received]);
      }
      await open(page, signed, "W1QTH.sbrd");
      expect(frame(signed)).toMatchObject({verified:false, signature:{status:"demo_key", intact:true}});
      expect(await saved(page)).toEqual(signed);
      await editMode(page);
      await tap(page, 240, 150);
      for (const accepted of [false, true]) {
        await set(page, "Centre X", 260);
        const dialog = page.getByRole("dialog", {
          name: "Edit a signed document?",
        });
        await expect(dialog).toContainText(
          /invalidates.*signature.*original.*unsigned/i,
        );
        await dialog
          .getByRole("button", {
            name: accepted ? "Confirm unsigned edit" : "Cancel",
            exact: true,
          })
          .click();
        if (!accepted) {
          expect(await saved(page)).toEqual(signed);
          await tap(page, 240, 150);
        }
      }
      const edit = await saved(page);
      expect(frame(edit).verified).toBeNull();
      expect(
        decode(edit)
          .chunks.flatMap((c) => c.ops)
          .some((o) => o[0] === "SIG"),
      ).toBe(false);
      const original = await saved(page, "#save-original");
      expect(original).toEqual(signed);
      expect(frame(original)).toMatchObject({verified:false, signature:{status:"demo_key", intact:true}});
      await page.locator("#undo").click();
      expect(await saved(page)).toEqual(signed);
    });
    test("moves, edits and deletes visible mesh geometry and undoes to the received bytes", async ({
      page,
    }) => {
      await open(page, mesh, "Mesh study.sbrd");
      await editMode(page);
      expect(
        frame(mesh).projections[0].bounds[2] -
          frame(mesh).projections[0].bounds[0],
      ).toBeGreaterThan(50);
      const before = await page
        .locator(bundled ? "#viewport svg" : "#picture svg.recv")
        .innerHTML();
      const a = await point(page, 240, 150),
        b = await point(page, 272, 166);
      await page.mouse.move(a.x, a.y);
      await page.mouse.down();
      await page.mouse.move(b.x, b.y, { steps: 5 });
      await page.mouse.up();
      const moved = await saved(page);
      const projection = decode(moved).chunks[1].ops.find(
        (o) => o[0] === "M3_DRAW",
      );
      expect(projection[2][0]).toBeGreaterThan(240);
      expect(core.svg(moved)).not.toEqual(core.svg(mesh));
      await tap(page, ...projection[2]);
      await set(page, "Vertex X", -80);
      const reshaped = await saved(page);
      expect(
        decode(reshaped).chunks[1].ops.find((o) => o[0] === "M3_MESH")[3][0][0],
      ).toBe(-80);
      expect(core.svg(reshaped)).not.toBe(core.svg(moved));
      await page.locator(bundled ? "#del" : "#delete").click();
      expect(frame(await saved(page)).projections).toHaveLength(0);
      for (const expected of [reshaped, moved, mesh]) {
        await page.locator("#undo").click();
        expect(await saved(page)).toEqual(expected);
      }
      expect(
        await page
          .locator(bundled ? "#viewport svg" : "#picture svg.recv")
          .innerHTML(),
      ).toEqual(before);
    });
    test("Designer previews standalone template fields without changing the file", async ({ page }) => {
      const bytes = readFileSync(new URL("../../scribe/samples/ics213_template.sbrd", import.meta.url));
      await open(page, bytes, "Message template.sbrd");
      const labels = page.locator("#overlay .field-placeholders text");
      await expect(labels).toHaveCount(0);
      await editMode(page);
      await expect(labels).toHaveCount(15);
      await expect(labels.nth(2)).toHaveText("SUBJECT");
      await expect(page.locator("#overlay")).toHaveAttribute("viewBox", "0 0 640 800");
      await expect(page.locator("#picture .field-placeholders, #viewport .field-placeholders")).toHaveCount(0);
      expect(await saved(page)).toEqual(bytes);
      await page.locator("#mode").click();
      await expect(labels).toHaveCount(0);
    });
    test("form fields and actions stay readable in both appearance modes", async ({page}) => {
      for (const mode of ["dark", "light"]) {
        await page.evaluate(mode => {
          const key = "scribe.appearance.v1";
          localStorage.setItem(key, JSON.stringify({mode}));
          window.dispatchEvent(new StorageEvent("storage", {key}));
        }, mode);
        await expect(page.locator("html")).toHaveAttribute("data-mode", mode);
        await checkFormPaper(page);
      }
    });
    test("fills and reopens versioned fields separately from the layout", async ({
      page,
    }) => {
      await open(page, mesh, "Form exercise.sbrd");
      await page
        .getByRole("button", { name: "Fill form data", exact: true })
        .click();
      const dialog = page.getByRole("dialog", { name: "Form data entry" });
      await dialog.getByLabel("Form record").selectOption("new-1");
      await dialog.getByLabel(/Incident Name/).fill("Paper lantern exercise");
      await dialog.getByRole("button", { name: "Apply form data" }).click();
      await expect(dialog).not.toBeVisible();
      await expect(page.locator("#mode")).toHaveText("Edit");
      const data = await saved(page),
        d = decode(data);
      expect(d.chunks.slice(0, 2)).toEqual(decode(mesh).chunks);
      const record = d.chunks.find((c) => c.ext_id === 68);
      expect(record.data.$hex.slice(0, 2)).toBe("01");
      expect(
        JSON.parse(core.form_info(Buffer.from(record.data.$hex, "hex")))
          .fields[0].value,
      ).toBe("Paper lantern exercise");
      if (bundled) page.once("dialog", (d) => d.accept());
      await open(page, data, "Filled.sbrd");
      await page.locator("#fill-form").click();
      await expect(dialog.getByLabel(/Incident Name/)).toHaveValue(
        "Paper lantern exercise",
      );
      const apply = dialog.getByRole("button", { name: "Apply form data" });
      await expect(apply).toBeDisabled();
      const incident = dialog.getByLabel(/Incident Name/);
      await incident.fill("");
      await expect(apply).toBeEnabled();
      await incident.fill("Paper lantern exercise");
      await expect(apply).toBeDisabled();
      await dialog.getByRole("button", { name: "Close" }).click();
      expect(await saved(page)).toEqual(data);
    });
    test("opens a newer form read-only and retains it across an unrelated edit", async ({
      page,
    }) => {
      await open(page, newerForm, "Newer form.sbrd");
      await expect(page.locator("#form-version")).toContainText(
        /revision 2.*newer version.*read-only/i,
      );
      await page.locator("#fill-form").click();
      const dialog = page.getByRole("dialog", { name: "Form data entry" });
      await expect(dialog).toContainText(
        /revision 2.*newer version.*read-only/i,
      );
      await expect(
        dialog.getByRole("button", { name: "Apply form data" }),
      ).toHaveCount(0);
      await dialog.getByRole("button", { name: "Close" }).click();
      expect(await saved(page)).toEqual(newerForm);
      await editMode(page);
      await tap(page, 240, 150);
      await set(page, "Centre X", 260);
      const edit = await saved(page);
      const formFrame = (bytes) => {
        const table = JSON.parse(core.inspect(bytes));
        let offset = table.header_bytes;
        for (const c of table.chunks) {
          if (c.type === "x") return bytes.subarray(offset, offset + c.bytes);
          offset += c.bytes;
        }
      };
      expect(formFrame(edit)).toEqual(formFrame(newerForm));
      expect(frame(edit).projections[0].bounds).not.toEqual(
        frame(newerForm).projections[0].bounds,
      );
    });
    test("edits symbol stroke weight and size independently without changing the definition", async ({
      page,
    }) => {
      await open(page, symbol, "Symbol study.sbrd");
      await editMode(page);
      await tap(page, 240, 150);
      await set(page, "Stroke weight (grid units)", 3);
      const thick = await saved(page),
        styled = decode(thick);
      expect(styled.chunks[1]).toEqual(decode(symbol).chunks[1]);
      expect(styled.chunks[2].ops.find((o) => o[0] === "USE")[3]).toBe(16);
      expect(core.svg(symbol)).toContain(
        'd="M205 150L275 150" fill="none" stroke="#000000" stroke-width="0.5"',
      );
      expect(core.svg(thick)).toContain(
        'd="M205 150L275 150" fill="none" stroke="#000000" stroke-width="3"',
      );
      await set(page, "Symbol size (%)", 150);
      const large = decode(await saved(page));
      expect(large.chunks[2].ops.find((o) => o[0] === "USE")[3]).toBe(24);
      expect(large.chunks[2].ops.find((o) => o[0] === "WIDTH")[1]).toBe(6);
      expect(large.chunks[1]).toEqual(styled.chunks[1]);
    });
  });
}
