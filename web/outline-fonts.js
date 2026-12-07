// FONT ids 20-39: pinned outline families. Ids 0-19 remain Hershey.
// See docs/adr/proposed-outline-fonts.md.

export const OUTLINE_FIRST = 20;
export const OUTLINE_LAST = 39;

export const OUTLINE_FAMILIES = [
  {key: "sans", label: "Noto Sans", regular: 20, bold: 21, italic: 22, bolditalic: 23},
  {key: "serif", label: "Noto Serif", regular: 24, bold: 25, italic: 26, bolditalic: 27},
  {key: "mono", label: "Noto Sans Mono", regular: 28, bold: 29, italic: 30, bolditalic: 31},
  {key: "script", label: "Dancing Script", regular: 32, bold: 33, italic: 34, bolditalic: 35},
  {key: "condensed", label: "Noto Sans Condensed", regular: 36, bold: 37, italic: 38, bolditalic: 39},
];

export const HERSHEY_FONTS = [
  [0, "futural"], [1, "futuram (hollow bold)"], [2, "rowmans"], [3, "rowmand"],
  [4, "rowmant"], [5, "timesr"], [6, "timesrb"], [7, "timesi"], [8, "timesib"],
  [9, "scripts"], [10, "scriptc"], [11, "cursive"], [12, "gothiceng"],
  [13, "greek"], [14, "cyrillic"], [15, "markers"], [16, "meteorology"],
  [17, "symbolic"], [18, "japanese"], [19, "music"],
];

export const DEFAULT_NEW_FONT = 20;

const HERSHEY_BOLD = new Set([1, 3, 6, 8, 10]);

export function isOutlineId(id) {
  return Number.isInteger(id) && id >= OUTLINE_FIRST && id <= OUTLINE_LAST;
}

export function familyOf(id) {
  if (!isOutlineId(id)) return null;
  return OUTLINE_FAMILIES.find(f => id >= f.regular && id <= f.bolditalic) || null;
}

export function styleOf(id) {
  const fam = familyOf(id);
  if (!fam) return {family: null, bold: HERSHEY_BOLD.has(id), italic: id === 7 || id === 8};
  const off = (id - fam.regular) & 3;
  return {family: fam, bold: off === 1 || off === 3, italic: off === 2 || off === 3};
}

export function styleId(family, bold, italic) {
  const base = family.regular;
  return base + (bold ? 1 : 0) + (italic ? 2 : 0);
}

export function mountFontPicker(host, value, onChange, {id} = {}) {
  const row = document.createElement("div");
  row.className = "font-picker";
  if (id) row.id = id;

  const fam = document.createElement("select");
  fam.setAttribute("aria-label", "Font family");
  const outlineGroup = document.createElement("optgroup");
  outlineGroup.label = "Outline (default)";
  for (const f of OUTLINE_FAMILIES) outlineGroup.append(new Option(f.label, f.key));
  const hersheyGroup = document.createElement("optgroup");
  hersheyGroup.label = "Hershey stroke (fallback)";
  hersheyGroup.append(new Option("Hershey…", "hershey"));
  fam.append(outlineGroup, hersheyGroup);

  const hershey = document.createElement("select");
  hershey.setAttribute("aria-label", "Hershey face");
  hershey.hidden = true;
  for (const [fid, name] of HERSHEY_FONTS) hershey.append(new Option(`${fid} ${name}`, fid));

  const bold = document.createElement("label");
  bold.className = "check";
  const boldBox = document.createElement("input");
  boldBox.type = "checkbox";
  boldBox.setAttribute("aria-label", "Bold");
  bold.append(boldBox, " Bold");

  const italic = document.createElement("label");
  italic.className = "check";
  const italicBox = document.createElement("input");
  italicBox.type = "checkbox";
  italicBox.setAttribute("aria-label", "Italic");
  italic.append(italicBox, " Italic");

  function sync(idValue) {
    const s = styleOf(idValue);
    if (s.family) {
      fam.value = s.family.key;
      hershey.hidden = true;
      boldBox.disabled = false;
      italicBox.disabled = false;
      boldBox.checked = s.bold;
      italicBox.checked = s.italic;
    } else {
      fam.value = "hershey";
      hershey.hidden = false;
      hershey.value = String(idValue);
      boldBox.checked = s.bold;
      italicBox.checked = s.italic;
      boldBox.disabled = true;
      italicBox.disabled = true;
    }
  }

  function emit() {
    let next;
    if (fam.value === "hershey") next = Number(hershey.value);
    else {
      const family = OUTLINE_FAMILIES.find(f => f.key === fam.value);
      next = styleId(family, boldBox.checked, italicBox.checked);
    }
    if (next === value) return;
    const previous = value;
    value = next;
    onChange(next, previous);
  }

  fam.onchange = () => {
    if (fam.value === "hershey") {
      hershey.hidden = false;
      if (!HERSHEY_FONTS.some(([fid]) => fid === Number(hershey.value))) hershey.value = "0";
      boldBox.disabled = true;
      italicBox.disabled = true;
    } else {
      hershey.hidden = true;
      boldBox.disabled = false;
      italicBox.disabled = false;
    }
    emit();
  };
  hershey.onchange = emit;
  boldBox.onchange = emit;
  italicBox.onchange = emit;

  sync(value);
  const label = document.createElement("label");
  label.append("Font ", fam);
  row.append(label, hershey, bold, italic);
  host.append(row);
  return {sync, element: row};
}
