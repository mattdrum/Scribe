export function groupThreads(entries, { toMeOnly = false } = {}) {
  const byId = new Map(entries.map(entry => [entry.id, entry]));
  const resolved = new Map();
  const threads = new Map();

  for (const entry of entries) {
    const path = new Set();
    let current = entry;
    let rootId;
    while (current && !path.has(current.id)) {
      if (resolved.has(current.id)) {
        rootId = resolved.get(current.id);
        break;
      }
      path.add(current.id);
      if (current.root !== undefined || current.reply === undefined) {
        rootId = current.root ?? current.id;
        break;
      }
      current = byId.get(current.reply);
    }
    // Cache failed lookups too, so each entry can fall back to its own ID.
    for (const id of path) resolved.set(id, rootId);
    rootId ??= entry.id;

    if (!threads.has(rootId)) {
      threads.set(rootId, { rootId, items: [], toMe: false, latestAt: entry.at });
    }
    const thread = threads.get(rootId);
    thread.items.push(entry);
    thread.toMe ||= entry.toMe;
    thread.latestAt = Math.max(thread.latestAt, entry.at);
  }

  const result = [...threads.values()].filter(thread => !toMeOnly || thread.toMe);
  for (const thread of result) thread.items.sort((a, b) => a.at - b.at);
  return result.sort((a, b) => b.latestAt - a.latestAt);
}
