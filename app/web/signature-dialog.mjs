import { signatureWarning } from "./document-session.mjs";

let pending;
export function confirmUnsignedEdit() {
  if (pending) return pending;
  const dialog = document.createElement("dialog");
  dialog.setAttribute("aria-labelledby", "signed-edit-heading");
  const heading = document.createElement("h2");
  heading.id = "signed-edit-heading";
  heading.textContent = "Edit a signed document?";
  const message = document.createElement("p");
  message.textContent = signatureWarning;
  const form = document.createElement("form");
  form.method = "dialog";
  for (const [value, label] of [
    ["cancel", "Cancel"],
    ["confirm", "Confirm unsigned edit"],
  ]) {
    const button = document.createElement("button");
    button.type = "submit";
    button.value = value;
    button.textContent = label;
    if (value === "cancel") button.autofocus = true;
    form.append(button);
  }
  dialog.append(heading, message, form);
  document.body.append(dialog);
  pending = new Promise((resolve) =>
    dialog.addEventListener(
      "close",
      () => {
        const approved = dialog.returnValue === "confirm";
        dialog.remove();
        pending = null;
        resolve(approved);
      },
      { once: true },
    ),
  );
  dialog.showModal();
  return pending;
}
