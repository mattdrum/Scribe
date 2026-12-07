// Apply appearance before rendering either SCRIBE shell. Settings are local to this origin.
(() => {
  const key = "scribe.appearance.v1";
  const defaultMode = document.documentElement.dataset.mode || "system";
  const defaultPalette = document.documentElement.dataset.palette || "forest";
  const modes = ["system", "light", "dark"], palettes = ["forest", "marine", "plum", "amber"];
  if (defaultPalette === "night") palettes.unshift("night");
  const system = matchMedia("(prefers-color-scheme: dark)");
  let mode = defaultMode, palette = defaultPalette, autoplay = true, dialog;
  function load() {
    try {
      const data = JSON.parse(localStorage.getItem(key)) || {};
      autoplay = data.autoplay !== false;
      mode = modes.includes(data.mode) ? data.mode : defaultMode;
      palette = palettes.includes(data.palette) ? data.palette : defaultPalette;
    } catch { autoplay = true; mode = defaultMode; palette = defaultPalette; }
    paint();
  }
  function paint() {
    const dark = mode === "dark" || (mode === "system" && system.matches);
    const root = document.documentElement;
    root.dataset.autoplay = autoplay ? "on" : "off";
    root.dataset.mode = dark ? "dark" : "light";
    root.dataset.palette = palette;
    root.style.colorScheme = dark ? "dark" : "light";
    if (dialog) {
      dialog.querySelector('[name="autoplay"]').checked = autoplay;
      dialog.querySelector('[name="mode"]').value = mode;
      dialog.querySelector('[name="palette"]').value = palette;
    }
  }
  function save() {
    autoplay = dialog.querySelector('[name="autoplay"]').checked;
    mode = dialog.querySelector('[name="mode"]').value;
    palette = dialog.querySelector('[name="palette"]').value;
    paint();
    try { localStorage.setItem(key, JSON.stringify({mode,palette,autoplay})); }
    catch { dialog.querySelector('[role="status"]').textContent = "Applied for this visit. Device storage is unavailable."; }
  }
  load();
  system.addEventListener("change", paint);
  window.addEventListener("storage", event => { if (!event.key || event.key === key) load(); });
  document.addEventListener("DOMContentLoaded", () => {
    const buttons = document.querySelectorAll("[data-appearance]");
    if (!buttons.length) return;
    dialog = document.createElement("dialog");
    dialog.className = "appearance-dialog";
    dialog.setAttribute("aria-labelledby", "appearance-title");
    dialog.innerHTML = `<h2 id="appearance-title">Appearance</h2><form method="dialog">
      <label>Display mode<select name="mode"><option value="system">Use system setting</option><option value="light">Light</option><option value="dark">Dark</option></select></label>
      <label>Color theme<select name="palette"><option value="forest">Forest</option><option value="marine">Marine</option><option value="plum">Plum</option><option value="amber">Amber</option></select></label>
      <label><span><input type="checkbox" name="autoplay"> Autoplay playable cards</span></label>
      <p role="status"></p><button type="submit">Done</button></form>`;
    if (defaultPalette === "night") {
      const paletteMenu = dialog.querySelector('[name="palette"]');
      paletteMenu.add(new Option("Night Field", "night"), 0);
    }
    document.body.append(dialog);
    dialog.addEventListener("change", save);
    for (const button of buttons) button.onclick = () => { paint(); dialog.showModal(); };
  });
})();
