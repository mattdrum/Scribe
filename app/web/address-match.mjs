import { fetchBytes } from "./receive-input.mjs";
import { station } from "./station.mjs";

// Load the bundled table once with parseCtyDat(text), then use lookupCountry(call)
// for the sender and matchesMe(doc.msg?.to, station(), senderCountryInfo).
let exactCalls = new Map();
let prefixes = new Map();

function upper(value) {
  return typeof value === "string" ? value.trim().toUpperCase() : "";
}

export function parseCtyDat(text) {
  const exact = new Map();
  const prefix = new Map();
  for (const record of text.split(";")) {
    const [country, zone, , continent, , , , , aliases] = record.trim().split(":").map(s => s.trim());
    if (!aliases) continue;
    // The header's primary DXCC identifier can be symbolic. The alias list
    // defines the actual on-air prefixes and exact calls for this entity.
    const defaults = { country, continent, cqZone: Number(zone) };
    for (const alias of aliases.split(",")) {
      const token = upper(alias);
      const key = token.match(/^=?([A-Z0-9/]+)/)?.[1];
      if (!key) continue;
      const cq = token.match(/\((\d+)\)/);
      const region = token.match(/\{([A-Z]{2})\}/);
      const info = cq || region
        ? { country, continent: region?.[1] ?? continent, cqZone: Number(cq?.[1] ?? zone) }
        : defaults;
      (token.startsWith("=") ? exact : prefix).set(key, info);
    }
  }
  exactCalls = exact;
  prefixes = prefix;
}

function baseCall(parts) {
  // A district prefix (VE3) and an operating suffix (P, 4) lack the
  // digit-followed-by-letter of the full call (K2XYZ).
  return parts.find(part => /\d[A-Z]+$/.test(part)) ?? parts[0];
}

export function lookupCountry(call) {
  const full = upper(call);
  if (exactCalls.has(full)) return exactCalls.get(full);
  if (!/^[A-Z0-9]+(?:\/[A-Z0-9]+)*$/.test(full)) return null;
  const parts = full.split("/");
  const home = baseCall(parts);
  // A portable operating location takes precedence over the home call.
  const suffixes = parts.slice(parts.indexOf(home) + 1);
  if (suffixes.includes("MM") || suffixes.includes("AM")) return null;
  const location = parts[0] !== home ? parts[0] : suffixes.find(part => !/^(?:P|M|QRP|QRPP|\d+)$/.test(part));
  const operating = location ?? home;
  if (exactCalls.has(operating)) return exactCalls.get(operating);
  for (let length = operating.length; length > 0; length--) {
    const info = prefixes.get(operating.slice(0, length));
    if (info) return info;
  }
  return null;
}

const continents = new Set(["NA", "SA", "EU", "AF", "AS", "OC", "AN"]);
const states = new Set(("AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO " +
  "MS MT NC ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT VA VT WA WI WV WY").split(" "));

function territory(code) {
  return code.replace(/^(?:US-)?(AS|GU|MP|PR|VI)$/, "US-$1");
}

export function matchesMe(msgTo, myStation, senderCountryInfo) {
  if (!Array.isArray(msgTo) || !myStation) return false;
  const call = baseCall(upper(myStation.call).split("/"));
  const local = lookupCountry(myStation.call);
  return msgTo.some(entry => {
    if (entry?.call) return Boolean(call) && baseCall(upper(entry.call).split("/")) === call;
    if (entry?.group) {
      const group = upper(entry.group).replace(/^@/, "");
      return Boolean(group && group !== "EVERYONE" && Array.isArray(myStation.groups)
        && myStation.groups.some(name => upper(name).replace(/^@/, "") === group));
    }
    if (entry?.cq_grid) {
      const grid = upper(entry.cq_grid);
      return /^[A-R]{2}(?:\d{2}(?:[A-X]{2})?)?$/.test(grid) && upper(myStation.grid).startsWith(grid);
    }
    const cq = upper(entry?.cq);
    if (!cq) return false;
    if (cq === "DX") {
      const sender = upper(senderCountryInfo?.country);
      return Boolean(local && sender && upper(local.country) !== sender);
    }
    if (continents.has(cq)) return cq === local?.continent;
    if (/^Z(?:[1-9]|[1-3]\d|40)$/.test(cq)) return Number(cq.slice(1)) === local?.cqZone;
    const state = territory(cq);
    return (states.has(state) || /^US-(?:AS|GU|MP|PR|VI)$/.test(state)) && state === territory(upper(myStation.state));
  });
}

export async function loadCountryTable(url) {
  try {
    parseCtyDat(new TextDecoder().decode(await fetchBytes(url)));
  } catch { /* Country-dependent targets require a known country. */ }
}

export function addressedToStation(msg, transportSender) {
  return matchesMe(msg?.to, station(), lookupCountry(msg?.from || transportSender));
}
