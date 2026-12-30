// Only the picker metadata crosses into JS. The core owns the drawings and substitutions.
export const stages = { CQ: 40, Exchange: 46, Closing: 51, QSL: 27, Station: 215 };

export function pickerStyle(style, fieldMap) {
  const views = {};
  for (const view of style.views) {
    if (view.art_variant) continue;
    const keys = fieldMap.views[view.name].flatMap(entry => entry.slots);
    views[view.name] = [...new Set(keys.map(key => key === "ant" ? "antenna" : key))];
  }
  return { name: style.name, index: style.index, views };
}

export function artLayout(style, stage, portrait, animate = false) {
  const view = stage.toLowerCase() + (portrait ? "-P" : "-L");
  const animation = view + "-animated";
  const canAnimate = !!style.views[animation];
  const animated = canAnimate && animate;
  const id = stages[stage];
  const ref = { template: id, style: 32 + 2 * style.index + Number(portrait), lib_version: 2 };
  if (animated) ref.switches = [[13, 1]];
  return {
    id, ref, stage, portrait, animated, canAnimate, family: "art",
    artStyle: style, label: style.name, slots: style.views[animated ? animation : view],
  };
}

export function restoreArt(styles, spec) {
  if (spec?.lib_version !== 2) return;
  const style = styles.find(s => s.index === Math.floor((spec.style - 32) / 2));
  const stage = Object.keys(stages).find(name => stages[name] === spec.template);
  if (!style || !stage) return;
  return artLayout(style, stage, !!(spec.style % 2), spec.switches?.some(([k,v]) => k === 13 && v === 1));
}
