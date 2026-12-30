// Only the picker metadata crosses into JS. The core owns the drawings and substitutions.
// Short picker labels; the catalog keeps each style's full approved name for the tooltip.
export const shortNames = {
  "modern-sdr": "Modern SDR", "vintage-pickup": "Vintage Pickup", "classic-cruiser": "Classic Cruiser",
  "island-dxpedition": "Island DXpedition", "pota-activation": "POTA Activation", "sota-summit": "SOTA Summit",
  "boatanchor-shack": "Boatanchor Shack", "field-day-ops": "Field Day", "veteran-radio": "Veteran Radio",
  "sstv-testcard": "SSTV Test Card", "sstv-smpte": "SSTV Color Bars", "sstv-world-dx": "SSTV World DX",
  "sstv-iss-ariss": "SSTV ISS", "sstv-reticle": "SSTV Reticle", "sstv-station-info": "SSTV Station Info",
  "christmas-shack": "Christmas Shack", "july-fourth": "4th of July", "thanksgiving-harvest": "Thanksgiving",
  "halloween-cw": "Halloween", "easter-spring": "Easter", "urban-rooftop": "Urban Rooftop",
  "highway-mobile": "Highway Mobile",
};

export const stages = { CQ: 40, Exchange: 46, Closing: 51, QSL: 27, Station: 215 };

// The receiver prefers the registry slot to its legacy text alias.
const slotAliases = [
  ["park", "park_ref"], ["summit", "summit_ref"], ["rig", "rig_text"],
  ["antenna", "ant_text"], ["power", "power_w"],
];

export function artSlotNames(name) {
  return slotAliases.find(group => group.includes(name)) ?? [name];
}

export function pickerStyle(style, fieldMap) {
  const views = {};
  for (const view of style.views) {
    if (view.art_variant) continue;
    const keys = fieldMap.views[view.name].flatMap(entry => entry.slots);
    views[view.name] = [...new Set(keys.map(key => key === "ant" ? "antenna" : key))];
  }
  return { slug: style.slug, name: style.name, short: shortNames[style.slug] ?? style.name, index: style.index, palettes: style.palettes, views };
}

export function artLayout(style, stage, portrait, animate = false, variant = 0) {
  const view = stage.toLowerCase() + (portrait ? "-P" : "-L");
  const animation = view + "-animated";
  const canAnimate = !!style.views[animation];
  const animated = canAnimate && animate;
  const id = stages[stage];
  const ref = { template: id, style: 32 + 2 * style.index + Number(portrait), lib_version: 2 };
  if (animated) ref.switches = [[13, 1]];
  const artVariant = variant === 1 && style.palettes?.some(p => p.variant === 1) ? 1 : 0;
  if (artVariant) (ref.switches ??= []).push([14, 1]);
  return {
    id, ref, artVariant, stage, portrait, animated, canAnimate, family: "art",
    artStyle: style, label: style.short ?? style.name, slots: style.views[animated ? animation : view],
  };
}

export function restoreArt(styles, spec) {
  if (spec?.lib_version !== 2) return;
  const style = styles.find(s => s.index === Math.floor((spec.style - 32) / 2));
  const stage = Object.keys(stages).find(name => stages[name] === spec.template);
  if (!style || !stage) return;
  const switches = new Map(spec.switches ?? []);
  return artLayout(style, stage, !!(spec.style % 2), switches.get(13) === 1, switches.get(14));
}
