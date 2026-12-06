export function renderHistory(host, session, jump) {
  if (!host || !session) return;
  const paint = () => {
    const list = host.querySelector("ol"),
      { labels, current } = session.history;
    const nodes = labels.map((label, i) => {
      const row = document.createElement("li"),
        button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      if (i === current) button.setAttribute("aria-current", "step");
      button.onclick = () => jump(i);
      row.append(button);
      return row;
    });
    list.replaceChildren(...nodes);
  };
  host.ontoggle = () => {
    if (host.open) paint();
  };
  if (host.open) paint();
}
