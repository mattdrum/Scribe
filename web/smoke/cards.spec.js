import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

const cards = [
  {
    name: "business-card",
    accent: 12,
    heading: "MORGAN FIELD SERVICES",
    rows: [
      "Alex Morgan",
      "Radio systems engineer",
      "alex@example.org",
      "radio.example.org",
    ],
    detail: "QR",
  },
  {
    name: "qsl-card",
    accent: 14,
    heading: "TWO-WAY CONTACT",
    rows: [
      "K1ABC to W6XYZ",
      "20 m    CW    RST 599",
      "27 JUN 2026    1800 UTC",
      "Thank you for the contact",
    ],
    detail: "Icon",
  },
  {
    name: "club-net",
    accent: 6,
    heading: "RIDGE RADIO CLUB",
    rows: [
      "Weekly check-in",
      "Sunday    1900 local",
      "146.520 MHz    FM simplex",
      "Visitors welcome",
    ],
    detail: "Ellipse",
  },
];

async function canvasPoint(page, x, y) {
  const svg = page.locator("#picture svg.recv");
  const box = await svg.boundingBox();
  return { x: (x * box.width) / 800, y: (y * box.height) / 500 };
}
async function choose(page, name) {
  await page
    .getByRole("button", { name, exact: true })
    .and(page.locator("#tools button"))
    .click();
}
async function tap(page, x, y) {
  const svg = page.locator("#picture svg.recv");
  const position = await canvasPoint(page, x, y);
  if (await page.evaluate(() => navigator.maxTouchPoints > 0))
    await svg.tap({ position });
  else await svg.click({ position });
}
async function draw(page, name, from, to) {
  await choose(page, name);
  const svg = page.locator("#picture svg.recv");
  await svg.dragTo(svg, {
    sourcePosition: await canvasPoint(page, ...from),
    targetPosition: await canvasPoint(page, ...to),
  });
}
async function swatch(page, host, index) {
  await page
    .locator("#" + host + " button")
    .nth(host === "fill" ? index : index - 1)
    .click();
}
async function write(page, text, x, y, size) {
  await choose(page, "Text");
  await page.locator("#label").fill(text);
  await tap(page, x, y);
  // Exercise the selected object's property editor for each line.
  const field = page
    .locator("#props label")
    .filter({ hasText: /^Text size$/ })
    .locator("xpath=following-sibling::input[1]");
  await field.fill(String(size));
  await field.press("Tab");
}
async function reopen(page, info, name, comparePicture = true) {
  const drawing = page.locator("#picture svg.recv");
  const previous = await drawing.innerHTML();
  await page.locator("#filename").fill(name);
  const dl = page.waitForEvent("download");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  const saved = info.outputPath(name + ".sbrd");
  const download = await dl;
  expect(download.suggestedFilename()).toBe(name + ".sbrd");
  await download.saveAs(saved);
  await page.getByRole("button", { name: "New", exact: true }).click();
  const choosing = page.waitForEvent("filechooser");
  await page.getByRole("button", { name: "Open", exact: true }).click();
  await (await choosing).setFiles(saved);
  await expect(page.locator("#name")).toHaveText(name + ".sbrd");
  await expect(page.locator("#bytes")).toHaveText(
    readFileSync(saved).length.toLocaleString("en-US") + " bytes",
  );
  if (comparePicture)
    await expect.poll(() => drawing.innerHTML()).toBe(previous);
  const second = page.waitForEvent("download");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  expect(readFileSync(await (await second).path())).toEqual(
    readFileSync(saved),
  );
  await drawing.evaluate((el) => el.scrollIntoView({ block: "center" }));
  if (await page.locator("#snap").isVisible()) await page.locator("#snap").uncheck();
  await drawing.screenshot({ path: info.outputPath(name + ".png") });
}

for (const card of cards) {
  test(
    "build and reopen " + card.name + " from blank paper",
    async ({ page }, info) => {
      await page.goto("./");
      await expect(page.locator("#bytes")).toContainText("bytes");
      await page.getByRole("button", { name: "New", exact: true }).click();
      await expect(page.locator("#name")).toHaveText("new drawing");
      await swatch(page, "fill", card.accent);
      await swatch(page, "stroke", card.accent);
      await draw(page, "Rect", [30, 32], [770, 104]);
      await swatch(page, "stroke", 2);
      await write(page, card.heading, 56, 83, 27);
      await swatch(page, "stroke", 1);
      await write(page, card.rows[0], 58, 200, 43);
      await write(page, card.rows[1], 60, 260, 24);
      await swatch(page, "stroke", card.accent);
      await draw(page, "Line", [60, 304], [735, 304]);
      await swatch(page, "stroke", 1);
      await write(page, card.rows[2], 60, 360, 18);
      await write(page, card.rows[3], 60, 420, 20);
      if (card.detail === "Ellipse") {
        await swatch(page, "fill", 0);
        await draw(page, "Ellipse", [622, 150], [716, 238]);
        await draw(page, "Arrow", [640, 212], [697, 175]);
      } else {
        await choose(page, card.detail);
        if (card.detail === "QR")
          await page.locator("#label").fill("https://example.org/contact");
        await tap(page, 665, 211);
      }
      await reopen(page, info, card.name);
    },
  );
}

test("build a field signal graphic with a chart, photo, arc and measured line", async ({
  page,
}, info) => {
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  await write(page, "FIELD SIGNAL REPORT", 48, 72, 32);
  await choose(page, "Polyline");
  await tap(page, 48, 192);
  await tap(page, 96, 144);
  await page.locator("#cancel-points").click();
  await expect(page.locator("#tree")).not.toContainText("POLYLINE");
  await swatch(page, "stroke", 14);
  await choose(page, "Polyline");
  for (const pt of [
    [48, 192],
    [110, 192],
    [142, 120],
    [180, 245],
    [214, 165],
    [246, 192],
    [310, 192],
  ])
    await tap(page, ...pt);
  await page.locator("#finish-points").click();
  await expect(page.locator("#tree")).toContainText("POLYLINE");
  await choose(page, "Arc");
  for (const pt of [
    [220, 188],
    [268, 188],
    [220, 142],
  ])
    await tap(page, ...pt);
  await expect(page.locator("#tree")).toContainText("ARC");
  await draw(page, "Dim", [52, 275], [314, 275]);
  await choose(page, "Chart");
  await tap(page, 535, 200);
  await page.getByLabel(/Values for S/).fill("2, 6, 3, 9, 4, 7");
  await page.getByLabel(/Values for S/).press("Tab");
  await expect(page.getByLabel(/Values for S/)).toHaveValue("2, 6, 3, 9, 4, 7");
  const jpeg = await page.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 120;
    canvas.height = 40;
    const g = canvas.getContext("2d");
    g.fillStyle = "#102f48";
    g.fillRect(0, 0, 120, 40);
    for (let i = 0; i < 5; i++) {
      g.fillStyle = "#7ed6ca";
      g.fillRect(12 + i * 20, 31 - i * 5, 12, 4 + i * 5);
    }
    return canvas.toDataURL("image/jpeg").split(",")[1];
  });
  await page.locator("#image-file").setInputFiles({
    name: "levels.jpg",
    mimeType: "image/jpeg",
    buffer: Buffer.from(jpeg, "base64"),
  });
  await page.locator("#bitmap-import summary").click();
  await expect(page.locator("#image-cost")).toContainText("bytes");
  await page.locator("#place-bitmap").click();
  await tap(page, 180, 384);
  const img = page.locator("#picture image").last();
  await expect(img).toHaveAttribute("width", "120");
  await expect(img).toHaveAttribute("height", "40");
  await swatch(page, "stroke", 1);
  await write(page, "Signal levels", 390, 365, 26);
  await write(page, "Six readings in sequence", 390, 408, 16);
  await reopen(page, info, "signal-report");
});

test("build and reopen a waypoint map with three pins and a route", async ({
  page,
}, info) => {
  // Tile delivery and cached fallback have dedicated tests. Keep the route test deterministic.
  await page.route("https://basemap.nationalmap.gov/**", (r) => r.abort());
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  await choose(page, "Pin");
  for (const [name, x, y] of [
    ["Camp", 175, 180],
    ["Ridge", 310, 122],
    ["Lookout", 500, 295],
  ]) {
    await page.locator("#label").fill(name);
    await tap(page, x, y);
  }
  await choose(page, "Path");
  for (const pt of [
    [175, 180],
    [310, 122],
    [500, 295],
  ])
    await tap(page, ...pt);
  await page.locator("#finish-points").click();
  await expect(page.locator("#tree")).toContainText("GEOPATH");
  await write(page, "CLUB SURVEY ROUTE", 48, 475, 27);
  await expect(page.locator("#picture svg path").last()).not.toHaveAttribute(
    "clip-path",
    /.+/,
  );
  await reopen(page, info, "survey-route", false);
  for (const name of ["Camp", "Ridge", "Lookout", "GEOPATH"])
    await expect(page.locator("#tree")).toContainText(name);
});

test.describe("phone", () => {
  test.use({
    viewport: { width: 412, height: 915 },
    hasTouch: true,
    isMobile: true,
  });
  test("make a card with touch drawing, labels and visible Finish", async ({
    page,
  }, info) => {
    await page.goto("./");
    await expect(page.locator("#bytes")).toContainText("bytes");
    await page.locator("#new").click();
    await page.locator("#help summary").click();
    await expect(page.locator("#help ol")).toBeVisible();
    await write(page, "Trail check-in", 72, 130, 38);
    await write(page, "Meet at the east gate", 72, 216, 24);
    await choose(page, "Polyline");
    await tap(page, 80, 320);
    await tap(page, 360, 320);
    await expect(page.locator("#finish-points")).toBeEnabled();
    await page.locator("#finish-points").tap();
    await expect(page.locator("#tree")).toContainText("POLYLINE");
    await reopen(page, info, "trail-check-in");
  });
});

test("edit two graphics through grouping, copying, stacking and history", async ({
  page,
}) => {
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  await swatch(page, "fill", 12);
  await draw(page, "Rect", [96, 144], [208, 240]);
  await draw(page, "Ellipse", [272, 128], [380, 240]);
  await choose(page, "Select");
  const svg = page.locator("#picture svg.recv");
  const picture = () =>
    svg
      .locator("path,polygon,ellipse,circle,image,rect")
      .evaluateAll((els) => els.map((el) => el.outerHTML));
  await page.locator("#snap").uncheck();
  const selectBoth = async () => {
    await tap(page, 150, 192);
    await page.keyboard.down("Shift");
    await tap(page, 320, 192);
    await page.keyboard.up("Shift");
    await expect(page.locator("#overlay .sel")).toHaveCount(2);
  };
  await selectBoth();
  await page.locator("#group").click();
  await expect(page.locator("#overlay .sel")).toHaveCount(1);
  const before = Number(await page.locator("#overlay .sel").getAttribute("x"));
  await page.keyboard.press("ArrowRight");
  await expect(page.locator("#overlay .sel")).toHaveAttribute(
    "x",
    String(before + 8),
  );
  await page.locator("#ungroup").click();
  await selectBoth();
  await page.locator("#symbol").click();
  await expect(page.locator("#tree")).toContainText("SYMDEF");
  // Ignore selection handles when comparing two renderings of equivalent geometry.
  await tap(page, 700, 420);
  const symbolPicture = await picture();
  await page.locator("#undo").click();
  expect(await picture()).toEqual(symbolPicture);
  await page.locator("#redo").click();
  await tap(page, 150, 192);
  await page.locator("#duplicate").click();
  await expect(page.locator("#overlay .sel")).toHaveCount(1);
  const selected = page.locator("#tree .node-line[aria-selected=true]");
  const initial = await selected.getAttribute("data-id");
  await page.locator("#back").click();
  await expect(selected).not.toHaveAttribute("data-id", initial);
  await page.locator("#forward").click();
  await expect(selected).toHaveAttribute("data-id", initial);
  await page.locator("#delete").click();
  expect(await picture()).toEqual(symbolPicture);
  await tap(page, 150, 192);
  const row = selected.locator("..");
  await row.getByRole("button", { name: "hide" }).click();
  await page.locator("#undo").click();
  expect(await picture()).toEqual(symbolPicture);
});

test("drag resize and rotation handles on a rectangle", async ({ page }) => {
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  await draw(page, "Rect", [260, 180], [420, 260]);
  await choose(page, "Select");
  await page.locator("#snap").uncheck();
  const box = page.locator("#overlay .sel");
  const start = Number(await box.getAttribute("width"));
  const handle = page.locator('[data-handle="e"]');
  await handle.scrollIntoViewIfNeeded();
  const first = await handle.boundingBox();
  await page.mouse.move(first.x + first.width / 2, first.y + first.height / 2);
  await page.mouse.down();
  await page.mouse.move(
    first.x + first.width / 2 + 35,
    first.y + first.height / 2,
  );
  await page.mouse.up();
  expect(Number(await box.getAttribute("width"))).toBeGreaterThan(start);
  const rotation = page.locator('[data-handle="rot"]'),
    pivot = await box.boundingBox(),
    top = await rotation.boundingBox();
  const cx = pivot.x + pivot.width / 2,
    cy = pivot.y + pivot.height / 2,
    ry = top.y + top.height / 2;
  await page.mouse.move(top.x + top.width / 2, ry);
  await page.mouse.down();
  await page.mouse.move(cx + cy - ry, cy);
  await page.mouse.up();
  const units = page
    .locator("#props label")
    .filter({ hasText: /^Rotation/ })
    .locator("xpath=following-sibling::input[1]");
  expect(Math.abs(Number(await units.inputValue()) - 256)).toBeLessThan(5);
});

test("paint gradient fills and make three editable radio cards", async ({
  page,
}, info) => {
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  await page
    .getByLabel("Fill style for rectangles and ellipses")
    .selectOption("horizontal");
  await draw(page, "Rect", [80, 80], [480, 260]);
  await expect(page.locator("#picture linearGradient")).toHaveCount(1);
  await page
    .getByLabel("Fill style for rectangles and ellipses")
    .selectOption("radial");
  await page.locator("#apply-fill").click();
  await expect(page.locator("#picture radialGradient")).toHaveCount(1);
  await reopen(page, info, "gradient-study");
  for (const [name, file] of [
    ["CQ calling card", "cq"],
    ["Received card", "received"],
    ["Signal report card", "signal-report-card"],
  ]) {
    await page
      .getByLabel("Template", { exact: true })
      .selectOption({ label: name });
    const fields = page.locator("#templates form input");
    const values =
      file === "cq"
        ? [
            "K1ABC",
            "Calling from the field",
            "14.230 MHz  /  SSTV",
            "FN31",
            "Listening for your reply",
          ]
        : file === "received"
          ? [
              "K1ABC",
              "Received W6XYZ",
              "27 JUN 2026  1800 UTC",
              "Scottie 1",
              "Thanks for the picture",
            ]
          : [
              "K1ABC",
              "Report for W6XYZ",
              "RS 59",
              "14.230 MHz  /  USB",
              "Clear picture and steady signal",
            ];
    for (const [i, value] of values.entries()) await fields.nth(i).fill(value);
    await expect(page.locator("#tools")).toBeHidden();
    await expect(
      page.locator("#picture linearGradient").first(),
    ).toBeAttached();
    await reopen(page, info, file);
  }
});

test("shared star, logo and three radio front panels travel only as references", async ({
  page,
}, info) => {
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  for (const [name, x, y] of [
    ["star", 112, 112],
    ["GitHub", 248, 112],
    ["Icom IC-7300", 164, 290],
    ["Yaesu FT-891", 378, 290],
    ["Baofeng UV-5R", 595, 290],
  ]) {
    await page.locator("#symbol-search").fill(name);
    const symbol = page
      .locator("#libraries button")
      .filter({ hasText: new RegExp("^" + name + "$") });
    await symbol.first().click();
    await tap(page, x, y);
    if (name.includes(" ") && name !== "star") {
      const scale = page.locator("#props input[type=number]").last();
      await scale.fill("42");
      await scale.press("Tab");
    }
  }
  await expect(
    page.locator("#tree .op").filter({ hasText: /^USE$/ }),
  ).toHaveCount(5);
  await expect(
    page.locator("#tree .op").filter({ hasText: /^REQLIB$/ }),
  ).toHaveCount(2);
  await expect(page.locator("#tree")).not.toContainText(/SYMDEF|IMAGE|P_MOVE/);
  await expect(page.locator("#picture svg path")).not.toHaveCount(0);
  await reopen(page, info, "shared-radio-symbols");
  expect(
    readFileSync(info.outputPath("shared-radio-symbols.sbrd")).length,
  ).toBeLessThan(155);
});

for (const edition of [
  { id: "9", title: "KJV", words: "his only begotten Son" },
  { id: "10", title: "WEB", words: "his only born Son" },
]) {
  test(
    "read and reopen " + edition.title + " verses offline",
    async ({ page, context }, info) => {
      await page.goto("./");
      await expect(page.locator("#bytes")).toContainText("bytes");
      await page.locator("#new").click();
      await page.locator("#verse-panel summary").click();
      await page.getByLabel("Translation").selectOption(edition.id);
      await page.getByLabel("Book and passage").fill("John 3:16–18");
      await page.getByRole("button", { name: "Look up passage" }).click();
      await expect(page.locator("#verse-preview")).toContainText(edition.words);
      await page
        .getByRole("button", { name: "Attach passage by reference" })
        .click();
      await page
        .getByRole("button", { name: "Place citation on canvas" })
        .click();
      await tap(page, 90, 180);
      await reopen(page, info, edition.title.toLowerCase() + "-passage");
      await page.reload();
      await expect(page.locator("#bytes")).toContainText("bytes");
      await context.setOffline(true);
      await page
        .locator("#file")
        .setInputFiles(
          info.outputPath(edition.title.toLowerCase() + "-passage.sbrd"),
        );
      await page
        .getByRole("button", {
          name: "Read " + edition.title + " passage (3 verses)",
        })
        .click();
      await expect(page.locator("#verse-preview")).toContainText(edition.words);
      await page.getByLabel("Translation").selectOption(edition.id);
      await page.getByLabel("Book and passage").fill("John 3:36–4:2");
      await page.getByRole("button", { name: "Look up passage" }).click();
      await expect(page.locator("#verse-preview")).toContainText("4:2");
      await page.getByLabel("Book and passage").fill("John 3:18–16");
      await page.getByRole("button", { name: "Look up passage" }).click();
      await expect(page.locator("#verse-preview")).toContainText("endpoints");
    },
  );
}

test("personalize a locked QSO layout, save additions, then unlock the same artwork",async({page},info)=>{
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  const picker=page.getByLabel("Template",{exact:true});
  await expect(picker.locator("optgroup[label='QSO cards'] option",{hasText:"Classic QSL"})).toHaveCount(4);
  await picker.selectOption({label:"Classic QSL (landscape)"});
  const form=page.locator("#templates form");
  await form.getByLabel("Call",{exact:true}).fill("W1AW");
  await form.getByLabel("Grid",{exact:true}).fill("INVALID");
  await expect(page.locator("#save")).toBeDisabled();
  await form.getByLabel("Grid",{exact:true}).fill("FN31pr");
  await form.getByLabel("Theme",{exact:true}).selectOption({label:"Sunset gradient"});
  await form.getByText("Custom colors").click();
  await form.getByLabel("Accent color",{exact:true}).fill("#31887c");
  const preview=page.locator("#picture svg.recv");
  const base=await preview.innerHTML();
  await tap(page,130,150);await page.keyboard.press("Delete");
  expect(await preview.innerHTML()).toBe(base);
  await form.getByLabel("Artwork",{exact:true}).selectOption({label:"star"});
  await form.getByRole("button",{name:"Place on card"}).click();
  await tap(page,500,340);
  expect(await preview.innerHTML()).not.toEqual(base);
  await form.getByRole("button",{name:"Remove last addition"}).click();
  expect(await preview.innerHTML()).toEqual(base);
  await form.getByRole("button",{name:"Place on card"}).click();
  await tap(page,500,340);
  await reopen(page,info,"personalized-qso");
  await expect(page.locator("#tools")).toBeHidden();
  await expect(form.getByLabel("Call",{exact:true})).toHaveValue("W1AW");
  await expect(form.getByLabel("Theme",{exact:true})).toHaveValue("13");
  const before=await preview.innerHTML();
  await form.getByRole("button",{name:"Open template in editor"}).click();
  await expect(page.locator("#tools")).toBeVisible();
  expect(await preview.innerHTML()).toEqual(before);
  await expect(page.locator("#tree")).toContainText("W1AW");
});

test("CQ frequency and grid keep a gutter at desktop and phone widths", async ({page}, info) => {
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator('#samples [data-id="cq-example"]').click();
  const field = page.getByLabel("Frequency and mode", {exact:true});
  const grid = page.getByLabel("Grid square", {exact:true});
  await expect(grid).toHaveValue("FN31");
  for (const viewport of [{width:1280,height:850},{width:393,height:852}]) {
    await page.setViewportSize(viewport);
    for (const text of ["14.230 MHz  /  SSTV", "144.500 MHz simplex / Martin M1 slow-scan television", "W".repeat(80)]) {
      await field.fill(text);
      const bounds = await page.locator("#picture svg path").evaluateAll(paths =>
        paths.map(p=>p.getBBox()).filter(b=>b.y>250 && b.y<281 && b.height>0)
          .sort((a,b)=>a.x-b.x).map(b=>({left:b.x,right:b.x+b.width})));
      expect(bounds).toHaveLength(2);
      expect(bounds[1].left-bounds[0].right).toBeGreaterThanOrEqual(20);
      expect(bounds[1].right).toBeLessThan(640);
    }
  }
  await field.fill("14.230 MHz  /  SSTV");
  await page.setViewportSize({width:1280,height:850});
  await page.locator("#picture svg.recv").screenshot({path:info.outputPath("cq-spacing.png")});
});

test("flags in the shared library, locked backgrounds and portable fades",async({page},info)=>{
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.getByLabel("Template",{exact:true}).selectOption({label:"CQ calling card"});
  const flag=page.getByLabel("Background flag",{exact:true});
  await expect(flag.locator("option")).toHaveCount(315);
  await page.getByLabel("Station",{exact:true}).fill("VE3ABC");
  await page.getByLabel("Calling",{exact:true}).fill("Calling from Ontario");
  await page.getByLabel("Grid square",{exact:true}).fill("FN03");
  await flag.selectOption({label:"Canada flag"});
  await page.getByLabel("Flag opacity (%)",{exact:true}).fill("45");
  await page.getByLabel("Flag opacity style").selectOption("1");
  await page.getByLabel("Flag end opacity (%)").fill("10");
  await expect(page.locator("#picture svg clipPath").first()).toBeAttached();
  await reopen(page,info,"canada-cq");
  expect(readFileSync(info.outputPath("canada-cq.sbrd")).length).toBeLessThan(180);
  await expect(flag.locator("option:checked")).toHaveText("Canada flag");
  await expect(page.getByLabel("Flag opacity style")).toHaveValue("1");
  await expect(page.getByLabel("Flag end opacity (%)")).toHaveValue("10");
  const svg=page.locator("#picture svg.recv"), before=await svg.innerHTML();
  await page.getByRole("button",{name:"Open template in editor"}).click();
  expect(await svg.innerHTML()).toEqual(before);
  await page.locator("#new").click();
  await page.locator("#symbol-search").fill("Japan flag");
  await page.locator("#libraries").getByRole("button",{name:"Japan flag",exact:true}).click();
  await tap(page,400,245);
  await expect(page.locator("#tree")).toContainText("REQLIB");
  await page.locator("#object-alpha").fill("45");
  await page.getByRole("button",{name:"Apply opacity to selection"}).click();
  await expect(page.locator("#tree")).toContainText("ALPHA");
  await page.locator("#object-fade summary").click();
  await page.getByLabel("Gradient direction",{exact:true}).selectOption("radial");
  await page.getByRole("button",{name:"Apply object gradient"}).click();
  await expect(page.locator("#picture svg mask").first()).toBeAttached();
  await reopen(page,info,"japan-fade");
  expect(readFileSync(info.outputPath("japan-fade.sbrd")).length).toBeLessThan(180);
});

test("state flag backgrounds and symbols round-trip as shared references", async ({ page }, info) => {
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.getByLabel("Template", {exact: true}).selectOption({label: "CQ calling card"});
  const flag = page.getByLabel("Background flag", {exact: true});
  await expect(flag.locator('optgroup[label="U.S. states"] option')).toHaveCount(51);
  await flag.selectOption({label: "Oregon state flag (reverse)"});
  await page.getByLabel("Flag opacity style").selectOption("3");
  await reopen(page, info, "oregon-reverse-cq");
  await expect(flag.locator("option:checked")).toHaveText("Oregon state flag (reverse)");
  expect(readFileSync(info.outputPath("oregon-reverse-cq.sbrd")).length).toBeLessThan(180);
  const svg = page.locator("#picture svg.recv"), locked = await svg.innerHTML();
  await page.getByRole("button", {name: "Open template in editor"}).click();
  expect(await svg.innerHTML()).toEqual(locked);

  await page.locator("#new").click();
  await page.locator("#symbol-search").fill("Ohio flag");
  await page.locator("#libraries").getByRole("button", {name: "Ohio state flag", exact: true}).click();
  await tap(page, 400, 250);
  await reopen(page, info, "ohio-symbol");
  expect(readFileSync(info.outputPath("ohio-symbol.sbrd")).length).toBeLessThan(120);
});

test("gradient stop opacity and whole-object opacity survive reopening",async({page},info)=>{
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  await page.locator("#fill-mode").selectOption("horizontal");
  await page.getByLabel("First stop opacity (%)").fill("0");
  await page.getByLabel("Last stop opacity (%)").fill("80");
  await page.locator("#object-alpha").fill("50");
  await draw(page,"Rect",[130,120],[600,360]);
  const stops=page.locator("#picture linearGradient stop");
  await expect(stops.first()).toHaveAttribute("stop-opacity","0");
  expect(Number(await stops.last().getAttribute("stop-opacity"))).toBeCloseTo(.4,2);
  await reopen(page,info,"opacity-stops");
});

test("color gradients tint a photo and remain attached when it moves",async({page},info)=>{
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.locator("#new").click();
  const png=Buffer.from(await page.evaluate(()=>{
    const canvas=document.createElement("canvas");canvas.width=64;canvas.height=32;
    const context=canvas.getContext("2d");context.fillStyle="#587c1c";context.fillRect(0,0,50,32);
    return canvas.toDataURL("image/png").split(",")[1];
  }),"base64");
  await page.locator("#bitmap-import summary").click();
  await page.locator("#image-file").setInputFiles({name:"stamp.png",mimeType:"image/png",buffer:png});
  await page.locator("#place-bitmap").click();await tap(page,250,180);
  await expect(page.locator("#picture svg image")).toHaveCount(1);
  await page.locator("#object-fade summary").click();
  await page.getByLabel("Apply gradient to",{exact:true}).selectOption("color");
  await page.locator("#effect-end").fill("80");
  await page.getByRole("button",{name:"Apply object gradient"}).click();
  await expect(page.locator("#picture svg mask image")).toHaveCount(1);
  const gradient=page.locator("#picture linearGradient").first();
  const x=Number(await gradient.getAttribute("x1"));
  await page.locator("#props label").filter({hasText:/^X$/}).locator("input").fill("35");
  await page.locator("#props label").filter({hasText:/^X$/}).locator("input").press("Tab");
  expect(Number(await gradient.getAttribute("x1"))).toBe(x+35);
  await reopen(page,info,"tinted-bitmap");
});

test("a slow opening sample cannot replace a personalized template",async({page})=>{
  let release;
  const gate=new Promise(resolve=>release=resolve);
  await page.route("**/samples/qsl.sbrd",async route=>{await gate;await route.continue();});
  const started=page.waitForRequest("**/samples/qsl.sbrd");
  await page.goto("./");await started;
  await page.getByLabel("Template",{exact:true}).selectOption({label:"Business card"});
  await page.getByLabel("Name",{exact:true}).fill("Field Station");
  const completed=page.waitForResponse("**/samples/qsl.sbrd");
  release();await completed;
  await expect(page.locator("#name")).toHaveText("Business card");
  await expect(page.getByLabel("Name",{exact:true})).toHaveValue("Field Station");
  await expect(page.locator("#tools")).toBeHidden();
});

async function placeShared(page, query, name, x, y, scale) {
  await page.locator("#symbol-search").fill(query);
  await page.locator("#libraries").getByRole("button", {name, exact:true}).click();
  await tap(page, x, y);
  const field = page.locator("#props label").filter({hasText:"Symbol scale"}).locator("xpath=following-sibling::input[1]");
  await field.fill(String(scale));
  await field.press("Tab");
}

for (const project of ["station-chain", "summit-qso", "pico-parts"]) {
  test("build shared library " + project + " from scratch", async ({page}, info) => {
    await page.goto("./");
    await expect(page.locator("#bytes")).toContainText("bytes");
    await page.locator("#new").click();
    await page.locator("#snap").uncheck();
    await swatch(page, "stroke", 14);
    await swatch(page, "fill", 14);
    await page.getByLabel("Fill style for rectangles and ellipses").selectOption("horizontal");
    await draw(page, "Rect", [0,0], [799,90]);
    await swatch(page, "stroke", 2);
    const heading = {"station-chain":"PORTABLE STATION", "summit-qso":"SUMMIT CONTACT", "pico-parts":"PICO PROJECT PARTS"};
    await write(page, heading[project], 36, 62, 36);
    await swatch(page, "stroke", 14);
    if (project === "station-chain") {
      await write(page,"Power and RF connections",38,137,22);
      await draw(page,"Line",[180,255],[340,255]);
      await draw(page,"Line",[458,255],[550,255]);
      await draw(page,"Line",[550,255],[550,279]);
      await draw(page,"Line",[550,279],[672,279]);
      await placeShared(page,"RS35M","Astron RS-35M",125,255,29);
      await placeShared(page,"Icom 705","Icom IC-705",400,255,32);
      await placeShared(page,"dipole","Dipole",672,255,28);
      await write(page,"13.8 V DC",202,237,16);
      await write(page,"50 ohm coax",473,237,16);
      await write(page,"POWER SUPPLY",53,379,19);
      await write(page,"TRANSCEIVER",324,379,19);
      await write(page,"ANTENNA",623,379,19);
    } else if (project === "summit-qso") {
      await placeShared(page,"Summit badge","Summit badge",145,245,76);
      await placeShared(page,"Laurel sprig","Laurel sprig",134,355,29);
      await write(page,"K1ABC",303,208,60);
      await write(page,"Two-way QSO with W6XYZ",305,270,20);
      await placeShared(page,"Diamond divider","Diamond divider",509,307,78);
      await write(page,"20 m   SSB   RS 59",307,370,22);
      await write(page,"73 from the summit",308,420,21);
    } else {
      await write(page,"Field controller assembly",40,143,25);
      await placeShared(page,"Pico board","Raspberry Pi Pico board",140,266,36);
      await placeShared(page,"Pico enclosure","Pico printed enclosure",405,266,35);
      await placeShared(page,"PL259","PL-259 plug",666,266,34);
      await write(page,"Pico board",65,367,24);
      await write(page,"Printed case",315,367,24);
      await write(page,"Cable plug",586,367,21);
      await write(page,"Select a part for its model, drawing or matching connector.",42,454,16);
    }
    await expect(page.locator("#tree")).not.toContainText(/SYMDEF|IMAGE/);
    await reopen(page,info,project);
    if (project === "pico-parts") {
      await choose(page,"Select");
      await tap(page,666,266);
      await expect(page.locator("#props")).toContainText("83-1SP");
      await expect(page.locator("#props").getByRole("link",{name:"Manufacturer drawing"})).toHaveAttribute("href", /4065788636/);
      await page.locator("#props").getByRole("button",{name:"Mates with · SO-239 socket"}).click();
      await expect(page.locator("#libraries").getByRole("button",{name:"SO-239 socket"})).toBeVisible();
    }
  });
}

test("find equipment by alias in locked templates and restore the shared panel", async ({page},info)=>{
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
  await page.getByLabel("Template",{exact:true}).selectOption({label:"Classic QSL (landscape)"});
  const form = page.locator("#templates form");
  const search = form.getByLabel("Find artwork or equipment");
  for (const query of ["IC7300","IC-7300","Icom 7300"]) {
    await search.fill(query);
    await expect(form.getByLabel("Artwork",{exact:true}).locator("option[value='16384']")).toHaveText("Icom IC-7300");
  }
  await search.fill("TS590SG");
  await form.getByRole("button",{name:"Place on card"}).click();
  await tap(page,500,340);
  await reopen(page,info,"template-shared-equipment");
  await form.getByRole("button",{name:"Open template in editor"}).click();
  await expect(page.locator("#inventory")).toContainText("Kenwood TS-590SG");
});
