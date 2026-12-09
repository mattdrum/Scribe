"""A human at a local Linux console owns each test burst, with optional locally armed narrow ACK replies."""

import argparse
import contextlib
import fcntl
import json
import math
import multiprocessing
import os
from pathlib import Path
import re
import select
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import termios
import time
import tty
import uuid

import numpy as np

from . import announcement, audio, guard, logbook, profiles
from quill.modem.lanes import scan, COMPACT_WIRE
from quill.modem.station import Receiver
from no_net import ADDRESS, DIRECT, REPLY, Heartbeat, Message, read_call
from transport import ACK, COMPACT, CRC

COMMANDS = """settings | testing on|off | arm | disarm | quit
peer NET SOURCE                     select a locally agreed station binding
load DEST FIRST_OBJECT TEXT_FILE    prepare a readable directed message
load-scribe DEST FIRST_OBJECT FILE   prepare a validated binary SCRIBE stream
save-scribe SOURCE FIRST COUNT FILE  save completed directed SCRIBE as a local file
auto-ack CALL LANE | auto-ack off    authorize a locally controlled interrogator
listen LANE data|ack|id [final]         receive one 26-second grant, final closes an auto reply
send BURST_ID LANE data INDEX [final]   one prepared fragment
send BURST_ID LANE ack|identity|tone|two-tone [final]
send BURST_ID LANE id              identify and close the local communication
send BURST_ID LANE id periodic     send a due standalone ID and continue the exchange
far BURST_ID ok|miss [OFFSET_HZ]  record a confirmed far-end observation
object ok|miss BYTES SECONDS SNR  record the far-end complete-object result
Press Escape while keyed to abort and disarm."""


def local_console():
    if (
        os.environ.get("CI")
        or any(os.environ.get(k) for k in ("SSH_CONNECTION", "SSH_TTY", "SSH_CLIENT"))
        or not sys.stdin.isatty()
        or not sys.stdout.isatty()
        or os.fstat(0).st_rdev != os.fstat(1).st_rdev
    ):
        return False
    # Require a physical Linux virtual terminal. A local or remote PTY cannot key.
    name = os.ttyname(0)
    if not re.fullmatch(r"/dev/tty[1-9][0-9]*", name):
        return False
    return Path("/sys/class/tty/tty0/active").read_text().strip() == Path(name).name


def configuration(path):
    with path.open() as f:
        info = os.fstat(f.fileno())
        if (
            info.st_uid != os.getuid()
            or info.st_mode & 0o077
            or not stat.S_ISREG(info.st_mode)
        ):
            raise ValueError("use a private, owner-only local config")
        cfg = json.load(f)
    audio.validate_call(cfg["call"])
    Heartbeat(cfg["call"], cfg["grid"], 0).pack()
    for key, limit in (
        ("burst_limit_s", guard.BURST_CAP),
        ("session_limit_s", guard.SESSION_CAP),
        ("wall_limit_s", guard.SESSION_WALL),
    ):
        if not 0 < cfg[key] <= limit:
            raise ValueError(f"{key} must be positive and at most {limit}")
    for key in ("input", "output"):
        if not re.fullmatch(r"(?:plug)?hw:[A-Za-z0-9_,=.-]+", cfg[key]):
            raise ValueError("use explicit local ALSA hw: or plughw: endpoints")
    cfg["rig"] = profiles.resolve(cfg)
    cfg.setdefault("ptt", cfg["rig"]["default_ptt"])
    if cfg["ptt"] not in ("cat", "rts", "dtr", "vox"):
        raise ValueError("unknown PTT method")
    if cfg["ptt"] == "cat" and not 1 <= cfg["rigctld_port"] <= 65535:
        raise ValueError("invalid local rigctld port")
    if cfg["ptt"] in ("rts", "dtr") and not str(
        Path(cfg["serial"]).resolve()
    ).startswith("/dev/tty"):
        raise ValueError("choose a local serial control device")
    if not 0 < cfg["quiet_band_rms"] < 0.25:
        raise ValueError("set the station quiet reference in RMS/full scale")
    return cfg


def record(cfg, seconds):
    pcm = subprocess.run(
        [
            "arecord",
            "-q",
            "-D",
            cfg["input"],
            "-t",
            "raw",
            "-f",
            "S16_LE",
            "-c",
            "1",
            "-r",
            str(audio.RATE),
            "-d",
            str(seconds),
        ],
        capture_output=True,
        timeout=seconds + 2,
        check=True,
    ).stdout
    samples = np.frombuffer(pcm, dtype="<i2")
    if len(samples) != audio.RATE * seconds:
        raise ValueError("short RX audio")
    return samples


@contextlib.contextmanager
def single_key():
    original = termios.tcgetattr(0)
    try:
        tty.setcbreak(0)
        yield
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, original)


def key_one(cfg, samples, allowance):
    """Fork a watchdog without a second copy of the parent's pipe endpoint."""
    with tempfile.TemporaryFile() as raw, single_key():
        raw.write(samples.tobytes())
        raw.seek(0)
        parent, child = multiprocessing.Pipe()
        pid = os.fork()
        if pid == 0:
            parent.close()
            try:
                guard.supervise(child, cfg, raw, allowance)
            finally:
                os._exit(0)
        child.close()
        started = time.monotonic()
        state = "watchdog-lost"
        try:
            parent.send("go")
            while True:
                if parent.poll(0.04):
                    state, elapsed = parent.recv()
                    if state != "keyed":
                        return state, elapsed
                    print("\r*** TX ACTIVE ***    ESC = ABORT", flush=True)
                abort = bool(
                    select.select([0], [], [], 0)[0] and os.read(0, 1) == b"\x1b"
                )
                if abort or not local_console():
                    parent.send("stop")
                    if parent.poll(1.5):
                        state, elapsed = parent.recv()
                        if state != "keyed":
                            return state, elapsed
                    return "dekey-unconfirmed", time.monotonic() - started
                parent.send("alive")
                if time.monotonic() - started > allowance + 1:
                    return "dekey-unconfirmed", time.monotonic() - started
        finally:
            parent.close()  # EOF dekeys even on KeyboardInterrupt or a dead front end.
            os.waitpid(pid, 0)
            print("TX stopped. Verify the rig is in RX.", flush=True)


def id_placement(now, epoch, final, burst_limit):
    # Reserve a complete worst-case key-down plus one further one to start the next ID.
    # The same clock applies to manually initiated emissions and authorized ACK replies.
    due = epoch is not None and now - epoch + 2 * burst_limit >= 600
    if due and final:
        return "both"
    if final:
        return "end"
    return "start" if due else "none"


class Console:
    def __init__(self, cfg, args):
        self.cfg, self.args = cfg, args
        self.cfg["expected_frequency"] = args.dial_hz
        self.binding = (args.net, args.source)
        self.rx = Receiver(self.binding, cfg["call"])
        self.peers = {self.binding: self.rx}
        self.frames = []
        self.ack = None
        self.used = set()
        self.armed = False
        self.auto_peer = None
        self.id_options = announcement.Settings()
        self.lockout = False
        self.used_s = 0.0
        self.start = time.monotonic()
        self.id_epoch = None
        self.open_exchange = False
        self.session = uuid.uuid4().hex

    def log(self, event, **fields):
        logbook.append(
            self.args.log,
            session=self.session,
            exchange=self.args.exchange,
            event=event,
            net=self.binding[0],
            source=self.binding[1],
            dial_hz=self.args.dial_hz,
            watts=self.args.watts,
            **fields,
        )

    def disarm(self):
        self.armed = False
        self.auto_peer = None

    def eligible_reply(self, event, lane):
        if not self.armed or self.auto_peer is None or self.auto_peer[1] != lane:
            return False
        # Fragment zero carries the directed envelope. Until it arrives, a compact
        # binding alone cannot distinguish the addressed interrogator and recipient.
        assembly = self.rx.inbox.objects[event["key"]]
        first = assembly.parts.get(0, b"")
        if len(first) < ADDRESS.size:
            return False
        kind, src, dst, number, hops = ADDRESS.unpack_from(first)
        return (
            kind in (DIRECT, REPLY)
            and hops == 0
            and number == event["key"][2]
            and read_call(src) == self.auto_peer[0]
            and read_call(dst) == self.cfg["call"]
        )

    def listen(self, lane, mode, final=False):
        reply = None
        wire = {"data": COMPACT_WIRE, "ack": ACK.size + CRC.size, "id": None}[mode]
        if mode == "data":
            self.ack = None
        first = round(time.monotonic() * audio.RATE)
        iq = audio.to_iq(record(self.cfg, 48 if mode == "id" else 26))
        for received in scan(
            iq,
            first,
            self.binding,
            scheduled_lanes={lane: wire} if wire else None,
            peer=self.rx.carrier if wire else None,
        ):
            if received.lane != lane or (wire and len(received.raw) != wire):
                continue
            if mode == "id" and len(received.raw) not in (
                *announcement.announce.LENGTHS,
                16,
                28,
            ):
                continue
            event = self.rx.accept(received)
            if event["kind"] == "announcement":
                print(
                    announcement.display(event["text"])
                    if sys.stdout.isatty()
                    else event["text"]
                )
                self.log(
                    "rx-announcement",
                    lane=lane,
                    mode="id",
                    burst=f"rx-{received.tick}",
                    result="decoded",
                    state=event["text"],
                    snr_db=received.snr_db,
                )
            if event["kind"] == "data":
                self.ack = event["ack"]
                if self.eligible_reply(event, lane):
                    reply = self.ack
                if event.get("body") is not None:
                    message = Message.unpack(event["body"])
                    print(
                        message.source,
                        message.destination,
                        message.number,
                        ascii(message.body),
                    )
            print(event["kind"], "offset Hz", self.rx.carrier.frequency_hz)
            self.log(
                "rx",
                lane=lane,
                mode=mode,
                result=event["kind"],
                offset_hz=self.rx.carrier.frequency_hz,
                snr_db=received.snr_db,
            )

        if reply is not None:
            self.send("auto-" + uuid.uuid4().hex, lane, "ack", final=final, reply=reply)

    def send(
        self, burst, lane, mode, index=None, final=False, *, reply=None, periodic=False
    ):
        if self.lockout or not self.armed or not local_console():
            raise ValueError("TX requires the armed active local console")
        profiles.confirm(self.cfg["rig"], self.cfg, self.args.dial_hz)
        if burst in self.used or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", burst):
            raise ValueError("choose a unique burst ID for this exchange")
        automatic = reply is not None
        if automatic and (
            mode != "ack" or self.auto_peer is None or lane != self.auto_peer[1]
        ):
            raise ValueError(
                "only locally authorized ACK replies can use automatic control"
            )
        packet = None
        if mode == "ack":
            if self.ack is None:
                raise ValueError("no bound incoming DATA available to acknowledge")
            packet = reply if automatic else self.ack
        elif mode == "identity":
            packet = Heartbeat(self.cfg["call"], self.cfg["grid"], 0).pack()
        elif mode == "data":
            if index is None or not 0 <= index < len(self.frames):
                raise ValueError("select a loaded fragment")
            packet = self.frames[index][2]
        if periodic and (mode != "id" or final or not self.open_exchange):
            raise ValueError("periodic ID requires an ongoing communication")
        final = final or (mode == "id" and not periodic)
        common = dict(burst=burst, lane=lane, mode=mode)
        # Confirm before listening so a slow prompt cannot stale the clear-channel check.
        if not automatic and input(f"{mode} on lane {lane}. Type SEND: ") != "SEND":
            return
        now = time.monotonic()
        placement = id_placement(now, self.id_epoch, final, self.cfg["burst_limit_s"])
        if periodic and placement != "start":
            raise ValueError("the periodic ID is not yet due")
        samples = audio.pcm(mode, lane, self.cfg["call"], packet, id_at=placement)
        spec = audio.spectrum(samples)
        if (
            max(spec.width, spec.obw99) > 2800
            or self.args.dial_hz + spec.low < self.args.segment_low
            or self.args.dial_hz + spec.high > self.args.segment_high
        ):
            raise ValueError("emission exceeds approved edges or 2.8 kHz")
        if automatic and (
            not spec.width <= 500
            or not any(
                lo <= self.args.segment_low < self.args.segment_high <= hi
                for lo, hi in profiles.BANDS
            )
        ):
            raise ValueError(
                "automatic ACK requires at most 500 Hz in the selected US data segment"
            )
        duration = len(samples) / audio.RATE
        busy, ratio = audio.busy(record(self.cfg, 2), self.cfg["quiet_band_rms"], lane)
        override = ""
        if busy and automatic:
            self.log("busy-block", state="automatic", **common)
            return
        if busy:
            reason = input(
                f"Busy ({ratio:.1f}x quiet RMS). Type OVERRIDE and a reason or return: "
            )
            if not reason.startswith("OVERRIDE ") or not reason[9:].strip():
                self.log("busy-block", **common)
                return
            override = reason[9:].strip()
            self.log("busy-override", override=override, **common)
        if mode == "id" and self.cfg.get("ptt") != "vox":
            trailer = self.id_options.trailer(self.cfg["call"], lane)
            if trailer is not None:
                extra_samples = audio.pcm(
                    mode,
                    lane,
                    self.cfg["call"],
                    trailer=trailer,
                )
                seconds = len(extra_samples) / audio.RATE
                remaining = min(
                    self.cfg["burst_limit_s"],
                    guard.BURST_CAP,
                    self.cfg["session_limit_s"] - self.used_s,
                    self.start + self.cfg["wall_limit_s"] - time.monotonic(),
                )
                fits = seconds + 0.25 <= remaining
                if (
                    fits
                    and self.id_epoch is not None
                    and placement not in ("start", "both")
                ):
                    fits = time.monotonic() - self.id_epoch + seconds < 600
                if fits:
                    edges = audio.spectrum(extra_samples)
                    fits = (
                        max(edges.width, edges.obw99) <= 2800
                        and self.args.segment_low <= self.args.dial_hz + edges.low
                        and self.args.dial_hz + edges.high <= self.args.segment_high
                    )
                if fits:
                    samples, duration = extra_samples, seconds
                else:
                    self.log(
                        "announcement-skipped",
                        state="announcement did not fit",
                        **common,
                    )
        limit = min(
            self.cfg["burst_limit_s"],
            self.cfg["session_limit_s"] - self.used_s,
            self.start + self.cfg["wall_limit_s"] - time.monotonic(),
            duration + 1.0,
        )
        if limit < duration + 0.25 or not local_console():
            raise ValueError("insufficient safe key-down or session budget")
        if (
            self.id_epoch is not None
            and placement not in ("start", "both")
            and time.monotonic() - self.id_epoch + duration >= 600
        ):
            raise ValueError(
                "ID came due while waiting. Repeat the grant for an identified burst"
            )
        self.used.add(burst)
        self.log(
            "start",
            state="automatic" if automatic else "requested",
            override=override,
            **common,
        )
        self.used_s += limit  # Reserve before starting. Failures cannot restore unobserved airtime.
        self.armed = False
        self.open_exchange = True
        if self.id_epoch is None:
            self.id_epoch = now
        print("PTT REQUESTED    ESC = ABORT", flush=True)
        status, elapsed = key_one(self.cfg, samples, limit)
        if status == "sent":
            self.used_s -= max(0.0, limit - elapsed)
            self.armed = True
            if final:
                self.auto_peer = None
                self.open_exchange = False
                self.id_epoch = None
            elif placement == "start":
                self.id_epoch = now
        if status != "sent":
            self.disarm()
        if "unconfirmed" in status.lower():
            self.lockout = True
        self.log(
            "end",
            state=status,
            duration_s=round(elapsed, 4),
            id_sent=(
                self.cfg["call"]
                if status == "sent" and (mode == "id" or placement != "none")
                else ""
            ),
            **common,
        )

    def show_settings(self):
        if not self.id_options.testing:
            print("Normal station mode. Testing mode is off.")
            return
        option = self.id_options
        call = self.cfg["call"]
        trailer = announcement.render(call, 4, option.text, option.wpm)
        total = len(audio.pcm("id", 4, call, trailer=trailer)) / audio.RATE
        print(
            f"TESTING MODE · Announce with station ID {'on' if option.enabled else 'off'}"
            f" · {option.wpm} WPM · adds {len(trailer)/audio.RATE:.3f} s"
            f" · {call} standalone total {total:.3f} s with announcement"
        )
        print('announce on|off [WPM ["SHORT TEXT"]] · testing off')

    def save_scribe(self, source, first, count, path):
        from scribe import format as fmt

        if not 0 <= first < 256 or not 1 <= count <= 256 - first:
            raise ValueError("invalid agreed object range")
        source = audio.validate_call(source)
        parts = []
        for obj in range(first, first + count):
            state = self.rx.inbox.objects.get((*self.binding, obj))
            if state is None or not state.complete:
                raise ValueError("receive all agreed objects first")
            msg = Message.unpack(
                b"".join(state.parts[i] for i in range(len(state.parts)))
            )
            if (msg.source, msg.destination, msg.number) != (
                source,
                self.cfg["call"],
                obj,
            ):
                raise ValueError(
                    "received envelope differs from the agreed endpoints or number"
                )
            parts.append(msg.body)
        payload = b"".join(parts)
        audio.validate_scribe(payload)
        # Stage the private file first. An existing destination is never replaced.
        with tempfile.NamedTemporaryFile(dir=path.parent) as out:
            out.write(fmt.as_file(payload))
            out.flush()
            os.link(out.name, path)

    def command(self, words):
        cmd, *a = words
        if cmd == "settings" and not a:
            self.show_settings()
        elif cmd == "testing" and a in (["on"], ["off"]):
            self.id_options = announcement.Settings()
            if (
                a == ["on"]
                and local_console()
                and input("Experimental Testing mode. Type TESTING: ") == "TESTING"
            ):
                self.id_options.testing = True
            self.show_settings()
        elif cmd == "announce" and self.id_options.testing:
            if not a or a[0] not in ("on", "off") or len(a) > 3:
                raise ValueError('announce on|off [WPM ["SHORT TEXT"]]')
            preferences = self.cfg.get("id_preferences", {})
            speed = (
                int(a[1])
                if len(a) >= 2
                else preferences.get("wpm", self.id_options.wpm)
            )
            text = (
                a[2] if len(a) == 3 else preferences.get("text", self.id_options.text)
            )
            self.id_options.configure(a[0] == "on", text, speed, self.cfg["call"])
            self.show_settings()
        elif cmd == "arm" and not a:
            self.disarm()
            if self.lockout or not local_console():
                raise ValueError(
                    "arming requires the active physical terminal and a healthy keyer"
                )
            profiles.confirm(self.cfg["rig"], self.cfg, self.args.dial_hz)
            self.armed = (
                input(
                    "Verify RF exposure, privileges, rig timeout, ALC, ID and abort. Type ARM: "
                )
                == "ARM"
            )
        elif cmd == "disarm":
            self.disarm()
        elif cmd == "auto-ack":
            self.auto_peer = None
            if a == ["off"]:
                return
            if len(a) != 2 or not self.armed or not local_console():
                raise ValueError(
                    "arm locally and specify the interrogating call and lane"
                )
            call, lane = audio.validate_call(a[0]), int(a[1])
            if lane not in range(9) or call == self.cfg["call"]:
                raise ValueError("select a distinct local-control peer and valid lane")
            if (
                input(
                    f"Confirm {call} operates under LOCAL CONTROL on lane {lane}. Type LOCAL CONTROL: "
                )
                == "LOCAL CONTROL"
            ):
                self.auto_peer = (call, lane)
                self.log("auto-ack-enabled", lane=lane, state=call)
        elif cmd == "peer":
            net, source = map(int, a)
            if self.open_exchange:
                raise ValueError(
                    "close the previous communication before switching peer"
                )
            if not all(0 <= n <= 65535 for n in (net, source)):
                raise ValueError("invalid peer binding")
            self.auto_peer = None
            self.binding = (net, source)
            if self.binding not in self.peers:
                self.peers[self.binding] = Receiver(self.binding, self.cfg["call"])
            self.rx = self.peers[self.binding]
            self.frames = []
            self.ack = None
            self.log("peer-selected")
        elif cmd in ("load", "load-scribe"):
            dest, obj, file = a
            self.frames = []
            if cmd == "load-scribe":
                with Path(file).open("rb") as src:
                    document = src.read(256 * audio.TEXT_BLOCK + 9)
                self.frames = audio.scribe_frames(
                    self.cfg["call"], dest, int(obj), self.binding, document
                )
            else:
                self.frames = audio.data_frames(
                    self.cfg["call"],
                    dest,
                    int(obj),
                    self.binding,
                    Path(file).read_text(),
                )
            print(len(self.frames), "fragments indexed from zero")
        elif cmd == "save-scribe":
            source, first, count, file = a
            self.save_scribe(source, int(first), int(count), Path(file))
        elif cmd == "listen":
            if len(a) not in (2, 3) or (len(a) == 3 and a[1:] != ["data", "final"]):
                raise ValueError("listen LANE data|ack|id [final]")
            lane, mode = a[:2]
            if not 0 <= int(lane) < 9:
                raise ValueError("invalid lane")
            self.listen(int(lane), mode, final=len(a) == 3)
        elif cmd == "send":
            burst, lane, mode, *index = a
            if mode == "id" and index == ["periodic"]:
                self.send(burst, int(lane), mode, periodic=True)
                return
            final = bool(index and index[-1] == "final")
            if final:
                index.pop()
            if len(index) != int(mode == "data"):
                raise ValueError("use an index for DATA and an optional final marker")
            self.send(burst, int(lane), mode, int(index[0]) if index else None, final)
        elif cmd == "far":
            burst, result, *offset = a
            if result not in ("ok", "miss"):
                raise ValueError("use the far operator's confirmed ok or miss")
            self.log(
                "far",
                burst=burst,
                result=result,
                offset_hz=float(offset[0]) if offset else "",
            )
        elif cmd == "object":
            outcome, size, elapsed, snr = a
            if outcome not in ("ok", "miss") or int(size) < 1 or float(elapsed) < 0:
                raise ValueError("invalid complete-object result")
            self.log(
                "object",
                result=int(outcome == "ok"),
                bytes=int(size),
                elapsed_s=float(elapsed),
                snr_db=float(snr),
            )
        else:
            print(COMMANDS)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command")
    drift = sub.add_parser("drift-model")
    drift.add_argument("config", type=Path)
    drift.add_argument("--path", action="store_true")
    notices = sub.add_parser(
        "announcements", help="read a local receive CSV as linked HTML"
    )
    notices.add_argument("log", type=Path)
    exp = sub.add_parser("export")
    exp.add_argument("logs", type=Path, nargs="+")
    st = sub.add_parser(
        "station", description="Start disarmed; use a local physical console"
    )
    for key in ("config", "log"):
        st.add_argument("--" + key, type=Path, required=True)
    for key in ("dial-hz", "segment-low", "segment-high", "net", "source"):
        st.add_argument("--" + key, type=int, required=True)
    st.add_argument("--watts", type=float, required=True)
    st.add_argument("--exchange", required=True)
    args = p.parse_args()
    if args.command == "drift-model":
        return print(
            profiles.drift_profile(
                profiles.resolve(json.loads(args.config.read_text())), args.path
            )
        )
    if args.command == "announcements":
        return announcement.read_log(args.log, sys.stdout)
    if args.command == "export":
        return logbook.export(args.logs, sys.stdout)
    if args.command != "station":
        return p.print_help()
    if not local_console():
        p.error("station mode requires the active physical terminal")
    if not (
        0 < args.segment_low < args.segment_high
        and args.dial_hz > 0
        and 0 < args.watts < math.inf
        and all(0 <= v <= 65535 for v in (args.net, args.source))
    ):
        p.error("invalid station settings")
    if not any(
        lo <= args.segment_low < args.segment_high <= hi for lo, hi in profiles.BANDS
    ):
        p.error("H uses US Extra 40 m or 20 m RTTY/data segments")
    if not all(shutil.which(x) for x in ("aplay", "arecord")):
        p.error("ALSA utilities required")
    # Serialize access for this operator even if a second virtual console is active.
    lock_path = Path("/run/user") / str(os.getuid()) / "quill-station.lock"
    lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        p.error("another local station session owns the keyer")
    c = Console(configuration(args.config), args)
    print("RX · DISARMED\n" + COMMANDS)
    while True:
        try:
            banner = "TESTING MODE · " if c.id_options.testing else ""
            line = shlex.split(input(banner + ("ARMED> " if c.armed else "RX> ")))
            if line == ["quit"]:
                if c.open_exchange:
                    print(
                        "Local communication open. Close with a final burst or ID. Emergency exit: Ctrl-D."
                    )
                    continue
                return
            if line:
                c.command(line)
        except EOFError:
            return
        except KeyboardInterrupt:
            c.disarm()
            print("Disarmed")
        except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
            c.disarm()
            print(error, file=sys.stderr)


if __name__ == "__main__":
    main()
