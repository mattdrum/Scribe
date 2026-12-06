// Runs before stylesheets. First visit is dark. A saved Light or System choice is restored.
(function () {
  var key = "scribe.appearance.v1";
  var palettes = ["night", "forest", "marine", "plum", "amber"];
  var mode = "dark";
  var palette = "night";
  try {
    var data = JSON.parse(localStorage.getItem(key) || "{}");
    if (data.mode === "light" || data.mode === "dark" || data.mode === "system") mode = data.mode;
    if (palettes.indexOf(data.palette) >= 0) palette = data.palette;
  } catch (e) {}
  var root = document.documentElement;
  function paint(value) {
    var dark = value === "dark" || (value === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
    root.dataset.mode = dark ? "dark" : "light";
    root.dataset.palette = palette;
    root.style.colorScheme = dark ? "dark" : "light";
  }
  paint(mode);
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () {
    var saved = "dark";
    try { saved = JSON.parse(localStorage.getItem(key) || "{}").mode || "dark"; } catch (e) {}
    if (saved === "system") paint("system");
  });
})();
