import { test, expect } from "@playwright/test";

test("checks required send fields for each card source", async ({ page }) => {
  await page.goto("/");
  const result = await page.evaluate(async () => {
    const m = await import("/send-check.mjs");
    return {
      template: m.requiredFields({ kind: "template", slots: ["call", "their_call"] }),
      incompleteTemplate: m.requiredFields({ kind: "template", slots: ["call"] }),
      form: m.requiredFields({ kind: "form", form: 1, fields: [{ id: 7, key: "message" }] }),
      custom: m.requiredFields({
        kind: "custom",
        fields: [{ id: "a", required: true }, { id: "b" }, { id: "c", required: true }],
      }),
      empty: m.emptyRequired([
        { name: "their_call", value: " " },
        { name: "call", value: "K4MBD" },
        { name: "message", value: [] },
      ], ["call", "their_call", "message"]),
    };
  });

  expect(result).toEqual({
    template: ["call", "their_call"],
    incompleteTemplate: [],
    form: ["message"],
    custom: ["a", "c"],
    empty: ["their_call", "message"],
  });
});
