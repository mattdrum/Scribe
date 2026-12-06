"""Independent, bounded PTT owner for a locally initiated burst (Linux/ALSA)."""

import array
import ctypes
import fcntl
import os
import signal
import socket
import subprocess
import termios
import time

from .audio import RATE

DEADMAN = 0.65
BURST_CAP = 45.0
SESSION_CAP = 600.0
SESSION_WALL = 3600.0


class Key:
    def __init__(self, cfg):
        self.cfg = cfg
        self.fd = None
        self.sock = None

    def set(self, enabled):
        if enabled and (os.environ.get("CI") or os.environ.get("PYTEST_CURRENT_TEST")):
            raise OSError("physical keying disabled in test environments")
        mode = self.cfg["ptt"]
        if mode == "vox":
            return
        if mode == "cat":
            if self.sock is None:
                self.sock = socket.create_connection(
                    ("127.0.0.1", self.cfg["rigctld_port"]), timeout=0.2
                )
            on = (self.cfg["rig"].get("cat_defaults") or {}).get("ptt_on", 1)
            if enabled and on not in (1, 3):
                raise ValueError("invalid Hamlib data PTT selection")
            self.sock.sendall(f"T {on if enabled else 0}\n".encode())
            reply = bytearray()
            while not reply.endswith(b"\n") and len(reply) < 48:
                byte = self.sock.recv(1)
                if not byte:
                    break
                reply.extend(byte)
            if reply.strip() != b"RPRT 0":
                raise OSError("rigctld did not acknowledge PTT")
            return
        if mode not in ("rts", "dtr"):
            raise ValueError("unknown keyer")
        if self.fd is None:
            self.fd = os.open(
                self.cfg["serial"], os.O_NOCTTY | os.O_RDWR | os.O_NONBLOCK
            )
        bit = termios.TIOCM_RTS if mode == "rts" else termios.TIOCM_DTR
        fcntl.ioctl(
            self.fd,
            termios.TIOCMBIS if enabled else termios.TIOCMBIC,
            array.array("i", [bit]),
        )

    def close(self):
        try:
            self.set(False)
        except OSError:
            if self.sock is not None:
                self.sock.close()
                self.sock = None
                self.set(False)  # retry dekey on a fresh connection
            else:
                raise
        finally:
            if self.fd is not None:
                os.close(self.fd)
            if self.sock is not None:
                self.sock.close()


def parent_death():
    """Linux kernel kills the audio player if its supervisor disappears."""
    expected = os.getppid()
    if (
        expected == 1
        or ctypes.CDLL(None).prctl(1, signal.SIGKILL, 0, 0, 0)
        or os.getppid() != expected
    ):
        os._exit(1)


def play(cfg, audio_file):
    if os.environ.get("CI") or os.environ.get("PYTEST_CURRENT_TEST"):
        raise OSError("physical playback disabled in test environments")
    return subprocess.Popen(
        [
            "aplay",
            "-q",
            "-D",
            cfg["output"],
            "-t",
            "raw",
            "-f",
            "S16_LE",
            "-c",
            "1",
            "-r",
            str(RATE),
        ],
        stdin=audio_file,
        stdout=subprocess.DEVNULL,
        preexec_fn=parent_death,
    )


def supervise(link, cfg, audio_file, allowance, *, key_factory=Key, player=play):
    """Only this process owns the actuator. Parent heartbeat, EOF and deadlines are independent."""
    key = proc = None
    start = time.monotonic()
    status = "aborted"
    try:
        if not 0 < allowance <= min(cfg["burst_limit_s"], BURST_CAP):
            raise ValueError("bad burst deadline")
        key = key_factory(cfg)
        key.set(False)
        if not link.poll(DEADMAN) or link.recv() != "go":
            return
        start = last = checked = time.monotonic()
        key.set(True)
        proc = player(cfg, audio_file)
        link.send(("keyed", start))
        while True:
            now = time.monotonic()
            if now - start >= allowance or now - last >= DEADMAN:
                status = "deadline"
                break
            if link.poll(0.035):
                if link.recv() != "alive":
                    break
                last = time.monotonic()
            if cfg.get("rig", {}).get("hamlib_model") and now - checked >= 0.25:
                from .profiles import readback

                if (
                    float(readback(cfg["rigctld_port"], "f", 1)[0])
                    != cfg["expected_frequency"]
                ):
                    raise OSError("CI-V lost or dial changed while keyed")
                checked = now
            result = proc.poll()
            if result is not None:
                status = "sent" if result == 0 else "audio-error"
                break
    except (EOFError, OSError, ValueError) as error:
        status = type(error).__name__
    finally:
        try:
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=0.25)
        finally:
            try:
                if key is not None:
                    key.close()
            except OSError:
                status = "DEKEY-UNCONFIRMED"
            try:
                link.send((status, time.monotonic() - start))
            except (EOFError, OSError):
                pass
            link.close()
