import { gradientFill } from "./fills.js";
import { appendOps, blankDoc, objectOps } from "./model.js";

const radioCards = [
  {
    name: "CQ calling card",
    heading: "CQ  CQ  CQ",
    motif: "waves",
    sky: ["#102c50", "#187c91"],
    fields: [
      ["Station", "YOUR CALL"],
      ["Calling", "Calling any station"],
      ["Frequency and mode", "14.230 MHz  /  SSTV"],
      ["Grid square", "Your grid"],
      ["Invitation", "Reply with your callsign"],
    ],
  },
  {
    name: "Received card",
    heading: "PICTURE RECEIVED",
    motif: "hills",
    sky: ["#352947", "#ad505f"],
    fields: [
      ["Receiving station", "YOUR CALL"],
      ["Heard station", "Their callsign"],
      ["Date and time", "YYYY-MM-DD   HHMM UTC"],
      ["Mode", "SSTV  /  Scottie 1"],
      ["Message", "Thanks for the picture"],
    ],
  },
  {
    name: "Signal report card",
    heading: "SIGNAL REPORT",
    motif: "meter",
    sky: ["#173844", "#23786b"],
    fields: [
      ["Reporting station", "YOUR CALL"],
      ["Other station", "Their callsign"],
      ["Report", "RS 59"],
      ["Frequency and mode", "14.230 MHz  /  USB"],
      ["Notes", "Clear picture and steady signal"],
    ],
  },
];

export const templates = [
  ...radioCards,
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
  if (template.motif) return radioDesign(doc, template, values);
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

function radioDesign(doc, template, values) {
  const add = (x, y, ops) => appendOps(doc, objectOps(x, y, 0, ops));
  const shape = (x, y, paint, op) =>
    add(x, y, [["STROKE", 0], ["FILL", paint], op]);
  const text = (x, y, value, size, color, width = 2) => {
    if (!value) return;
    const fit = Math.max(
      1,
      Math.min(
        size,
        Math.floor((x < 300 ? 320 : 210) / Math.max(1, [...value].length)),
      ),
    );
    add(x, y, [
      ["FONT", size > 28 ? 1 : 0],
      ["WIDTH", width],
      ["TSIZE", fit],
      ["TCOLOR", color],
      ["TEXT", [0, 0], value],
    ]);
  };
  const gradient = gradientFill(
    doc,
    "horizontal",
    ...template.sky,
    [0, 0, 640, 210],
  );
  shape(0, 0, gradient, ["RECT", [0, 0], 640, 210]);
  if (template.motif === "waves") {
    for (const r of [25, 47, 69, 91])
      add(543, 132, [
        ["STROKE", 2],
        ["WIDTH", 3],
        ["FILL", 0],
        ["ARC", [0, 0], r, 566, 402],
      ]);
    add(543, 142, [
      ["STROKE", 2],
      ["WIDTH", 2],
      ["FILL", 0],
      ["USE", 128, [0, 0], 17],
    ]);
  } else if (template.motif === "hills") {
    shape(530, 68, 7, ["CIRCLE", [0, 0], 27]);
    add(0, 0, [
      ["FILL", 4],
      ["STROKE", 0],
      ["MOVE", [325, 210]],
      [
        "POLYGON",
        [
          [422, 120],
          [465, 150],
          [505, 105],
          [626, 210],
        ],
      ],
    ]);
    add(0, 0, [
      ["FILL", 14],
      ["STROKE", 0],
      ["MOVE", [360, 210]],
      [
        "POLYGON",
        [
          [468, 160],
          [494, 168],
          [551, 129],
          [640, 181],
          [640, 210],
        ],
      ],
    ]);
  } else {
    for (let i = 0; i < 7; i++)
      shape(440 + i * 24, 165, i < 5 ? 2 : 8, [
        "RECT",
        [0, -(17 + i * 15)],
        14,
        17 + i * 15,
      ]);
  }
  text(32, 43, template.heading, 19, 2, 3);
  text(30, 128, values[0], 56, 2, 4);
  text(32, 178, values[1], 19, 2);
  for (const [i, x, y] of [
    [2, 32, 249],
    [3, 396, 249],
    [4, 32, 325],
  ]) {
    text(x, y, template.fields[i][0].toUpperCase(), 13, 12, 2);
    text(x, y + 31, values[i], 23, 1, 3);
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
