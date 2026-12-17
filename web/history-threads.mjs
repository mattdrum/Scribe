function collectThreads(entries, toMeOnly) {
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
      if (!byId.has(current.reply)) {
        rootId = current.reply;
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

  return [...threads.values()].filter(thread => !toMeOnly || thread.toMe);
}

export function groupThreads(entries, { toMeOnly = false } = {}) {
  const result = collectThreads(entries, toMeOnly);
  for (const thread of result) thread.items.sort((a, b) => a.at - b.at);
  return result.sort((a, b) => b.latestAt - a.latestAt);
}

// Receipts stay in display order. Use thread membership only to decide visibility.
export function receiptHistory(receipts, toMeOnly = false) {
  const targets = new Map();
  for (const {refs} of receipts) {
    if (!refs?.digest) continue;
    for (const length of [8, 10, 12, 16]) {
      const prefix = refs.digest.slice(0, length);
      if (!targets.has(prefix)) targets.set(prefix, refs.digest);
      else if (targets.get(prefix) !== refs.digest) targets.set(prefix, null);
    }
  }
  const notices = new Map();
  const missing = new Set();
  function target(ref, receipt) {
    if (!ref) return;
    if (targets.get(ref.target) === null) {
      notices.set(receipt, "Ambiguous reference");
      return;
    }
    if (targets.has(ref.target)) return targets.get(ref.target);
    const key = ref.target + "/" + (ref.origin || "");
    missing.add(key);
    return key;
  }
  const entries = receipts.map((receipt, index) => ({
    receipt, id: receipt.refs?.digest || receipt, at: -index, toMe: receipt.toMe,
    root: target(receipt.refs?.root, receipt), reply: target(receipt.refs?.reply, receipt),
  }));
  const threads = collectThreads(entries, toMeOnly);
  const visible = new Set();
  for (const thread of threads) {
    const first = thread.items[0].receipt;
    if (missing.has(thread.rootId) && !notices.has(first))
      notices.set(first, "Earlier card not heard");
    for (const entry of thread.items) visible.add(entry.receipt);
  }
  return { visible, notices };
}

export function matchingReceipts(receipts) {
  const { visible } = receiptHistory(receipts, true);
  return receipts.filter(receipt => visible.has(receipt));
}
