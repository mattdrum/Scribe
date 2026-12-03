import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

async function download(page, name) {
  const pending = page.waitForEvent("download");
  await page.getByRole("button", { name, exact: true }).click();
  return readFileSync(await (await pending).path());
}
async function open(page, buffer, name = "card.sbrd") {
  await page
    .locator("#file")
    .setInputFiles({ name, mimeType: "application/octet-stream", buffer });
  await expect(page.locator("#name")).toHaveText(name);
}
async function ready(page) {
  await page.goto("./");
  await expect(page.locator("#bytes")).toContainText("bytes");
}
test("compact business card links survive theme changes, save, reopen and unlock", async ({
  page,
}) => {
  await ready(page);
  await page
    .getByLabel("Template", { exact: true })
    .selectOption({ label: "Business card" });
  await page.getByLabel("Name", { exact: true }).fill("Maya Chen");
  await page.getByText("Add a link", { exact: true }).click();
  for (const [service, input] of [
    ["QRZ callsign", "W7MAY"],
    ["X", "@fieldday"],
    ["YouTube channel", "@radioclub"],
    ["Wikipedia (English)", "Amateur radio"],
    ["Amazon US product", "B000123456"],
  ]) {
    await page.getByLabel("Link service").selectOption({ label: service });
    await page.getByLabel("Link or handle").fill(input);
    await page.getByRole("button", { name: "Add link", exact: true }).click();
  }
  await page.getByLabel("Theme", { exact: true }).selectOption({ index: 1 });
  const bytes = await download(page, "Save");
  await open(page, bytes);
  await expect(page.getByLabel("Template", { exact: true })).toHaveValue("2-4");
  const targets = await page
    .locator("#record-list a")
    .evaluateAll((as) => as.map((a) => a.href));
  expect(targets).toEqual([
    "https://www.qrz.com/db/W7MAY",
    "https://x.com/fieldday",
    "https://www.youtube.com/@radioclub",
    "https://en.wikipedia.org/wiki/Amateur_radio",
    "https://www.amazon.com/dp/B000123456",
  ]);
  const contact = (await download(page, "Download contacts (.vcf)")).toString();
  expect(contact).toContain("FN:Maya Chen\r\n");
  for (const target of targets)
    expect(contact).toContain("URL:" + target + "\r\n");
  const doc = await page.evaluate(
    async (bytes) => {
      const api = await import("./pkg/scribe_preview.js");
      return JSON.parse(api.decode_json(new Uint8Array(bytes)));
    },
    [...bytes],
  );
  expect(
    doc.chunks
      .filter((c) => c.type === "r")
      .flatMap((c) => c.ops)
      .flatMap((op) => op[1]),
  ).toContainEqual([107, "W7MAY"]);
  await page.getByRole("button", { name: "Open template in editor" }).click();
  expect((await download(page, "Download contacts (.vcf)")).toString()).toBe(
    contact,
  );
});
test("calendar and contact exports preserve UTC, link ownership and imported records", async ({
  page,
}) => {
  await ready(page);
  await page.locator("#new").click();
  await page.getByText("Add a calendar event", { exact: true }).click();
  await page.getByLabel("Event title").fill("Field day, evening");
  await page.getByLabel("Start (UTC)").fill("2027-06-26T19:30");
  await page.locator("#event-form [name=repeat]").selectOption("10080");
  await page
    .getByLabel("Event link (optional)")
    .fill("https://www.qrz.com/db/K1ABC?ref=club#net");
  await page.getByRole("button", { name: "Add event", exact: true }).click();
  await page.getByText("Add a contact", { exact: true }).click();
  await page.getByLabel("Contact name").fill("Sam Stone");
  await page.getByRole("button", { name: "Add contact", exact: true }).click();
  await page.getByText("Add a link", { exact: true }).click();
  await page.getByLabel("Attach link to").selectOption({ label: "Sam Stone" });
  await page.getByLabel("Link or handle").fill("https://github.com/station");
  await page.getByRole("button", { name: "Add link", exact: true }).click();
  await page.getByLabel("Attach link to").selectOption({ label: "This card" });
  await page.getByLabel("Link or handle").fill("webcal://example.org/club.ics");
  await page.getByRole("button", { name: "Add link", exact: true }).click();
  await open(page, await download(page, "Save"));
  const event = (await download(page, "Download calendar (.ics)")).toString();
  expect(event).toContain("DTSTART:20270626T193000Z\r\n");
  expect(event).toContain("DTEND:20270626T203000Z\r\n");
  expect(event).toContain("RRULE:FREQ=WEEKLY;INTERVAL=1");
  expect(event).toContain("SUMMARY:Field day\\, evening");
  expect(event).toContain("URL:https://www.qrz.com/db/K1ABC?ref=club#net");
  const feed = page.locator(".record-row").filter({
    has: page.getByRole("link", {
      name: "webcal://example.org/club.ics",
      exact: true,
    }),
  });
  const shortcut = page.waitForEvent("download");
  await feed.getByRole("button", { name: "Save link" }).click();
  expect(readFileSync(await (await shortcut).path(), "utf8")).toContain(
    "URL=webcal://example.org/club.ics",
  );
  const csv = (await download(page, "Download schedule (.csv)")).toString();
  expect(csv).toContain('"Field day, evening"');
  const contact = (await download(page, "Download contacts (.vcf)")).toString();
  expect(contact).toContain("URL:https://github.com/station");
  expect(contact).not.toContain("qrz.com");
  await open(
    page,
    readFileSync("../samples/gallery/vcard_card/vcard_card.sbrd"),
    "legacy.sbrd",
  );
  expect(
    (await download(page, "Download contacts (.vcf)")).toString(),
  ).toContain("X-CALLSIGN:K4MBD");
  await open(
    page,
    readFileSync("../samples/gallery/schedule_card/schedule_card.sbrd"),
    "net.sbrd",
  );
  expect(
    (await download(page, "Download calendar (.ics)")).toString(),
  ).toContain("BEGIN:VEVENT");
  await open(
    page,
    readFileSync("../samples/gallery/contest_log/contest_log.sbrd"),
    "log.sbrd",
  );
  const log = (await download(page, "Download QSO log (.adi)")).toString();
  expect(log).toContain("<CALL:4>W1AW");
  expect(log).toContain("<FREQ:6>14.074");
  expect(log).toContain("<MODE:3>FT8");
});

test("parts, dealer, model, manual-page and reference links round-trip through a card", async ({
  page,
}) => {
  await ready(page);
  await page
    .getByLabel("Template", { exact: true })
    .selectOption({ label: "Business card" });
  await page.getByText("Add a link", { exact: true }).click();
  const select = page.getByLabel("Link service");
  const examples = [
    [
      "Mouser part lookup",
      "595-NE555P",
      "",
      "https://www.mouser.com/c/?q=595-NE555P",
    ],
    [
      "Newark order code",
      "17AH9212",
      "",
      "https://www.newark.com/w/search?st=17AH9212",
    ],
    ["McMaster-Carr", "91251A540", "", "https://www.mcmaster.com/91251A540"],
    [
      "Ham Radio Outlet (HRO)",
      "71-002065",
      "",
      "https://www.hamradio.com/detail.cfm?pid=71-002065",
    ],
    ["Thingiverse", "763622", "", "https://www.thingiverse.com/thing:763622"],
    [
      "Texas Instruments datasheets",
      "ne555.pdf?ref=A%2FB#zoom=150&page=2",
      "12",
      "https://www.ti.com/lit/ds/symlink/ne555.pdf?ref=A%2FB#page=12&zoom=150",
    ],
    [
      "ManualsLib",
      "1106166/Icom-Ic-7300.html?page=2&lang=en#manual",
      "42",
      "https://www.manualslib.com/manual/1106166/Icom-Ic-7300.html?page=42&lang=en#manual",
    ],
    [
      "RadioReference trunked system",
      "1",
      "",
      "https://www.radioreference.com/db/sid/1",
    ],
    [
      "RadioReference Wiki",
      "Trunking Basics#Types",
      "",
      "https://wiki.radioreference.com/index.php/Trunking_Basics#Types",
    ],
    ["Parks on the Air", "US-0001", "", "https://pota.app/#/park/US-0001"],
  ];
  for (const [label, value, pageNumber] of examples) {
    await select.selectOption({ label });
    await page.getByLabel("Link or handle").fill(value);
    await page.getByLabel("Manual page (optional)").fill(pageNumber);
    await page.getByRole("button", { name: "Add link", exact: true }).click();
    await expect(page.locator("#record-status")).toBeEmpty();
  }
  await open(page, await download(page, "Save"));
  const urls = examples.map(([, , , url]) => url);
  expect(
    await page
      .locator("#record-list a")
      .evaluateAll((as) => as.map((a) => a.getAttribute("href"))),
  ).toEqual(urls);
  const file = (await download(page, "Download contacts (.vcf)"))
    .toString()
    .replace(/\r\n /g, "");
  for (const url of urls) expect(file).toContain("URL:" + url + "\r\n");
  const report = await page.evaluate(async () => {
    const { linkFields } = await import("./card-records.js");
    const entries = await fetch("link-prefixes-v1.json").then((r) => r.json()),
      links = linkFields(entries);
    return {
      lost: entries.filter(([id, , prefix]) => {
        const url = prefix + "123";
        const pair = links.pack("SCHED", url);
        return (
          pair[0] !== 2 * Math.min(id, 95) + 1 ||
          links.read("SCHED", [pair])[0]?.url !== url
        );
      }),
      invalid: links.read("VCARD", [
        [193, "private"],
        [191, "00:x"],
        [191, "123456:x"],
      ]),
    };
  });
  expect(report).toEqual({ lost: [], invalid: [] });
});
