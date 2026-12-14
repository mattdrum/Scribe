// Shared, device-local identity. The profile is applied only to a fresh draft.
const KEY = "scribe.station.v1";
const fields = ["call", "name", "qth", "grid"];
const replyKeys = ["classic", "minimal", "contest", "pota", "sota", "dx", "sat", "holiday", "swl", "ft8", "eyeball", "ics213"];
function normalize(data) {
  const profile = Object.fromEntries(fields.map(key => [
    key, typeof data?.[key] === "string" ? data[key].slice(0, key === "grid" ? 6 : 100) : "",
  ]));
  if (typeof data?.state === "string") profile.state = data.state;
  if (Array.isArray(data?.groups)) profile.groups = data.groups.filter(group => typeof group === "string");
  profile.send = ["audio", "qr", "file"].includes(data?.send) ? data.send : "audio";
  profile.replies = Object.fromEntries(replyKeys.flatMap(key => {
    const value = data?.replies?.[key];
    return typeof value === "string" && value.length <= 40 ? [[key, value]] : [];
  }));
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
// These keys bind the local station or its contact. Other answers belong to the design.
const contactKeys = new Set(["their_call", "their_name", "their_grid", "their_latlon", "their_dxcc_n",
  "their_state", "their_county", "their_cq_zone", "their_park", "their_summit", "their_ref",
  "their_power", "their_rig", "their_ant", "operator", "qsos", "heard", "qsl_via", "dxcc", "club", "url", "station", "from", "to",
  "grid8", "latlon", "state", "county", "country", "dxcc_n", "cq_zone", "itu_zone", "log_rows",
  "qsl_via_call", "name_r", "age_or_year_lic", "skcc", "net_control", "net_checkin", "net_roster",
  "addressee", "tactical", "club_call", "member_no", "station_desc"]);
export function designSlots(slots) {
  return Object.fromEntries(Object.entries(slots).filter(([key]) =>
    !Object.hasOwn(aliases, key) && !contactKeys.has(key)));
}
export function fillDesignSlots(slots, profile, names = fields) {
  if (!profile || Object.keys(designSlots(slots)).length !== Object.keys(slots).length) return slots;
  const filled = { ...slots };
  for (const name of names) {
    const key = name === "operator" ? "call" : name;
    if (fields.includes(key) && profile[key]) filled[name] = profile[key];
  }
  return filled;
}
export function designAnswers(schema, answers) {
  const saved = { ...answers };
  for (const {id, type} of schema.fields) {
    if (["text", "long"].includes(type) &&
        (Object.hasOwn(aliases, id) || ["their_call", "their_name", "their_grid"].includes(id))) delete saved[id];
  }
  return saved;
}
export function profileAnswers(schema) {
  const data = station(), answers = {};
  for (const field of schema.fields) {
    const value = data[aliases[field.id]];
    if (value && ["text", "long"].includes(field.type)) answers[field.id] = value;
  }
  return answers;
}
export function bindStation(onSave, { firstRun, replyChoices } = {}) {
  const dialog = document.createElement("dialog");
  dialog.className = "station-dialog";
  dialog.setAttribute("aria-labelledby", "station-title");
  dialog.innerHTML = `<h2 id="station-title">My station</h2>
    <form class="station-form">
      <div class="input-grid">
        <label>Callsign<input type="text" name="call" maxlength="24" autocomplete="off"></label>
        <label>Operator name<input type="text" name="name" maxlength="100" autocomplete="name"></label>
        <label>Location (QTH)<input type="text" name="qth" maxlength="100"></label>
        <label>Grid square<input type="text" name="grid" maxlength="6" title="Grid square, e.g. FN31pr"></label>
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
  const replySelects = new Map();
  if (replyChoices) {
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = "Default reply card";
    details.append(summary);
    for (const choice of replyChoices) {
      const label = document.createElement("label");
      const select = document.createElement("select");
      select.add(new Option(choice.key === "ics213" ? "Same form" : "Sender's card", ""));
      for (const option of choice.options) {
        if (option.value !== "") select.add(new Option(option.label, option.value));
      }
      label.append(choice.label, select);
      details.append(label);
      replySelects.set(choice.key, select);
    }
    status.before(details);
  }
  function open(setup = false) {
    const current = station();
    for (const key of [...fields, "send"]) form.elements[key].value = current[key];
    for (const [key, select] of replySelects) {
      select.value = current.replies[key] ?? "";
      if (select.selectedIndex < 0) select.selectedIndex = 0;
      select.dataset.initialValue = select.value;
    }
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
      const current = station();
      const replies = current.replies;
      for (const [key, select] of replySelects) {
        if (select.value === select.dataset.initialValue) continue;
        if (select.value) replies[key] = select.value;
        else delete replies[key];
      }
      saved = saveStation({ ...current, ...data, send: form.elements.send.value, replies });
    } catch (error) { status.textContent = error.message; return; }
    dialog.close();
    onSave?.(saved);
  };
  if (firstRun && !hasStation()) open(true);
}
