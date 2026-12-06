// Apply appearance before rendering either SCRIBE shell. Settings are local to this origin.
(() => {
  const key = "scribe.appearance.v1";
  const modes = ["system", "light", "dark"], palettes = ["night", "forest", "marine", "plum", "amber"];
  const system = matchMedia("(prefers-color-scheme: dark)");
  let mode = "system", palette = "night", dialog;
  function load() {
    try {
      const data = JSON.parse(localStorage.getItem(key)) || {};
      mode = modes.includes(data.mode) ? data.mode : "system";
      palette = palettes.includes(data.palette) ? data.palette : "night";
    } catch { mode = "system"; palette = "night"; }
    paint();
  }
  function paint() {
    const dark = mode === "dark" || (mode === "system" && system.matches);
    const root = document.documentElement;
    root.dataset.mode = dark ? "dark" : "light";
    root.dataset.palette = palette;
    root.style.colorScheme = dark ? "dark" : "light";
    if (dialog) {
      dialog.querySelector('[name="mode"]').value = mode;
      dialog.querySelector('[name="palette"]').value = palette;
    }
  }
  function save() {
    mode = dialog.querySelector('[name="mode"]').value;
    palette = dialog.querySelector('[name="palette"]').value;
    paint();
    try { localStorage.setItem(key, JSON.stringify({mode,palette})); }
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
      <label>Color theme<select name="palette"><option value="night">Night Field</option><option value="forest">Forest</option><option value="marine">Marine</option><option value="plum">Plum</option><option value="amber">Amber</option></select></label>
      <p role="status"></p><button type="submit">Done</button></form>`;
    document.body.append(dialog);
    dialog.addEventListener("change", save);
    for (const button of buttons) button.onclick = () => { paint(); dialog.showModal(); };
  });
})();
