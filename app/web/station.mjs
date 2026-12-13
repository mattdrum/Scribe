// Shared, device-local identity. The profile is applied only to a fresh draft.
const KEY = "scribe.station.v1";
const fields = ["call", "name", "qth", "grid"];
function normalize(data) {
  const profile = Object.fromEntries(fields.map(key => [
    key, typeof data?.[key] === "string" ? data[key].slice(0, key === "grid" ? 4 : 100) : "",
  ]));
  profile.send = ["audio", "qr", "file"].includes(data?.send) ? data.send : "audio";
  return profile;
}
export function station() {
  try {
    return normalize(JSON.parse(localStorage.getItem(KEY)));
  } catch { return normalize(); }
}
export function saveStation(data) {
  const profile = normalize(data);
  localStorage.setItem(KEY, JSON.stringify(profile));
  return profile;
}
export function hasStation() {
  try { return localStorage.getItem(KEY) !== null; }
  catch { return false; }
}
const aliases = {
  call: "call", callsign: "call", operator_call: "call", my_call: "call",
  name: "name", operator_name: "name", my_name: "name",
  qth: "qth", station_location: "qth", my_qth: "qth",
  grid: "grid", grid_square: "grid", maidenhead: "grid",
};
export function profileAnswers(schema) {
  const data = station(), answers = {};
  for (const field of schema.fields) {
    const value = data[aliases[field.id]];
    if (value && ["text", "long"].includes(field.type)) answers[field.id] = value;
  }
  return answers;
}
export function bindStation(onSave, { firstRun } = {}) {
  const dialog = document.createElement("dialog");
  dialog.className = "station-dialog";
  dialog.setAttribute("aria-labelledby", "station-title");
  dialog.innerHTML = `<h2 id="station-title">My station</h2>
    <form class="station-form">
      <div class="input-grid">
        <label>Callsign<input type="text" name="call" maxlength="24" autocomplete="off"></label>
        <label>Operator name<input type="text" name="name" maxlength="100" autocomplete="name"></label>
        <label>Location (QTH)<input type="text" name="qth" maxlength="100"></label>
        <label>Grid square<input type="text" name="grid" maxlength="4" title="4-character grid, e.g. FN31"></label>
        <label>Default send method<select name="send">
          <option value="audio">Audio</option>
          <option value="qr">QR code</option>
          <option value="file">File</option>
        </select></label>
      </div>
      <p role="status"></p><div class="actions"><button class="primary">Save station</button><button type="button">Cancel</button></div>
    </form>`;
  document.body.append(dialog);
  const form = dialog.querySelector("form");
  const status = form.querySelector("[role=status]");
  const secondary = form.querySelector("[type=button]");
  function open(setup = false) {
    const current = station();
    for (const key of [...fields, "send"]) form.elements[key].value = current[key];
    status.textContent = "";
    secondary.textContent = setup ? "Skip" : "Cancel";
    dialog.showModal();
  }
  for (const opener of document.querySelectorAll("[data-station]")) opener.onclick = () => open();
  function dismiss() {
    try {
      if (firstRun && !hasStation()) saveStation({});
    } catch (error) { status.textContent = error.message; return; }
    dialog.close();
  }
  secondary.onclick = dismiss;
  dialog.addEventListener("cancel", event => {
    event.preventDefault();
    dismiss();
  });
  form.onsubmit = event => {
    event.preventDefault();
    const data = Object.fromEntries(fields.map(key => [key, form.elements[key].value.trim()]));
    let saved;
    try {
      saved = saveStation({ ...data, send: form.elements.send.value });
    } catch (error) { status.textContent = error.message; return; }
    dialog.close();
    onSave?.(saved);
  };
  if (firstRun && !hasStation()) open(true);
}
