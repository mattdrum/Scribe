// Outline fonts: FONT ids 20 and up, in blocks of four (Regular, Bold, Italic, Bold Italic).
// Ids 0-19 remain Hershey. All 48 outline families (ids 20-211) are bundled with full receivers.
// Families whose upstream declares an OFL Reserved Font Name are shown as "SCRIBE <Name>".
// Generated from scribe/fonts/outline-v1/manifest.json and scribe/fonts/outline-packs/catalog.json
// by tools/gen_outline_fonts_js.py. See docs/adr/proposed-outline-fonts.md.

export const OUTLINE_FIRST = 20;
// Last id of the bundled core (kept for older callers).
export const OUTLINE_LAST = 39;
// First id not yet allocated. Ids from here on are unallocated outline ids and fall back to Hershey.
export const NEXT_FREE_ID = 212;

// Style groups: directory groupings inside the one bundled library 11 (not optional packs).
export const STYLE_SETS = [
  {id: "core", label: "Original five families"},
  {id: "text", label: "Reading faces (sans, serif, mono)"},
  {id: "display", label: "Condensed, slab, rounded, display"},
  {id: "script", label: "Script, handwriting"},
  {id: "specialty", label: "Stencil, typewriter, retro, technical"},
];

export const STYLE_GROUPS = [
  ["sans", "Sans"], ["serif", "Serif"], ["mono", "Monospace"], ["condensed", "Condensed"],
  ["slab", "Slab"], ["rounded", "Rounded"], ["display", "Display"], ["script", "Script"],
  ["handwriting", "Handwriting"], ["stencil", "Stencil"], ["typewriter", "Typewriter"],
  ["retro-pixel", "Retro / pixel"], ["technical", "Technical / label"],
];

export const OUTLINE_FAMILIES = [
  {key: "sans", label: "Noto Sans", group: "sans", set: "core", license: "OFL-1.1", regular: 20, bold: 21, italic: 22, bolditalic: 23},
  {key: "serif", label: "Noto Serif", group: "serif", set: "core", license: "OFL-1.1", regular: 24, bold: 25, italic: 26, bolditalic: 27},
  {key: "mono", label: "Noto Sans Mono", group: "mono", set: "core", license: "OFL-1.1", regular: 28, bold: 29, italic: 30, bolditalic: 31},
  {key: "script", label: "SCRIBE Dancing Script", group: "script", set: "core", license: "OFL-1.1", regular: 32, bold: 33, italic: 34, bolditalic: 35},
  {key: "condensed", label: "Noto Sans Condensed", group: "condensed", set: "core", license: "OFL-1.1", regular: 36, bold: 37, italic: 38, bolditalic: 39},
  {key: "inter", label: "Inter", group: "sans", set: "text", license: "OFL-1.1", regular: 40, bold: 41, italic: 42, bolditalic: 43},
  {key: "roboto", label: "Roboto", group: "sans", set: "text", license: "OFL-1.1", regular: 44, bold: 45, italic: 46, bolditalic: 47},
  {key: "source-sans-3", label: "SCRIBE Source Sans 3", group: "sans", set: "text", license: "OFL-1.1", regular: 48, bold: 49, italic: 50, bolditalic: 51},
  {key: "ibm-plex-sans", label: "IBM Plex Sans", group: "sans", set: "text", license: "OFL-1.1", regular: 52, bold: 53, italic: 54, bolditalic: 55},
  {key: "atkinson-hyperlegible", label: "Atkinson Hyperlegible", group: "sans", set: "text", license: "OFL-1.1", regular: 56, bold: 57, italic: 58, bolditalic: 59},
  {key: "libre-baskerville", label: "Libre Baskerville", group: "serif", set: "text", license: "OFL-1.1", regular: 60, bold: 61, italic: 62, bolditalic: 63},
  {key: "lora", label: "SCRIBE Lora", group: "serif", set: "text", license: "OFL-1.1", regular: 64, bold: 65, italic: 66, bolditalic: 67},
  {key: "merriweather", label: "SCRIBE Merriweather", group: "serif", set: "text", license: "OFL-1.1", regular: 68, bold: 69, italic: 70, bolditalic: 71},
  {key: "eb-garamond", label: "EB Garamond", group: "serif", set: "text", license: "OFL-1.1", regular: 72, bold: 73, italic: 74, bolditalic: 75},
  {key: "jetbrains-mono", label: "JetBrains Mono", group: "mono", set: "text", license: "OFL-1.1", regular: 76, bold: 77, italic: 78, bolditalic: 79},
  {key: "ibm-plex-mono", label: "IBM Plex Mono", group: "mono", set: "text", license: "OFL-1.1", regular: 80, bold: 81, italic: 82, bolditalic: 83},
  {key: "source-code-pro", label: "SCRIBE Source Code Pro", group: "mono", set: "text", license: "OFL-1.1", regular: 84, bold: 85, italic: 86, bolditalic: 87},
  {key: "roboto-mono", label: "Roboto Mono", group: "mono", set: "text", license: "OFL-1.1", regular: 88, bold: 89, italic: 90, bolditalic: 91},
  {key: "roboto-condensed", label: "Roboto Condensed", group: "condensed", set: "display", license: "Apache-2.0", regular: 92, bold: 93, italic: 94, bolditalic: 95},
  {key: "barlow-condensed", label: "Barlow Condensed", group: "condensed", set: "display", license: "OFL-1.1", regular: 96, bold: 97, italic: 98, bolditalic: 99},
  {key: "oswald", label: "Oswald", group: "condensed", set: "display", license: "OFL-1.1", regular: 100, bold: 101, italic: 102, bolditalic: 103},
  {key: "roboto-slab", label: "Roboto Slab", group: "slab", set: "display", license: "Apache-2.0", regular: 104, bold: 105, italic: 106, bolditalic: 107},
  {key: "zilla-slab", label: "Zilla Slab", group: "slab", set: "display", license: "OFL-1.1", regular: 108, bold: 109, italic: 110, bolditalic: 111},
  {key: "bitter", label: "Bitter", group: "slab", set: "display", license: "OFL-1.1", regular: 112, bold: 113, italic: 114, bolditalic: 115},
  {key: "nunito", label: "Nunito", group: "rounded", set: "display", license: "OFL-1.1", regular: 116, bold: 117, italic: 118, bolditalic: 119},
  {key: "comfortaa", label: "SCRIBE Comfortaa", group: "rounded", set: "display", license: "OFL-1.1", regular: 120, bold: 121, italic: 122, bolditalic: 123},
  {key: "fredoka", label: "Fredoka", group: "rounded", set: "display", license: "OFL-1.1", regular: 124, bold: 125, italic: 126, bolditalic: 127},
  {key: "bebas-neue", label: "Bebas Neue", group: "display", set: "display", license: "OFL-1.1", regular: 128, bold: 129, italic: 130, bolditalic: 131},
  {key: "anton", label: "Anton", group: "display", set: "display", license: "OFL-1.1", regular: 132, bold: 133, italic: 134, bolditalic: 135},
  {key: "cinzel", label: "Cinzel", group: "display", set: "display", license: "OFL-1.1", regular: 136, bold: 137, italic: 138, bolditalic: 139},
  {key: "staatliches", label: "Staatliches", group: "display", set: "display", license: "OFL-1.1", regular: 140, bold: 141, italic: 142, bolditalic: 143},
  {key: "pacifico", label: "Pacifico", group: "script", set: "script", license: "OFL-1.1", regular: 144, bold: 145, italic: 146, bolditalic: 147},
  {key: "great-vibes", label: "Great Vibes", group: "script", set: "script", license: "OFL-1.1", regular: 148, bold: 149, italic: 150, bolditalic: 151},
  {key: "lobster", label: "SCRIBE Lobster", group: "script", set: "script", license: "OFL-1.1", regular: 152, bold: 153, italic: 154, bolditalic: 155},
  {key: "caveat", label: "Caveat", group: "handwriting", set: "script", license: "OFL-1.1", regular: 156, bold: 157, italic: 158, bolditalic: 159},
  {key: "patrick-hand", label: "Patrick Hand", group: "handwriting", set: "script", license: "OFL-1.1", regular: 160, bold: 161, italic: 162, bolditalic: 163},
  {key: "kalam", label: "Kalam", group: "handwriting", set: "script", license: "OFL-1.1", regular: 164, bold: 165, italic: 166, bolditalic: 167},
  {key: "allerta-stencil", label: "SCRIBE Allerta Stencil", group: "stencil", set: "specialty", license: "OFL-1.1", regular: 168, bold: 169, italic: 170, bolditalic: 171},
  {key: "black-ops-one", label: "Black Ops One", group: "stencil", set: "specialty", license: "OFL-1.1", regular: 172, bold: 173, italic: 174, bolditalic: 175},
  {key: "courier-prime", label: "Courier Prime", group: "typewriter", set: "specialty", license: "OFL-1.1", regular: 176, bold: 177, italic: 178, bolditalic: 179},
  {key: "special-elite", label: "Special Elite", group: "typewriter", set: "specialty", license: "Apache-2.0", regular: 180, bold: 181, italic: 182, bolditalic: 183},
  {key: "press-start-2p", label: "SCRIBE Press Start 2P", group: "retro-pixel", set: "specialty", license: "OFL-1.1", regular: 184, bold: 185, italic: 186, bolditalic: 187},
  {key: "vt323", label: "VT323", group: "retro-pixel", set: "specialty", license: "OFL-1.1", regular: 188, bold: 189, italic: 190, bolditalic: 191},
  {key: "pixelify-sans", label: "Pixelify Sans", group: "retro-pixel", set: "specialty", license: "OFL-1.1", regular: 192, bold: 193, italic: 194, bolditalic: 195},
  {key: "b612", label: "B612", group: "technical", set: "specialty", license: "OFL-1.1", regular: 196, bold: 197, italic: 198, bolditalic: 199},
  {key: "orbitron", label: "SCRIBE Orbitron", group: "technical", set: "specialty", license: "OFL-1.1", regular: 200, bold: 201, italic: 202, bolditalic: 203},
  {key: "rajdhani", label: "Rajdhani", group: "technical", set: "specialty", license: "OFL-1.1", regular: 204, bold: 205, italic: 206, bolditalic: 207},
  {key: "chakra-petch", label: "Chakra Petch", group: "technical", set: "specialty", license: "OFL-1.1", regular: 208, bold: 209, italic: 210, bolditalic: 211},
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
  return Number.isInteger(id) && id >= OUTLINE_FIRST;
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
  for (const [gkey, glabel] of STYLE_GROUPS) {
    const members = OUTLINE_FAMILIES.filter(f => f.group === gkey);
    if (!members.length) continue;
    const og = document.createElement("optgroup");
    og.label = glabel;
    for (const f of members) {
      og.append(new Option(f.label, f.key));
    }
    fam.append(og);
  }
  const hersheyGroup = document.createElement("optgroup");
  hersheyGroup.label = "Hershey stroke (fallback)";
  hersheyGroup.append(new Option("Hershey…", "hershey"));
  fam.append(hersheyGroup);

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
