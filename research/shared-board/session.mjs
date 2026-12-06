// Receiver-local join and activity log. Numbers identify active stations only.
export const silenceLimit = 10 * 60 * 1000;

export function joinCall(doc) {
  const text = doc.chunks
    .flatMap((c) => c.ops || [])
    .filter((op) => op[0] === "TEXT");
  const call = text.length === 1 && /^Join ([A-Z0-9/]+)$/.exec(text[0][2])?.[1];
  if (!call) throw Error("Expected a callsign in the board join message.");
  return call;
}

export function newSession() {
  return { stations: [], host: null, designated: null };
}

export function presentStations(session) {
  return session.stations
    .filter((s) => s.goneAt == null)
    .sort((a, b) => a.joinedAt - b.joinedAt || a.binding - b.binding);
}

export function station(session, number) {
  return session.stations.find((s) => s.number === number && s.goneAt == null);
}

export function expireStations(session, now) {
  const gone = [];
  for (const s of presentStations(session)) {
    if (now - s.lastHeard < silenceLimit) continue;
    s.goneAt = s.lastHeard + silenceLimit;
    gone.push(s.number);
  }
  if (!station(session, session.host)) {
    session.host = presentStations(session)[0]?.number ?? null;
    session.designated = null;
  }
  if (!boundStation(session, session.designated)) session.designated = null;
  return gone;
}

export function joinStation(session, call, now) {
  expireStations(session, now);
  const current = presentStations(session).find((s) => s.call === call);
  if (current) {
    current.lastHeard = now;
    return current.number;
  }
  // The existing FETCH source field carries one octet. Reserve zero locally.
  let number = 1;
  while (station(session, number)) number++;
  if (number > 255) throw Error("All station numbers are in use.");
  session.stations.push({
    number,
    binding: session.stations.length + 1,
    call,
    joinedAt: now,
    lastHeard: now,
  });
  session.host ??= number;
  return number;
}

function boundStation(session, source) {
  const member = source && station(session, source.number);
  return member && member.binding === source.binding ? member : undefined;
}

export function hearStation(session, source, now) {
  expireStations(session, now);
  const member = boundStation(session, source);
  if (member) member.lastHeard = now;
  return member;
}

export function designateSender(session, issuer, sender, now) {
  const member = hearStation(session, issuer, now);
  if (!member || member.number !== session.host) return false;
  if (sender && !boundStation(session, sender)) return false;
  session.designated = sender
    ? { number: sender.number, binding: sender.binding }
    : null;
  return true;
}

export function snapshotSender(session) {
  return (
    boundStation(session, session.designated) ?? presentStations(session)[0]
  );
}

// Call for an observed granted/peer turn, never just on learning a snapshot ID.
export function acceptSnapshotTurn(session, source, now) {
  const sender = hearStation(session, source, now);
  return !!sender && sender === snapshotSender(session);
}
