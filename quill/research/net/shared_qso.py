"""A directed message and matching reply between discovered no-net stations."""
from collections import Counter
import random

from discovery import HORIZON, keyed_seconds
from no_net import Message, REPLY, STALE_S
from transport import Inbox, fragments


class DirectedPairs:
    def __init__(self, seed, n, lanes):
        self.seed = seed
        self.n = n
        self.lanes = lanes
        self.frames = {}
        self.responses = {}
        self.pending = {}
        self.completed = set()
        self.attempts = Counter()
        self.receivers = [Inbox() for _ in range(n)]
        self.reply_count = 0

    def opportunities(self):
        for first in range(0,self.n-1,4):
            rng = random.Random(f"direct/{self.seed}/{first}")
            for turn, start in enumerate(range(240,int(HORIZON)-130,180)):
                time = start+rng.uniform(0,85)
                lane = rng.randrange(self.lanes)
                yield time, first, turn, lane, 0., "direct"
                yield time+22, first+1, turn, lane, 0., "reply"
                yield time+44, first, turn, lane, 0., "close"

    def prepare(self, kind, source, turn, nodes, now):
        first = source-1 if kind=="reply" else source
        caller, peer = nodes[first:first+2]
        if kind == "close":
            caller.close_qso(peer.call)
            peer.close_qso(caller.call)
            return None
        if kind == "reply":
            if (first,turn) not in self.pending:
                return None
            self.reply_count += 1
            packet = self.responses[first]
        else:
            if first in self.completed or self.attempts[first]>=4:
                return None
            seen = caller.direct.get(peer.call)
            if seen is None or now-seen[0]>=STALE_S:
                return None
            body = caller.answer(peer.call,1,b"Q"*48,now)
            if first not in self.frames:
                # No prior session binding. Use the explicit DATA header.
                self.frames[first], = fragments(body,(2,source+1,1))
            packet = self.frames[first]
            self.attempts[first] += 1
        return packet, keyed_seconds(134)

    def receive(self, burst, nodes, snr):
        forward = burst.kind=="direct"
        src = burst.source
        dst = src+1 if forward else src-1
        if burst.blocked[dst] or snr[src][dst]<-8:
            return
        _, body = self.receivers[dst].accept(burst.packet)
        if body is not None:
            msg = nodes[dst].receive(body,burst.end)
            assert msg.destination==nodes[dst].call
        if forward:
            nodes[dst].contacts.add(nodes[src].call)
            if src not in self.responses:
                reply = Message(nodes[dst].call,nodes[src].call,1,b"R"*16,REPLY)
                self.responses[src], = fragments(reply.pack(),(2,dst+1,1))
            self.pending[src,burst.sequence] = burst.lane
        else:
            self.completed.add(dst)

    def results(self):
        return dict(qso_offered=len(range(0,self.n-1,4)), qso_requests=sum(self.attempts.values()),
                    qso_delivered=len(self.responses),qso_reply_tx=self.reply_count,qso_confirmed=len(self.completed))
