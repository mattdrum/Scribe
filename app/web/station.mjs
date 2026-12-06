// Shared, device-local identity. The profile is applied only to a fresh draft.
const KEY = "scribe.station.v1";
const fields = ["call", "name", "qth", "grid"];
export function station() {
  try {
    const data = JSON.parse(localStorage.getItem(KEY)) || {};
    return Object.fromEntries(fields.map(key => [key, typeof data[key] === "string" ? data[key].slice(0, 100) : ""]));
  } catch { return {}; }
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
export function bindStation(onSave) {
  const dialog = document.createElement("dialog");
  dialog.setAttribute("aria-labelledby", "station-title");
  dialog.innerHTML = `<h2 id="station-title">My station</h2>
    <p>Save these details on this device to prefill new cards and matching form fields.</p>
    <form class="station-form">
      <div class="input-grid">
        <label>Callsign<input name="call" maxlength="24" autocomplete="off"></label>
        <label>Operator name<input name="name" maxlength="100" autocomplete="name"></label>
        <label>Location (QTH)<input name="qth" maxlength="100"></label>
        <label>Grid square<input name="grid" maxlength="12"></label>
      </div>
      <p role="status"></p><div class="actions"><button class="primary">Save station</button><button type="button">Cancel</button></div>
    </form>`;
  document.body.append(dialog);
  const form = dialog.querySelector("form");
  const status = form.querySelector("[role=status]");
  for (const opener of document.querySelectorAll("[data-station]")) opener.onclick = () => {
    const current = station();
    for (const key of fields) form.elements[key].value = current[key] || "";
    status.textContent = "";
    dialog.showModal();
  };
  form.querySelector("[type=button]").onclick = () => dialog.close();
  form.onsubmit = event => {
    event.preventDefault();
    const data = Object.fromEntries(fields.map(key => [key, form.elements[key].value.trim()]));
    try {
      localStorage.setItem(KEY, JSON.stringify(data));
    } catch (error) { status.textContent = error.message; return; }
    dialog.close();
    onSave?.(data);
  };
}
