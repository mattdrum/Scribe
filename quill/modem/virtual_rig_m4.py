"""M4 offline radio service. All CAT, serial, VOX and audio effects are simulated."""
from dataclasses import asdict, dataclass
import json

import numpy as np

from .radio import Grant


@dataclass(frozen=True)
class Authority:
    net: int
    generation: int
    cycle: int
    controller: str


@dataclass(frozen=True)
class Permit:
    authority: Authority
    grant: Grant


@dataclass(frozen=True)
class Timing:
    backend: str
    rate: int
    keyup: int
    recovery: int
    uncertainty: int
    valid_until: int


class MockRigError(RuntimeError):
    pass


class MockRig:
    """Scripted, in-memory rig only. No sockets, serial device or sound API."""
    def __init__(self, kind, faults=(), cat_replies=()):
        if kind not in ("cat","serial","vox"):
            raise ValueError("unsupported mock PTT backend")
        self.kind = kind
        self.faults = list(faults)
        self.events = []
        self.cat_replies = list(cat_replies)
        self.asserted = False

    def _effect(self, phase, tick, action, detail=None):
        self.events.append((phase,tick,action,detail))
        if self.faults and self.faults[0]==phase:
            self.faults.pop(0)
            raise MockRigError(f"simulated {phase} failure")

    def _cat_reply(self,tick):
        reply = self.cat_replies.pop(0) if self.cat_replies else "RPRT 0"
        self.events.append(("reply",tick,"rigctld_mock_reply",reply))
        if reply!="RPRT 0" and reply!="RPRT 0\n":
            raise MockRigError("rigctld mock did not confirm PTT command")

    def key(self, tick):
        if self.kind=="vox":
            self._effect("key",tick,"authorize_vox_audio")
        else:
            self.asserted=True  # a lost reply is an unknown key state until release
            action,detail = ("rigctld","T 1") if self.kind=="cat" else ("mock_rts","high")
            self._effect("key",tick,action,detail)
            if self.kind=="cat":
                self._cat_reply(tick)

    def audio(self, tick, count):
        if self.kind=="vox":
            self.asserted=True
        self._effect("audio",tick,"mock_samples",count)

    def release(self, tick):
        action,detail = {"cat":("rigctld","T 0"),"serial":("mock_rts","low"),
                         "vox":("close_mock_audio","silent")}[self.kind]
        self._effect("release",tick,action,detail)
        if self.kind=="cat":
            self._cat_reply(tick)
        self.asserted=False

    def probe_idle(self, tick):
        self._effect("probe",tick,"mock_idle_probe")
        return not self.asserted


def permit_from_station(station, slot, rate):
    """Bind a currently heard M3 DATA grant to the simulated sample clock."""
    from .net_m3 import PERIOD
    if type(rate) is not int or rate<=0 or slot not in station.grants():
        raise ValueError("no usable current M3 grant")
    begin = (station.cycle*PERIOD+slot.start)*rate
    end = (station.cycle*PERIOD+slot.end)*rate
    # Conservative tick conversion at unlike clocks.
    start,stop = (begin+999)//1000,end//1000
    return Permit(Authority(station.net,station.generation,station.cycle,station.source),
                  Grant(start*9+slot.lane,start,stop))


def prepare_echo(station):
    """Reference IQ and guard from a current direct beacon; no effect is emitted."""
    from zlib import crc32
    from .net_m3 import ECHO, ECHO_START, GUARD, PERIOD, lanes, render_hf_control
    from .phy import RATE
    b=station.direct
    if (b is None or b.delegate!=station.call or not station.bound
            or station.cycle<=station.claim_cycle+1 or station.cycle==station.conflict_cycle):
        raise ValueError("no current direct-beacon echo permission")
    offset=station.cycle*PERIOD
    start,clear=(offset+ECHO_START)*RATE//1000,(offset+GUARD)*RATE//1000
    authority=Authority(station.net,station.generation,station.cycle,station.source)
    raw=ECHO.pack(b.net,b.generation,b.cycle,b.mask)
    if not station.compact:
        raw=b"\x32"+raw
    packet=raw+crc32(raw).to_bytes(4,"big")
    wave=render_hf_control(packet)
    # Nominal in-memory IQ gain only, unrelated to hardware calibration.
    wave=wave*(.75/max(1.,np.max(np.abs(wave))))
    return Permit(authority,Grant(start*9+lanes(b.mask)[-1],start,clear)),wave


class RadioService:
    """A virtual, explicit arm/execute/release service. Failures latch disarm."""
    def __init__(self, backend, rate):
        if type(backend) is not MockRig or type(rate) is not int or rate<=0:
            raise ValueError("this service accepts only an in-memory rig and positive sample clock")
        self.backend, self.rate = backend,rate
        self.authority = None
        self.last_authority = None
        self.tick = 0
        self.fault = False
        self.used = set()
        self.events = []

    def _event(self, name, tick, **detail):
        self.events.append(dict(event=name,tick=tick,**detail))

    def set_authority(self, authority):
        if authority is not None and type(authority) is not Authority:
            raise TypeError("authority must come from the validated control layer")
        old=self.last_authority
        if authority is not None and (self.fault or (old is not None and
                (authority.net!=old.net or authority.cycle<old.cycle
                 or authority.generation<old.generation or
                 (authority.generation==old.generation and authority.controller!=old.controller)))):
            self._event("authority_rejected",self.tick)
            return False
        if self.authority!=authority:
            self._event("authority",self.tick,value=None if authority is None else asdict(authority))
        self.authority=authority
        if authority is not None:
            self.last_authority=authority
        return True

    def _preflight(self, permit, wave, timing, now):
        if self.fault:
            return "fault_latched",None
        if (type(permit) is not Permit or type(permit.grant) is not Grant
                or self.authority is None or permit.authority!=self.authority):
            return "no_current_grant",None
        if (type(timing) is not Timing or timing.rate!=self.rate
                or timing.backend!=self.backend.kind
                or any(type(v) is not int or v<0 for v in
                       (timing.keyup,timing.recovery,timing.uncertainty,timing.valid_until))):
            return "missing_or_wrong_timing",None
        g=permit.grant
        if any(type(v) is not int or v<0 for v in (g.number,g.start,g.clear_by,now)):
            return "invalid_grant_time",None
        token=permit.authority,g.number
        if token in self.used:
            return "grant_consumed",None
        if (wave.ndim!=1 or not len(wave) or not np.issubdtype(wave.dtype,np.number)
                or not np.isfinite(wave).all()):
            return "invalid_audio",None
        if np.max(np.abs(wave))>1:
            return "clipping",None
        key=max(g.start,now,self.tick)
        audio=key+timing.keyup
        release=audio+len(wave)
        clear=release+timing.recovery
        if timing.valid_until<clear:
            return "stale_timing",None
        if clear+timing.uncertainty>g.clear_by:
            return "would_exceed_guard",None
        return None,(token,key,audio,release,clear)

    def execute(self, permit, samples, timing, *, now):
        wave=np.asarray(samples)
        reason,plan=self._preflight(permit,wave,timing,now)
        if reason:
            self._event("suppressed",self.tick,reason=reason)
            return False
        token,key,audio,release,clear=plan
        # Never reuse a grant after an ambiguous command or partial effect.
        self.used.add(token)
        self._event("accepted",key,grant=permit.grant.number,
                    predicted_clear=clear,guard=permit.grant.clear_by)
        failed=False
        attempt=key
        try:
            self.backend.key(key)
            attempt=audio
            self.backend.audio(audio,len(wave))
        except MockRigError as exc:
            failed=True
            self._event("backend_error",attempt,reason=str(exc))
        if failed:
            release=attempt
            clear=release+timing.recovery
        attempt=release
        try:
            self.backend.release(release)
            attempt=clear
            if not self.backend.probe_idle(clear):
                raise MockRigError("mock rig could not confirm idle")
        except MockRigError as exc:
            failed=True
            self._event("unverified_release",attempt,reason=str(exc))
        self.tick=clear
        if failed:
            self.fault=True
            self.set_authority(None)
            self._event("fault_latched",clear)
            return False
        self._event("rx_ready",clear)
        return True

    def recover(self):
        """Operator-supplied explicit simulation reset; no implicit rekey."""
        if not self.fault:
            return True
        try:
            self.backend.release(self.tick)
            if not self.backend.probe_idle(self.tick):
                return False
        except MockRigError:
            self._event("recover_failed",self.tick)
            return False
        self.fault=False
        self._event("recovered_disarmed",self.tick)
        return True

    def export(self):
        return json.dumps(dict(version=1,mode="offline_mock",rate=self.rate,
                               actions=self.events,backend_actions=self.backend.events),
                          separators=(",",":"),sort_keys=True)


def audit_export(blob):
    """Read a versioned diagnostics export and check its scheduling invariants."""
    record=json.loads(blob)
    if record.get("mode")!="offline_mock" or record.get("version")!=1:
        raise ValueError("unsupported diagnostic trace")
    if type(record.get("rate")) is not int or record["rate"]<=0:
        raise ValueError("invalid trace sample rate")
    prior=-1
    pending=None
    accepted=ready=suppressed=faulted=0
    for action in record["actions"]:
        tick=action["tick"]
        if type(tick) is not int or tick<prior:
            raise ValueError("nonmonotonic trace")
        prior=tick
        kind=action["event"]
        if kind=="accepted":
            if pending is not None or not tick<=action["predicted_clear"]<=action["guard"]:
                raise ValueError("accepted trace action violates grant")
            pending=action["predicted_clear"]
            accepted+=1
        elif kind=="rx_ready":
            if pending is None or tick!=pending:
                raise ValueError("RX-ready event without matching accepted grant")
            pending=None
            ready+=1
        elif kind=="fault_latched":
            if pending is None:
                raise ValueError("fault event without accepted grant")
            pending=None
            faulted+=1
        elif kind=="suppressed":
            suppressed+=1
    if pending is not None:
        raise ValueError("incomplete transmit trace")
    return dict(accepted=accepted,ready=ready,suppressed=suppressed,faulted=faulted)


SCENARIOS=("pass","late","clipped","release-failure","missing-beacon","stale-calibration","audio-failure")


def run_bench(ptt, scenario, *, compact=True):
    """Integrated QUILL CLI simulator for a real reference echo waveform."""
    from .net_m3 import Beacon, Station, ECHO_START
    from .phy import RATE

    if scenario not in SCENARIOS:
        raise ValueError("unsupported mock Bench scenario")
    fault={"release-failure":("release",),"audio-failure":("audio",)}.get(scenario,())
    rig=MockRig(ptt,fault)
    s=RadioService(rig,RATE)
    member=Station("N3SIM","N0SIM",("N1SIM","N4SIM"),compact=compact)
    member.advance(0)
    if scenario!="missing-beacon":
        member.hear_beacon(Beacon(1,1,0,"N0SIM",0x82,admissions=(member.call,),delegate=member.call))
        permit,wave=prepare_echo(member)
        s.set_authority(permit.authority)
    else:
        permit,wave=None,np.zeros(1)
    tail=(940 if compact else 684)*RATE//1000
    timing=Timing(ptt,RATE,RATE//2,tail,0,
                  (88 if scenario=="stale-calibration" else 90)*RATE)
    if scenario=="clipped":
        wave[0]=1.01
    now=ECHO_START*RATE//1000 + (RATE//1000 if scenario=="late" else 0)
    ok=s.execute(permit,wave,timing,now=now)
    record=s.export()
    return dict(status="ready" if ok else "fault" if s.fault else "suppressed",
                profile="compact" if compact else "legacy",iterations=audit_export(record)),record


def main():
    import argparse

    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ptt",choices=("cat","serial","vox"),default="cat")
    p.add_argument("--fail-release",action="store_true")
    p.add_argument("--audit",help="read a saved offline diagnostics JSON trace")
    args=p.parse_args()
    if args.audit:
        from pathlib import Path
        print(json.dumps(audit_export(Path(args.audit).read_text()),sort_keys=True))
        return
    rig=MockRig(args.ptt,("release",) if args.fail_release else ())
    service=RadioService(rig,8000)
    authority=Authority(1,2,8,"N0SIM")
    service.set_authority(authority)
    service.execute(Permit(authority,Grant(1,10000,18000)),np.full(800,.2),
                    Timing(args.ptt,8000,2400,2400,40,23000),now=10000)
    print(service.export())
    if service.fault:
        raise SystemExit(2)


if __name__=="__main__":
    main()
