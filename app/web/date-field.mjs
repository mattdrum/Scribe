// Keep one ISO value for template serialization. The adjacent native picker
// is an alternative input for touch devices and browsers with a calendar.
export function dateField(input) {
  const row = document.createElement("span");
  row.style.cssText = "display:flex;align-items:center;gap:.35rem";
  input.style.cssText = "min-width:0;flex:1";
  input.placeholder = "YYYY-MM-DD";
  input.maxLength = 10;
  input.pattern = "[0-9]{4}-[0-9]{2}-[0-9]{2}";
  const picker = document.createElement("input");
  picker.type = "date";
  picker.min = "2020-01-01";
  picker.setAttribute("aria-label", "Pick date");
  picker.style.cssText = "width:2.5rem;min-width:2.5rem;padding-inline:.25rem";
  picker.value = input.value;
  input.addEventListener("input", () => { picker.value = input.value.trim(); });
  picker.addEventListener("input", event => {
    event.stopPropagation();
    input.value = picker.value;
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
  const label = input.parentElement;
  label.style.cssText = "min-width:0;flex:1";
  label.replaceWith(row);
  row.append(label, picker);
}
