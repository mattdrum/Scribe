// Board membership is local delivery evidence. Only the host issues wire assignments.
export const silenceLimit = 600_000;

// Anchor page-local ticks to this loopback desk's steady clock across reloads.
export function receiveClock(anchor, ticks = () => performance.now()) {
  const start = ticks();
  return () => anchor + (ticks() - start);
}

function textOp(doc) {
  const ops = doc.chunks.filter((c) => c.type === "D").flatMap((c) => c.ops);
  return ops.length === 1 && ops[0][0] === "TEXT" ? ops[0][2] : "";
}

export function joinCall(doc) {
  const call = /^Join ([A-Z0-9/]+)$/.exec(textOp(doc))?.[1];
  if (!call) throw Error("Expected a callsign in the board join message.");
  return call;
}

export function newSession() {
  return {
    stations: [],
    pending: [],
    highestSequence: 0,
    host: null,
    designated: null,
    needsDesignation: false,
  };
}

export function presentStations(session) {
  return session.stations
    .filter((s) => s.goneAt == null)
    .sort((a, b) => a.sequence - b.sequence);
}

export function station(session, number) {
  return session.stations.find((s) => s.number === number && s.goneAt == null);
}

function boundStation(session, source) {
  const member = source && station(session, source.number);
  return member && member.binding === source.binding ? member : undefined;
}

// A received higher assignment may precede the missing lower sequences.
export function rosterComplete(session) {
  return (
    !session.conflict && session.stations.length === session.highestSequence
  );
}

export function hostStation(session) {
  return rosterComplete(session) ? station(session, session.host) : undefined;
}

export function expireStations(session, now) {
  session.pending = session.pending.filter(
    (p) => now - p.joinedAt < silenceLimit,
  );
  const gone = [];
  for (const s of presentStations(session)) {
    if (now - s.lastHeard < silenceLimit) continue;
    s.goneAt = s.lastHeard + silenceLimit;
    gone.push(s.number);
  }
  if (!station(session, session.host)) {
    session.host = rosterComplete(session)
      ? (presentStations(session)[0]?.number ?? null)
      : null;
    session.designated = null;
    session.needsDesignation = false;
  } else if (session.designated && !boundStation(session, session.designated)) {
    session.designated = null;
    session.needsDesignation = true;
  }
  return gone;
}

export function receiveJoin(session, receipt, binding, now) {
  expireStations(session, now);
  const call = joinCall(receipt.doc);
  if (
    [...session.stations, ...session.pending].some(
      (s) =>
        s.joinId === receipt.id ||
        s.binding === binding ||
        (s.call === call && s.goneAt == null),
    )
  )
    return false;
  session.pending.push({
    joinId: receipt.id,
    joinHex: receipt.hex,
    call,
    binding,
    joinedAt: now,
  });
  return true;
}

export function nextAssignment(session) {
  if (!rosterComplete(session))
    throw Error("Waiting for the complete host roster.");
  let number = 1;
  while (station(session, number)) number++;
  if (number > 255) throw Error("All station numbers are in use.");
  const sequence = session.highestSequence + 1;
  if (!Number.isSafeInteger(sequence))
    throw Error("Board join sequence exhausted.");
  return { number, sequence };
}

export function receiveAssignment(session, receipt, issuer, now) {
  expireStations(session, now);
  const match = /^([1-9][0-9]*) ([1-9][0-9]*)$/.exec(textOp(receipt.doc));
  const [quote] = receipt.refs;
  if (
    !match ||
    receipt.refs.length !== 1 ||
    quote.rel !== 1 ||
    quote.range != null ||
    !/^[a-f0-9]{16}$/.test(quote.id)
  )
    return;
  const number = Number(match[1]),
    sequence = Number(match[2]);
  if (number > 255 || !Number.isSafeInteger(sequence)) return;
  // Replayed evidence neither opens a new tenure nor refreshes the host's lease.
  if (session.stations.some((s) => s.assignmentId === receipt.id)) return;
  const join = session.pending.find((s) => s.joinId === quote.id);
  if (!join || now - join.joinedAt >= silenceLimit) return;
  const host = station(session, session.host);
  if (host) {
    if (boundStation(session, issuer) !== host) return;
  } else if (
    presentStations(session).length ||
    !rosterComplete(session) ||
    issuer?.binding !== join.binding ||
    issuer?.number !== number ||
    number !== 1 ||
    sequence !== session.highestSequence + 1
  )
    return;
  if (
    station(session, number) ||
    session.stations.some((s) => s.sequence === sequence)
  ) {
    session.conflict = true;
    return;
  }
  if (host) host.lastHeard = now;
  session.pending = session.pending.filter((s) => s !== join);
  const member = {
    ...join,
    number,
    sequence,
    assignmentId: receipt.id,
    assignmentHex: receipt.hex,
    lastHeard: join.joinedAt,
  };
  session.stations.push(member);
  session.highestSequence = Math.max(session.highestSequence, sequence);
  session.host ??= number;
  return member;
}

export function hearStation(session, source, now) {
  expireStations(session, now);
  const member = boundStation(session, source);
  if (member) member.lastHeard = now;
  return member;
}

// Capture authority once, before the receipt can enter the projection or audit log.
export function admitTurn(session, source, now) {
  const member = hearStation(session, source, now);
  if (!member) return;
  return {
    author: member.call,
    src: member.number,
    binding: member.binding,
    sequence: member.sequence,
    rosterIncomplete: !rosterComplete(session),
    hostCall: hostStation(session)?.call,
    admittedAt: now,
  };
}

export function designateSender(session, issuer, sender, now) {
  const member = hearStation(session, issuer, now);
  if (!member || member !== hostStation(session)) return false;
  if (sender && !boundStation(session, sender)) return false;
  session.needsDesignation = false;
  session.designated = sender
    ? { number: sender.number, binding: sender.binding }
    : null;
  return true;
}

export function snapshotSender(session) {
  if (session.needsDesignation || !hostStation(session)) return;
  return (
    boundStation(session, session.designated) ?? presentStations(session)[0]
  );
}

export function acceptSnapshotTurn(session, source, now) {
  const sender = hearStation(session, source, now);
  return !!sender && sender === snapshotSender(session);
}
