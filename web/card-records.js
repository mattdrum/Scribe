import { downloadBytes } from "./core.js";

const utf8 = new TextEncoder();
const extendedIndex = 95;
const extendedKey = 2 * extendedIndex + 1;
const literalKey = { META: 17, VCARD: 13, SCHED: 15 };
const fields = {
  name: 1,
  organization: 5,
  title: 7,
  phone: 9,
  email: 11,
  call: 19,
};
const modes =
  "CW SSB USB LSB AM FM RTTY PSK31 FT8 FT4 JS8 SSTV OLIVIA MFSK DIGITALVOICE PKT VARA ARDOP PACTOR M17 DSTAR DMR C4FM FSQ JT65 WSPR MSK144 Q65 HELL THOR SCRIBE DATA".split(
    " ",
  );

function safeUrl(value) {
  if (
    typeof value !== "string" ||
    /[\s\\\x00-\x1f\x7f]/u.test(value) ||
    !/^(https?|webcal):\/\//i.test(value)
  )
    return null;
  try {
    const url = new URL(value);
    return url.hostname && !url.username && !url.password ? value : null;
  } catch {
    return null;
  }
}

// Replace just the page parameter so existing percent escapes and zoom settings survive.
function pageParameter(parameters, page) {
  const rest = parameters
    .split("&")
    .filter((part) => part && !/^page=/i.test(part));
  return ["page=" + page, ...rest].join("&");
}

export function manualPageUrl(value, page) {
  if (!page) return value;
  if (!/^[1-9]\d*$/.test(page) || !Number.isSafeInteger(Number(page)))
    throw Error("Enter a whole page number starting at 1.");
  if (!safeUrl(value)) throw Error("Enter a valid manual URL.");
  const parsed = new URL(value);
  const hashAt = value.indexOf("#");
  const base = hashAt < 0 ? value : value.slice(0, hashAt);
  const fragment = hashAt < 0 ? "" : value.slice(hashAt + 1);
  if (
    parsed.hostname === "www.manualslib.com" &&
    parsed.pathname.startsWith("/manual/")
  ) {
    const queryAt = base.indexOf("?");
    const path = queryAt < 0 ? base : base.slice(0, queryAt);
    const query = queryAt < 0 ? "" : base.slice(queryAt + 1);
    return (
      path + "?" + pageParameter(query, page) + "#" + (fragment || "manual")
    );
  }
  // PDF downloads can use an extensionless URL. Page selection is explicit.
  if (
    !["http:", "https:"].includes(parsed.protocol) ||
    (parsed.hostname === "www.icomjapan.com" &&
      parsed.pathname.startsWith("/support/manual/"))
  )
    throw Error(
      "For a page number, paste the PDF download URL or a ManualsLib manual page.",
    );
  const options = fragment
    .split("&")
    .filter((part) => part.includes("=") && !/^nameddest=/i.test(part))
    .join("&");
  return base + "#" + pageParameter(options, page);
}

export function linkFields(entries) {
  const longest = [...entries].sort((a, b) => b[2].length - a[2].length);
  const byIndex = new Map(
    entries.map(([index, label, prefix]) => [index, { label, prefix }]),
  );
  return {
    pack(type, value) {
      if (!safeUrl(value))
        throw Error("Enter an HTTP, HTTPS or webcal link with a host.");
      const match = longest.find(
        ([, , prefix]) =>
          value.startsWith(prefix) && value.length > prefix.length,
      );
      if (!match) return [literalKey[type], value];
      const [index, , prefix] = match;
      const suffix = value.slice(prefix.length);
      return index < extendedIndex
        ? [2 * index + 1, suffix]
        : [extendedKey, index - extendedIndex + ":" + suffix];
    },
    read(type, pairs) {
      return pairs.flatMap(([key, value], index) => {
        if (typeof value !== "string") return [];
        let entry;
        if (key === extendedKey) {
          const service = /^(0|[1-9]\d*):/.exec(value);
          if (!service) return [];
          entry = byIndex.get(extendedIndex + Number(service[1]));
          value = value.slice(service[0].length);
        } else if (key < extendedKey) {
          entry = byIndex.get((key - 1) / 2);
        }
        if (!entry && key !== literalKey[type]) return [];
        const url = safeUrl((entry?.prefix || "") + value);
        return url ? [{ url, label: entry?.label || "Website", index }] : [];
      });
    },
  };
}

// RFC 6350 and RFC 5545 use CRLF and folded lines of at most 75 octets.
function linesText(lines) {
  return (
    lines
      .map((line) => {
        let out = "",
          width = 0;
        for (const char of line) {
          const size = utf8.encode(char).length;
          if (width + size > 75) {
            out += "\r\n ";
            width = 1;
          }
          out += char;
          width += size;
        }
        return out;
      })
      .join("\r\n") + "\r\n"
  );
}
function escapeText(value) {
  return String(value)
    .replace(/\\/g, "\\\\")
    .replace(/\r\n|[\r\n]/g, "\\n")
    .replace(/;/g, "\\;")
    .replace(/,/g, "\\,")
    .replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/g, "");
}
function maidenhead(packed) {
  let n = packed % 8 || 8,
    value = Math.floor(packed / 8),
    result = "";
  for (let i = n - 1; i >= 0; i--) {
    const radix = [18, 18, 10, 10, 24, 24, 10, 10][i];
    const d = value % radix;
    result =
      String.fromCharCode((radix === 10 ? 48 : radix === 18 ? 65 : 97) + d) +
      result;
    value = Math.floor(value / radix);
  }
  return result;
}
function contactFile(pairs, urls) {
  const v = new Map(pairs);
  const lines = [
    "BEGIN:VCARD",
    "VERSION:4.0",
    "FN:" +
      escapeText(v.get(1) || v.get(19) || v.get(5) || v.get(11) || "Contact"),
  ];
  for (const [key, prop] of [
    [3, "N"],
    [5, "ORG"],
    [7, "TITLE"],
    [9, "TEL;VALUE=text"],
    [11, "EMAIL"],
    [15, "ADR"],
    [17, "NOTE"],
    [19, "X-CALLSIGN"],
    [23, "TZ"],
  ]) {
    if (!v.has(key)) continue;
    let text = escapeText(v.get(key));
    if (prop === "N" || prop === "ADR") {
      const parts = String(v.get(key)).split(";");
      if (prop === "ADR" && parts.length === 1) parts.unshift("", "");
      const count = prop === "N" ? 5 : 7;
      while (parts.length < count) parts.push("");
      text = parts
        .slice(0, count - 1)
        .concat(parts.slice(count - 1).join(";"))
        .map(escapeText)
        .join(";");
    }
    lines.push(prop + ":" + text);
  }
  if (v.has(20)) lines.push("X-MAIDENHEAD:" + maidenhead(v.get(20)));
  for (const url of new Set(urls)) lines.push("URL:" + url);
  return linesText([...lines, "END:VCARD"]);
}

export function businessContact(spec) {
  if (spec?.pack_id !== 2 || spec.template !== 4) return null;
  const { call, name, qth, tagline, message } = spec.slots;
  const website =
    message &&
    safeUrl(message.includes("://") ? message : "https://" + message);
  return [
    [1, call],
    [7, name],
    [5, qth],
    [11, tagline],
    [13, website],
  ].filter(([, v]) => v);
}
function stamp(ms) {
  const date = new Date(ms);
  if (
    !Number.isFinite(date.getTime()) ||
    date.getUTCFullYear() < 1 ||
    date.getUTCFullYear() > 9999
  )
    throw Error("This event date is outside the calendar export range.");
  return date.toISOString().slice(0, 19).replace(/[-:]/g, "") + "Z";
}
function eventData(op, row, rowIndex, links) {
  const v = new Map(row);
  const start = (op[2] + (v.get(0) || 0)) * 60000;
  return {
    start,
    schedule: op[1],
    rowIndex,
    duration: v.get(2) || 0,
    repeat: v.get(10) || 0,
    title: v.get(9) || v.get(13) || "Radio event",
    frequency: v.get(4),
    mode: modes[v.get(6)],
    net: v.get(13),
    urls: links.read("SCHED", row).map((l) => l.url),
  };
}
async function calendarFile(events) {
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//SCRIBE//Radio calendar//EN",
  ];
  for (const event of events) {
    const { start, duration, repeat, title, frequency, mode, net, urls } =
      event;
    const hash = new Uint8Array(
      await crypto.subtle.digest(
        "SHA-256",
        utf8.encode(
          JSON.stringify([event.schedule, event.rowIndex, start, title, net]),
        ),
      ),
    );
    const uid =
      Array.from(hash.slice(0, 16), (n) =>
        n.toString(16).padStart(2, "0"),
      ).join("") + "@scribe";
    lines.push(
      "BEGIN:VEVENT",
      "UID:" + uid,
      "DTSTAMP:" + stamp(Date.now()),
      "DTSTART:" + stamp(start),
      "SUMMARY:" + escapeText(title),
    );
    if (duration > 0) lines.push("DTEND:" + stamp(start + duration * 60000));
    if (repeat > 0) {
      const [unit, minutes] = [
        ["WEEKLY", 10080],
        ["DAILY", 1440],
        ["HOURLY", 60],
        ["MINUTELY", 1],
      ].find(([, n]) => repeat % n === 0);
      lines.push("RRULE:FREQ=" + unit + ";INTERVAL=" + repeat / minutes);
    }
    if (urls.length) lines.push("URL:" + urls[0]);
    const detail = [
      net,
      frequency && frequency + " Hz",
      mode,
      ...urls.slice(1),
    ].filter(Boolean);
    if (detail.length)
      lines.push("DESCRIPTION:" + escapeText(detail.join("\n")));
    lines.push("END:VEVENT");
  }
  return linesText([...lines, "END:VCALENDAR"]);
}
function scheduleCsv(events) {
  const rows = [
    [
      "Start (UTC)",
      "Duration (min)",
      "Event",
      "Repeats (min)",
      "Frequency (Hz)",
      "Mode",
      "Net",
      "Links",
    ],
    ...events.map((e) => [
      new Date(e.start).toISOString(),
      e.duration,
      e.title,
      e.repeat,
      e.frequency,
      e.mode,
      e.net,
      e.urls.join(" "),
    ]),
  ];
  return (
    rows
      .map((row) =>
        row
          .map((value) => {
            let s = String(value ?? "");
            if (typeof value === "string" && /^[\s]*[=+@-]/.test(s))
              s = "'" + s;
            return '"' + s.replace(/"/g, '""') + '"';
          })
          .join(","),
      )
      .join("\r\n") + "\r\n"
  );
}

function adif(qsos) {
  const names =
    "CALL QSO_DATE TIME_ON FREQ MODE MODE_STR RST_SENT RST_RCVD GRIDSQUARE NAME QTH TX_PWR COMMENT STATION_CALLSIGN OPERATOR TIME_OFF SUBMODE PROP_MODE SAT_NAME".split(
      " ",
    );
  const records = qsos.map((pairs) => {
    const fields = new Map();
    for (const [key, raw] of pairs) {
      let name = names[Math.floor(key / 2)],
        value = raw;
      if (!name) continue;
      if (name === "QSO_DATE") value = stamp(raw * 86400000).slice(0, 8);
      if (name === "TIME_ON" || name === "TIME_OFF")
        value =
          String(Math.floor(raw / 60)).padStart(2, "0") +
          String(raw % 60).padStart(2, "0");
      if (name === "FREQ") value = raw / 1000000;
      if (name === "GRIDSQUARE") value = maidenhead(raw);
      if (name === "MODE") value = modes[raw];
      if (name === "MODE_STR") name = "MODE";
      if (value !== undefined) fields.set(name, String(value));
    }
    return (
      [...fields]
        .map(([k, v]) => "<" + k + ":" + [...v].length + ">" + v)
        .join(" ") + " <EOR>"
    );
  });
  return ["<ADIF_VER:5>3.1.4 <EOH>", ...records, ""].join("\r\n");
}

function addRecord(doc, op) {
  let chunk = doc.chunks.at(-1);
  if (chunk?.type !== "r") {
    chunk = { type: "r", ops: [] };
    doc.chunks.push(chunk);
  }
  chunk.ops.push(op);
  doc.caps |= 32;
}

export function recordControls(
  entries,
  { getDoc, getBusiness, mutate, filename },
) {
  const links = linkFields(entries),
    $ = (id) => document.getElementById(id);
  const service = $("link-service"),
    value = $("link-value"),
    result = $("record-list"),
    status = $("record-status");
  // Group registered services for browsing. The option value remains its permanent service ID.
  const sections = [
    [48, 65, "Web and social"],
    [66, 74, "Parts suppliers"],
    [80, 85, "Amateur-radio dealers"],
    [75, 79, "3D printing and CAD"],
    [86, 93, "Manuals and datasheets"],
    [94, Infinity, "Radio references"],
  ];
  for (const [first, last, title] of sections) {
    const group = document.createElement("optgroup");
    group.label = title;
    for (const [index, label] of entries.filter(
      ([id]) => id >= first && id <= last,
    ))
      group.append(new Option(label, String(index)));
    service.append(group);
  }
  function selectService() {
    const entry = entries.find(([index]) => String(index) === service.value);
    value.placeholder = entry ? entry[3] : "https://…";
  }
  service.onchange = selectService;
  selectService();
  function submit(id, callback) {
    $(id).onsubmit = (event) => {
      event.preventDefault();
      try {
        callback();
        status.textContent = "";
      } catch (err) {
        status.textContent = err.message;
      }
    };
  }
  submit("link-form", () => {
    const prefix = entries.find(
      ([index]) => String(index) === service.value,
    )?.[2];
    let url = value.value.trim();
    if (prefix && !/^[a-z][a-z0-9+.-]*:/i.test(url)) {
      if (prefix.endsWith("@") || prefix === "https://x.com/")
        url = url.replace(/^@/, "");
      if (
        prefix.includes("/wiki/") ||
        prefix === "https://wiki.radioreference.com/index.php/"
      )
        url = url.replace(/ /g, "_");
      url = prefix + url;
    }
    url = manualPageUrl(url, $("link-page").value);
    const owner = $("link-owner").value;
    mutate((doc) => {
      if (!owner) {
        const pair = links.pack("META", url);
        const last = doc.chunks.at(-1);
        const meta = last?.type === "r" && last.ops.at(-1);
        if (meta && meta[0] === "META") meta[1].push(pair);
        else addRecord(doc, ["META", [pair]]);
        return;
      }
      const [ci, oi, ri] = owner.split("/").map(Number);
      const op = doc.chunks[ci].ops[oi];
      const pairs = op[0] === "SCHED" ? op[3][ri] : op[1];
      pairs.push(links.pack(op[0], url));
    });
    value.value = "";
    $("link-page").value = "";
  });
  submit("contact-form", () => {
    const data = new FormData($("contact-form"));
    const pairs = Object.entries(fields)
      .map(([key, id]) => [id, data.get(key)?.trim()])
      .filter(([, v]) => v);
    if (!pairs.some(([key]) => key === 1)) throw Error("Enter a contact name.");
    mutate((doc) => addRecord(doc, ["VCARD", pairs]));
    $("contact-form").reset();
  });
  submit("event-form", () => {
    const data = new FormData($("event-form"));
    const start = Date.parse(data.get("start") + "Z") / 60000,
      title = data.get("title").trim();
    if (!Number.isSafeInteger(start) || start < 0 || !title)
      throw Error("Enter an event title and a UTC start from 1970 onward.");
    const row = [
      [9, title],
      [2, Number(data.get("duration"))],
    ];
    if (data.get("repeat")) row.push([10, Number(data.get("repeat"))]);
    if (data.get("url").trim())
      row.push(links.pack("SCHED", data.get("url").trim()));
    mutate((doc) => {
      const ids = doc.chunks
        .flatMap((c) => c.ops || [])
        .filter((op) => op[0] === "SCHED")
        .map((op) => op[1]);
      addRecord(doc, [
        "SCHED",
        ids.reduce((max, id) => Math.max(max, id), 0) + 1,
        start,
        [row],
      ]);
    });
    $("event-form").reset();
  });
  function save(ext, text, mime) {
    downloadBytes(
      (filename().trim().replace(/[\\/]/g, "-") || "card") + ext,
      utf8.encode(text),
      mime,
    );
  }
  function button(parent, label, fn) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    b.onclick = async () => {
      try {
        await fn();
      } catch (e) {
        status.textContent = e.message;
      }
    };
    parent.append(b);
  }
  function showLink(parent, link) {
    const a = document.createElement("a");
    a.href = link.url;
    a.textContent = link.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    parent.append(a);
    button(parent, "Save link", () =>
      save(
        ".url",
        "[InternetShortcut]\r\nURL=" + link.url + "\r\n",
        "application/internet-shortcut",
      ),
    );
  }
  return function render() {
    result.replaceChildren();
    const doc = getDoc();
    $("record-controls").disabled = !doc;
    if (!doc) return;
    const owner = $("link-owner"),
      selected = owner.value;
    owner.replaceChildren(new Option("This card", ""));
    const contacts = [],
      events = [],
      shared = [],
      qsos = [];
    const drawingUrls = new Set();
    function row() {
      const p = document.createElement("div");
      p.className = "record-row";
      result.append(p);
      return p;
    }
    for (const [ci, c] of doc.chunks.entries()) {
      if (c.type === "D") {
        for (const op of c.ops) {
          const url = op[0] === "LINK" && op[4] === 0 && safeUrl(op[5]);
          if (url && !drawingUrls.has(url)) {
            drawingUrls.add(url);
            showLink(row(), { url });
          }
        }
      }
      if (c.type !== "r") continue;
      for (const [oi, op] of c.ops.entries()) {
        const [type] = op;
        function remove(p, label, field, rowIndex) {
          button(p, label, () =>
            mutate((copy) => {
              const ops = copy.chunks[ci].ops,
                record = ops[oi];
              if (field !== undefined) {
                const pairs =
                  type === "SCHED" ? record[3][rowIndex] : record[1];
                pairs.splice(field, 1);
                if (type === "META" && !pairs.length) ops.splice(oi, 1);
              } else if (rowIndex !== undefined && record[3].length > 1)
                record[3].splice(rowIndex, 1);
              else ops.splice(oi, 1);
              if (!ops.length) copy.chunks.splice(ci, 1);
            }),
          );
        }
        function recordLink(link, rowIndex) {
          const p = row();
          showLink(p, link);
          remove(p, "Remove link", link.index, rowIndex);
        }
        if (type === "META")
          for (const link of links.read(type, op[1])) {
            shared.push(link.url);
            recordLink(link);
          }
        if (type === "QSO") qsos.push(op[1]);
        if (type === "VCARD") {
          owner.add(
            new Option(
              new Map(op[1]).get(1) || "Station contact",
              ci + "/" + oi,
            ),
          );
          contacts.push(op[1]);
          const p = row();
          p.append("Contact · " + (new Map(op[1]).get(1) || "Station contact"));
          remove(p, "Remove contact");
          for (const link of links.read(type, op[1])) recordLink(link);
        }
        if (type === "SCHED") {
          for (const [ri, r] of op[3].entries()) {
            const event = eventData(op, r, ri, links);
            const p = row();
            p.append("Event · " + event.title);
            remove(p, "Remove event", undefined, ri);
            owner.add(new Option(event.title, ci + "/" + oi + "/" + ri));
            events.push(event);
            for (const link of links.read(type, r)) recordLink(link, ri);
          }
        }
      }
    }
    if ([...owner.options].some((o) => o.value === selected))
      owner.value = selected;
    if (qsos.length)
      button(result, "Download QSO log (.adi)", () =>
        save(".adi", adif(qsos), "text/plain"),
      );
    const business = getBusiness();
    if (business?.length) contacts.unshift(business);
    if (contacts.length)
      button(result, "Download contacts (.vcf)", () =>
        save(
          ".vcf",
          contacts
            .map((pairs) =>
              contactFile(pairs, [
                ...links.read("VCARD", pairs).map((l) => l.url),
                ...(contacts.length === 1 ? shared : []),
              ]),
            )
            .join(""),
          "text/vcard",
        ),
      );
    if (events.length) {
      button(result, "Download calendar (.ics)", async () =>
        save(".ics", await calendarFile(events), "text/calendar"),
      );
      button(result, "Download schedule (.csv)", () =>
        save(".csv", scheduleCsv(events), "text/csv"),
      );
    }
  };
}
