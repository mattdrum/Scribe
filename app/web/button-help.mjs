// Native disabled buttons also block keyboard activation. Keep their descriptions
// in sync when a host changes transport, selection, history or the button's label.
const commands = {
  undo: ["Undo the last edit", "There is no edit to undo", "Ctrl/Cmd+Z"],
  redo: ["Restore the last undone edit", "There is no edit to redo", "Ctrl/Cmd+Shift+Z or Ctrl/Cmd+Y"],
  group: ["Group the selected objects", "Select two or more separate objects in one drawing chunk", "Ctrl/Cmd+G"],
  ungroup: ["Separate the selected group", "Select one group", "Ctrl/Cmd+Shift+G"],
  duplicate: ["Duplicate the selected objects", "Select an object", "Ctrl/Cmd+D"],
  delete: ["Delete the selected objects", "Select an object", "Delete or Backspace"],
  del: ["Delete the selected object", "Select an object", "Delete or Backspace"],
  cut: ["Cut the selection to this page's clipboard", "Choose Edit and select an object", "Ctrl/Cmd+X"],
  copy: ["Copy the selection to this page's clipboard", "Choose Edit and select an object", "Ctrl/Cmd+C"],
  paste: ["Paste a copy of the clipboard", "Copy or cut an object first", "Ctrl/Cmd+V"],
  share: ["Share the .sbrd file by email, chat or another app", "Open a valid card"],
  "select-all": ["Select every object on this page", "Choose Edit first", "Ctrl/Cmd+A"],
  "swap-colors": ["Swap stroke and fill colours", "", "X"],
  back: ["Move the selection backward", "Select an object with an earlier neighbour", "["],
  forward: ["Move the selection forward", "Select an object with a later neighbour", "]"],
  symbol: ["Make a symbol from the selection", "Select objects in one drawing chunk with a free symbol ID"],
  "edit-properties": ["Inspect or edit the selected properties", "Select one object"],
  "finish-points": ["Finish this path", "Place at least two points", "Enter"],
  "finish-path": ["Finish this path", "Place at least two points", "Enter"],
  "cancel-points": ["Discard unfinished points", "Start a path or arc", "Escape"],
  "clear-adjustments": ["Restore the original map, camera and local object positions", "The view is already at its original position"],
  fit: ["Fit the card to the viewing area", "The card already fits the view"],
  "reset-view": ["Restore the card as opened"],
  "export-gif": ["Export the animation as GIF", "Open a card with a timeline and finish any current export"],
  "export-webm": ["Export the animation as WebM", "Requires a timeline, WebM recording support and an idle exporter"],
  "fill-form": ["Fill in the card’s form data", "Open a valid card"],
  "save-original": ["Save the original receipt bytes", "Open and edit a received card"],
  "page-prev": ["Show the previous page", "This is the first page"],
  "page-next": ["Show the next page", "This is the last page"],
  reply: ["Reply to the received document", "Open a complete identifiable receipt"],
  annotate: ["Annotate the received document", "Open a complete identifiable receipt"],
  gpx: ["Export the card’s GPX geometry", "Open a complete card containing GPS geometry"],
  "circuit-at": ["Place the component at the entered coordinates", "Choose a library component"],
  "circuit-place": ["Place a component on the canvas", "Choose a library component"],
  "circuit-wire": ["Wire two pins on the canvas", "Place two connectable pins"],
  "circuit-connect": ["Connect the chosen pins", "Select two different pins"],
  "quill-submit": ["Review the simulated card", "Start replay, select a station and open a valid card"],
  "template-send": ["Review the template before sending", "Complete the template fields"],
  "make-card": ["Open the template in the Designer", "Complete the template fields"],
  "rx-open": ["Open the locally received bulletin", "Receive a complete bulletin first"],
  "quill-last": ["Open the last simulated card", "Simulate a card send first"],
  "quill-start": ["Start the local replay", "Replay is already running"],
  "remove-preset": ["Remove the selected setup", "Select a saved setup"],
  "lookup-custom": ["Insert your wording in the drawing", "Enter the text to insert"],
  "forget-answers": ["Forget saved defaults for this form", "This version has no remembered answers"],
  "zoom-in": ["Zoom in", "The card is at maximum zoom"],
  "zoom-out": ["Zoom out", "The card is at minimum zoom"],
  "orbit-reset": ["Restore the original 3D view", "The model is already in its original orientation"],
  "use-current": ["Use the open card for this send", "Open a card first"],
  "fm-listen": ["Listen for FM bulletins", "Enter your callsign"],
  "fm-text-send": ["Review the message for FM playback", "Enter your callsign and a message of 1–170 bytes"],
  "try-quill": ["Open the QUILL monitor and start the local replay"],
};
const drawing = {select:"Select and move an object", pan:"Pan the card", line:"Drag to draw a line",
  arrow:"Drag from the tail to the arrowhead", rect:"Drag between opposite corners", ellipse:"Drag the ellipse bounds",
  path:"Place path points", polyline:"Place line segments", arc:"Place the arc centre, start and end",
  text:"Place text on the card", icon:"Place a library symbol", image:"Place the selected image",
  chart:"Place a chart", qr:"Place a QR code", pin:"Place a map pin", dim:"Measure between two points",
  part:"Place a schematic component", fill:"Fill the tapped shape with the fill colour"};
const previous = new WeakMap();
function describe(button) {
  const last = previous.get(button);
  const original = button.title === last?.title ? last.original : button.title;
  const label = button.getAttribute("aria-label") || button.textContent.trim() || original;
  const [action, reason, shortcut] = commands[button.id] || [];
  const explanation = button.disabled ? button.dataset.reason || reason || original ||
    (button.closest(".quill-compose") ? "Start replay, choose a station and write a message" :
      button.hasAttribute("data-open-file") ? "Wait for the reader to load" : "Open a valid card and complete the required fields") :
    original || drawing[button.dataset.tool] || action || label;
  const keys = shortcut || button.dataset.shortcut;
  const title = button.disabled && button.dataset.disabledTitle ||
    (button.disabled ? label + " — " : "") + explanation + (keys ? " (" + keys + ")" : "");
  previous.set(button, {original, title});
  if (button.title !== title) button.title = title;
  button.setAttribute("aria-disabled", String(button.disabled));
  if (button.disabled) button.setAttribute("aria-description", button.dataset.disabledTitle || explanation);
  else button.removeAttribute("aria-description");
}
function collect(node, pending) {
  if (!(node instanceof HTMLElement)) return;
  if (node.matches("button")) pending.add(node);
  else for (const button of node.querySelectorAll("button")) pending.add(button);
}
document.querySelectorAll("button").forEach(describe);
new MutationObserver(records => {
  const pending = new Set();
  for (const record of records) {
    const button = record.target.closest?.("button");
    if (button) pending.add(button);
    for (const node of record.addedNodes) collect(node, pending);
  }
  pending.forEach(describe);
}).observe(document.body, {subtree:true, childList:true, attributes:true, attributeFilter:["disabled", "data-reason", "data-disabled-title", "aria-label", "title"]});
