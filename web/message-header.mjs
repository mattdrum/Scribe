const gridPattern = /^[A-R]{2}(?:\d{2}(?:[A-X]{2})?)?$/i;
const cqTargets = new Set(("DX NA SA EU AF AS OC AN AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN " +
  "KS KY LA MA MD ME MI MN MO MS MT NC ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT VA VT " +
  "WA WI WV WY US-AS US-GU US-MP US-PR US-VI GU MP PR VI").split(" "));

function grid(value) {
  return value.slice(0, 4).toUpperCase() + value.slice(4).toLowerCase();
}

export function parseRecipient(text) {
  const value = text.trim();
  if (value.toUpperCase() === "@EVERYONE") return { everyone: true };
  if (/^@[^@\s,][^,]*$/u.test(value)) return { group: value.slice(1) };
  const upper = value.toUpperCase();
  if (upper === "CQ") return { cq: null };
  const match = /^CQ\s+(\S+)$/.exec(upper);
  if (match) {
    const target = match[1];
    if (cqTargets.has(target) || /^Z(?:[1-9]|[1-3]\d|40)$/.test(target)) return { cq: target };
    if (gridPattern.test(target)) return { cq_grid: grid(target) };
  }
  if (/^[A-Z0-9]+(?:[/-][A-Z0-9]+)*$/.test(upper)) return { call: upper };
}

function recipientLabel(entry) {
  if (entry.everyone) return "@EVERYONE";
  if (entry.group) return "@" + entry.group;
  if (entry.call) return entry.call;
  const target = entry.cq_grid ?? entry.cq;
  return target == null ? "CQ" : "CQ " + (target.raw ?? target);
}

export function parseLocation(text) {
  const value = text.trim();
  if (gridPattern.test(value)) return { grid: grid(value) };
  const pair = /^([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*,\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))$/.exec(value);
  if (!pair) return;
  const lat = Number(pair[1]), lon = Number(pair[2]);
  if (Math.abs(lat) <= 90 && Math.abs(lon) <= 180) return { lat, lon };
}

export function bindMessageHeader(root, onChange) {
  const field = name => root.querySelector("#header-" + name);
  const to = field("to"), chips = field("chips"), subject = field("subject");
  const time = field("time"), loc = field("location"), priority = field("priority");
  let entries = [], typedSubject = "", reply = false, header = {};
  let original = JSON.stringify(header);

  function readFields() {
    const header = {};
    const pending = parseRecipient(to.value);
    const invalidTo = !!to.value.trim() && (!pending || entries.length >= 64);
    const location = parseLocation(loc.value);
    to.setAttribute("aria-invalid", String(invalidTo));
    loc.setAttribute("aria-invalid", String(!!loc.value.trim() && !location));
    if (invalidTo || (loc.value.trim() && !location) || !time.validity.valid) return null;
    if (entries.length || pending) header.to = pending ? [...entries, pending] : entries;
    if (typedSubject) header.subject = typedSubject;
    if (time.value) header.time = time.valueAsNumber / 60000; // datetime-local's numeric value is timezone-free.
    if (location) header.loc = location;
    if (Number(priority.value)) header.priority = Number(priority.value);
    return header;
  }

  function changed() {
    header = readFields();
    onChange();
  }

  function renderChips() {
    chips.replaceChildren(...entries.map((entry, i) => {
      const label = recipientLabel(entry);
      const chip = document.createElement(reply ? "span" : "button");
      chip.textContent = label;
      if (!reply) {
        chip.type = "button";
        chip.setAttribute("aria-label", "Remove " + label);
        chip.onclick = () => {
          entries.splice(i, 1);
          renderChips();
          to.focus();
          changed();
        };
      }
      return chip;
    }));
  }

  function commit() {
    const entry = parseRecipient(to.value);
    if (!entry || entries.length >= 64) return;
    entries.push(entry);
    to.value = "";
    renderChips();
    changed();
  }
  to.onkeydown = event => {
    if (!event.isComposing && (event.key === "Enter" || event.key === ",")) {
      event.preventDefault();
      commit();
    }
  };
  to.onblur = commit;
  root.addEventListener("input", event => {
    if (event.target === subject) typedSubject = subject.value.trim();
    changed();
  });

  return {
    reset(msg = {}, isReply = false) {
      entries = [...(msg?.to ?? [])];
      reply = isReply;
      to.hidden = reply;
      to.value = subject.value = typedSubject = "";
      time.valueAsNumber = msg?.time == null ? NaN : msg.time * 60000;
      loc.value = msg?.loc?.grid ?? (msg?.loc ? msg.loc.lat + ", " + msg.loc.lon : "");
      priority.value = String(msg?.priority ?? 0);
      renderChips();
      header = readFields();
      original = JSON.stringify(header);
    },
    get changed() { return header === null || JSON.stringify(header) !== original; },
    read: () => header,
  };
}

// Check drawing text and the lettering the receiver generates for templates and forms.
export function subjectDrawn(api, doc, subject) {
  const normalize = text => text.trim().replace(/\s+/gu, " ").toLowerCase();
  const needle = normalize(subject);
  const literal = needle.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const phrase = new RegExp(`(?:^|[^\\p{L}\\p{N}\\p{M}])${literal}(?=$|[^\\p{L}\\p{N}\\p{M}])`, "u");
  const matches = text => typeof text === "string" && phrase.test(normalize(text));
  function drawn(ops) {
    return ops?.some(op => {
      if (op[0] === "TEXT") return matches(op[2]);
      if (["TEXTPATH", "MTEXT", "MCOORD", "GEOMARK"].includes(op[0])) return matches(op.at(-1));
      if (op[0] === "TABLE") return op[2][3].some(row => row.some(matches));
      if (["SYMDEF", "PATTERN", "REPEAT"].includes(op[0])) return drawn(op.at(-1));
      return false;
    });
  }
  if (drawn(doc.canvas?.ops) || doc.chunks.some(chunk => drawn(chunk.ops))) return true;
  if (!doc.chunks.some(c => c.type === "F" || c.ext_id === 67 || c.ext_id === 68)) return false;
  const bytes = api.encode(JSON.stringify(doc));
  const pages = new Set([0, ...doc.chunks.filter(c => c.type === "G").map(c => c.page)]);
  for (const page of pages) {
    const { svg } = JSON.parse(api.receiver_view(bytes, 0, 0, 0, 1, page, true));
    const picture = new DOMParser().parseFromString(svg, "image/svg+xml");
    if ([...picture.querySelectorAll("title.scribe-form-text, text")].some(el => matches(el.textContent))) return true;
  }
  return false;
}
