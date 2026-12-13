import { newDrawingDoc } from "../../app/web/editor-model.mjs";

const magic = Buffer.from("89534352420d0a1a", "hex");
export const emptyFiles = [
  ["zero.sbrd", Buffer.alloc(0)],
  ["magic.sbrd", magic],
  ["undecodable.sbrd", Buffer.concat([magic, Buffer.of(0xff)])],
];

export async function cardFiles(page) {
  const canvas = newDrawingDoc();
  const drawing = structuredClone(canvas);
  drawing.chunks.push({ type: "D", pass: 0, cmode: 0, ops: [["CIRCLE", [60, 60], 20]] });
  const [blank, template, ink] = (await page.evaluate(async ({canvas, drawing}) => {
    const api = await (await import("./core.js")).loadCore();
    const encode = doc => [...api.encode(JSON.stringify(doc))];
    return [encode(canvas), [...api.starter_card(JSON.stringify({template: 7, by_ref: true}))], encode(drawing)];
  }, {canvas, drawing})).map(bytes => Buffer.from(bytes));
  return {
    blank,
    template,
    ink,
    partial: Buffer.concat([ink, Buffer.of(0x44, 0x7f)]),
  };
}

export async function expectEmptyCard(page, expect) {
  await expect(page.locator("#name")).toHaveText("empty card");
  await expect(page.locator("#picture svg.recv")).toBeVisible();
  await expect(page.locator("#picture svg.recv > :not(rect):not(defs)")).toHaveCount(0);
  for (const selector of ["#send-card", "#send-as", "#share", "#export", "#radio-send", "#send-menu button"]) {
    for (const button of await page.locator(selector).all()) await expect(button).toBeDisabled();
  }
  await expect(page.locator("#received-card")).toBeHidden();
  await expect(page.locator("#reply-card")).toBeHidden();
  await expect(page.locator("#status, #warnings")).toHaveText(["", ""]);
  await expect(page.locator("dialog[open]")).toHaveCount(0);
}
