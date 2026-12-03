import { appendOps, blankDoc, objectOps } from "./model.js";

export const templates = [
  {
    name: "Business card",
    heading: "CONTACT",
    symbol: 131,
    fields: [
      ["Name", "Alex Morgan"],
      ["Role or callsign", "Radio systems engineer"],
      ["Organization", "Field Radio Club"],
      ["Email", "alex@example.org"],
      ["Website", "example.org"],
    ],
  },
  {
    name: "QSL card",
    heading: "QSL  /  CONTACT REPORT",
    symbol: 129,
    fields: [
      ["Station", "YOUR CALL"],
      ["Contact", "Their callsign"],
      ["Date and time", "YYYY-MM-DD  HHMM UTC"],
      ["Band and mode", "20 m   /   SSB"],
      ["Signal report", "59"],
    ],
  },
  {
    name: "Club-net schedule",
    heading: "ON THE AIR  /  NET SCHEDULE",
    symbol: 128,
    fields: [
      ["Club", "Field Radio Club"],
      ["Net", "Weekly check-in"],
      ["Day and time", "Sunday  1900 local"],
      ["Frequency", "146.520 MHz simplex"],
      ["Net control", "Your callsign"],
    ],
  },
  {
    name: "Repeater card",
    heading: "STATION DIRECTORY",
    symbol: 128,
    fields: [
      ["Repeater", "Club repeater"],
      ["Location", "Site and grid square"],
      ["Output", "146.940 MHz"],
      ["Offset and tone", "-600 kHz   /   100 Hz"],
      ["Contact", "club@example.org"],
    ],
  },
];

export function templateDoc(template, values) {
  const doc = blankDoc(640, 380);
  doc.chunks[0].ops.push(["COLOR", 16, 20, 86, 83], ["COLOR", 17, 27, 45, 58]);
  const accent = 17,
    ink = 18;
  const ops = doc.chunks[1].ops;
  ops.push(["FILL", accent], ["STROKE", 0], ["RECT", [0, 0], 14, 380]);
  function line(x, y, text, size, color) {
    if (!text) return;
    const fit = Math.max(
      1,
      Math.min(size, Math.floor(520 / Math.max(1, [...text].length))),
    );
    appendOps(
      doc,
      objectOps(x, y, 0, [
        ["FONT", size >= 26 ? 1 : 0],
        ["WIDTH", size >= 18 ? 3 : 2],
        ["TSIZE", fit],
        ["TCOLOR", color],
        ["TEXT", [0, 0], text],
      ]),
    );
  }
  line(38, 43, template.heading, 13, accent);
  appendOps(
    doc,
    objectOps(584, 50, 0, [
      ["STROKE", ink],
      ["FILL", 0],
      ["WIDTH", 3],
      ["USE", template.symbol, [0, 0], 20],
    ]),
  );
  line(38, 108, values[0], 36, ink);
  line(40, 148, values[1], 21, accent);
  ops.push(
    ["STROKE", 4],
    ["WIDTH", 2],
    ["MOVE", [38, 177]],
    ["LINE", [600, 177]],
  );
  for (let i = 2; i < template.fields.length; i++) {
    const y = 210 + (i - 2) * 61;
    line(40, y, template.fields[i][0].toUpperCase(), 11, accent);
    line(40, y + 25, values[i], 18, ink);
  }
  return doc;
}

export function templateControls(api, open) {
  const host = document.querySelector("#templates");
  const select = document.createElement("select");
  select.setAttribute("aria-label", "Template");
  select.add(new Option("Choose a template…", ""));
  templates.forEach((item, i) => select.add(new Option(item.name, i)));
  const form = document.createElement("form");
  host.append(select, form);
  select.onchange = () => {
    form.replaceChildren();
    if (select.value === "") return;
    const item = templates[Number(select.value)];
    const inputs = item.fields.map(([name, value]) => {
      const label = document.createElement("label"),
        input = document.createElement("input");
      input.value = value;
      input.maxLength = 80;
      label.append(name, input);
      form.append(label);
      return input;
    });
    const button = document.createElement("button");
    button.textContent = "Create drawing";
    form.append(button);
    form.onsubmit = (event) => {
      event.preventDefault();
      const bytes = api.encode(
        JSON.stringify(
          templateDoc(
            item,
            inputs.map((i) => i.value.trim()),
          ),
        ),
      );
      open(bytes, item.name);
    };
  };
}
